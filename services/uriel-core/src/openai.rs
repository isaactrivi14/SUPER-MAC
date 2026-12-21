// SPDX-License-Identifier: GPL-3.0-or-later
//! The local provider: a model server on this PC or on the local network that
//! speaks the OpenAI chat completions protocol (Ollama, llama.cpp, LM Studio,
//! vLLM). Only the parts every one of them documents are used: `GET /models`
//! and streamed `POST /chat/completions`.

use std::sync::Mutex;
use std::sync::atomic::{AtomicBool, Ordering};
use std::time::{Duration, Instant};

use reqwest::header::{ACCEPT, CONTENT_TYPE};
use serde::Deserialize;
use serde_json::{Map, Value, json};

use crate::config::LocalConfig;
use crate::guard::{self, LocalServer};
use crate::provider::{ChatRequest, Event, Meter, ProviderError, Stats};
use crate::sse::SseParser;

/// The most of an error body that is kept for the message.
const MAX_ERROR_TEXT: usize = 300;

#[derive(Debug)]
pub struct OpenAiCompatible {
    client: reqwest::Client,
    server: LocalServer,
    config: LocalConfig,
    allow: Vec<String>,
    /// The model picked from the installed ones, when the configuration
    /// leaves it empty.
    picked: Mutex<Option<String>>,
    /// The server refused the optional fields once: send the plain request.
    plain: AtomicBool,
}

impl OpenAiCompatible {
    /// Checks the server and the configured model with the cost guard and sets
    /// up the client. The client never uses a proxy and never follows
    /// redirects, and a host name only connects to the addresses checked here.
    pub async fn new(config: &LocalConfig, allow: &[String]) -> Result<Self, ProviderError> {
        let model = config.model.trim();
        if !model.is_empty() {
            guard::check_model(model, allow)?;
        }
        let server = guard::check_server(&config.base_url).await?;
        let mut builder = reqwest::Client::builder()
            .no_proxy()
            .redirect(reqwest::redirect::Policy::none())
            .connect_timeout(Duration::from_secs(config.connect_timeout_secs))
            .read_timeout(Duration::from_secs(config.idle_timeout_secs))
            .timeout(Duration::from_secs(config.request_timeout_secs))
            .user_agent(concat!("uriel/", env!("CARGO_PKG_VERSION")));
        if let Some((host, addrs)) = &server.pinned {
            builder = builder.resolve_to_addrs(host, addrs);
        }
        let client = builder
            .build()
            .map_err(|err| ProviderError::Client(err.to_string()))?;
        Ok(OpenAiCompatible {
            client,
            server,
            config: config.clone(),
            allow: allow.to_vec(),
            picked: Mutex::new(None),
            plain: AtomicBool::new(false),
        })
    }

    pub fn base_url(&self) -> &str {
        self.server.base.as_str()
    }

    /// The model in use: the configured one, or the one picked earlier.
    pub fn current_model(&self) -> Option<String> {
        let model = self.config.model.trim();
        if model.is_empty() {
            self.picked
                .lock()
                .unwrap_or_else(|e| e.into_inner())
                .clone()
        } else {
            Some(model.to_string())
        }
    }

    /// The models installed on the server, as it names them.
    pub async fn models(&self) -> Result<Vec<String>, ProviderError> {
        let url = self.url("models")?;
        let response = self
            .client
            .get(url)
            .header(ACCEPT, "application/json")
            .send()
            .await
            .map_err(|err| self.request_error(err))?;
        let status = response.status();
        let body = response
            .bytes()
            .await
            .map_err(|err| self.request_error(err))?;
        if !status.is_success() {
            return Err(http_error(status.as_u16(), &body));
        }
        #[derive(Deserialize)]
        struct List {
            data: Vec<Entry>,
        }
        #[derive(Deserialize)]
        struct Entry {
            id: String,
        }
        let list: List = serde_json::from_slice(&body)
            .map_err(|err| ProviderError::Protocol(format!("lista de modelos: {err}")))?;
        Ok(list.data.into_iter().map(|entry| entry.id).collect())
    }

    /// The model to ask: the configured one, or the first model of the
    /// allowlist that the server has.
    pub async fn resolve_model(&self) -> Result<String, ProviderError> {
        if let Some(model) = self.current_model() {
            return Ok(model);
        }
        let installed = self.models().await?;
        match guard::pick_model(&installed, &self.allow) {
            Some(model) => {
                let model = model.to_string();
                *self.picked.lock().unwrap_or_else(|e| e.into_inner()) = Some(model.clone());
                Ok(model)
            }
            None => Err(ProviderError::NoModel {
                installed: installed
                    .into_iter()
                    .filter(|m| !guard::is_cloud_model(m))
                    .collect(),
                suggestion: self.allow.first().cloned().unwrap_or_default(),
            }),
        }
    }

    /// Asks for a streamed answer and passes each piece to `sink` as it
    /// arrives.
    pub async fn chat(
        &self,
        request: &ChatRequest,
        sink: &mut (dyn FnMut(Event<'_>) + Send),
    ) -> Result<Stats, ProviderError> {
        let start = Instant::now();
        let model = self.resolve_model().await?;
        let plain = self.plain.load(Ordering::Relaxed);
        let mut fast = self.config.fast && !plain;
        let mut response = self.post(&self.body(&model, request, !plain)).await?;
        if response.status() == reqwest::StatusCode::BAD_REQUEST && !plain {
            // Some servers refuse the optional fields (reasoning_effort,
            // stream_options). Try once without them, and remember.
            let retry = self.post(&self.body(&model, request, false)).await?;
            if retry.status().is_success() {
                tracing::info!(
                    model,
                    "the server refuses the optional fields; sending plain requests"
                );
                self.plain.store(true, Ordering::Relaxed);
            }
            response = retry;
            fast = false;
        }
        let status = response.status();
        if !status.is_success() {
            let body = response.bytes().await.unwrap_or_default();
            if status == reqwest::StatusCode::NOT_FOUND {
                // The model may have been removed: pick again next time.
                self.picked.lock().unwrap_or_else(|e| e.into_inner()).take();
                return Err(ProviderError::NotFound {
                    model,
                    message: error_text(&body),
                });
            }
            return Err(http_error(status.as_u16(), &body));
        }

        let mut meter = Meter::since(start);
        let mut parser = SseParser::new();
        let mut usage = Usage::default();
        let mut finish_reason = None;
        let mut done = false;
        while !done {
            let Some(bytes) = response
                .chunk()
                .await
                .map_err(|err| self.request_error(err))?
            else {
                break;
            };
            let events = parser
                .push(&bytes)
                .map_err(|_| ProviderError::Protocol("línea demasiado larga".into()))?;
            for data in events {
                if handle(&data, &mut meter, &mut usage, &mut finish_reason, sink)? {
                    done = true;
                    break;
                }
            }
        }
        if !done {
            for data in parser.finish() {
                if handle(&data, &mut meter, &mut usage, &mut finish_reason, sink)? {
                    break;
                }
            }
        }
        if !meter.has_tokens() && finish_reason.is_none() {
            return Err(ProviderError::Protocol(
                "la respuesta terminó sin texto".into(),
            ));
        }
        Ok(meter.finish(
            "local",
            &model,
            usage.prompt_tokens,
            usage.completion_tokens,
            finish_reason,
            fast,
        ))
    }

    fn url(&self, path: &str) -> Result<reqwest::Url, ProviderError> {
        self.server
            .base
            .join(path)
            .map_err(|err| ProviderError::Client(err.to_string()))
    }

    /// The request body. `optional` adds the fields that not every server
    /// takes: `reasoning_effort` (fast answers) and `stream_options`.
    fn body(&self, model: &str, request: &ChatRequest, optional: bool) -> Value {
        let mut body = Map::new();
        // Extra fields first, so that they cannot replace the ones below.
        for (key, value) in &self.config.extra_body {
            body.insert(key.clone(), value.clone());
        }
        body.insert("model".into(), json!(model));
        body.insert("messages".into(), json!(request.messages));
        body.insert("stream".into(), json!(true));
        body.insert(
            "max_tokens".into(),
            json!(request.max_tokens.unwrap_or(self.config.max_tokens)),
        );
        if optional {
            body.insert("stream_options".into(), json!({ "include_usage": true }));
            if self.config.fast {
                body.insert("reasoning_effort".into(), json!("none"));
            }
        }
        Value::Object(body)
    }

    async fn post(&self, body: &Value) -> Result<reqwest::Response, ProviderError> {
        let url = self.url("chat/completions")?;
        let bytes =
            serde_json::to_vec(body).map_err(|err| ProviderError::Client(err.to_string()))?;
        self.client
            .post(url)
            .header(CONTENT_TYPE, "application/json")
            .header(ACCEPT, "text/event-stream")
            .body(bytes)
            .send()
            .await
            .map_err(|err| self.request_error(err))
    }

    fn request_error(&self, err: reqwest::Error) -> ProviderError {
        let url = self.server.base.as_str().trim_end_matches('/').to_string();
        if err.is_timeout() {
            ProviderError::Timeout { url }
        } else if err.is_connect() {
            ProviderError::Unreachable { url }
        } else if err.is_redirect() {
            ProviderError::Protocol(
                "el servidor quiso redirigir la petición, y Uriel no sigue redirecciones".into(),
            )
        } else {
            ProviderError::Protocol(err.to_string())
        }
    }
}

#[derive(Debug, Default)]
struct Usage {
    prompt_tokens: Option<u64>,
    completion_tokens: Option<u64>,
}

#[derive(Deserialize)]
struct Chunk {
    #[serde(default)]
    choices: Vec<Choice>,
    usage: Option<UsageBody>,
    error: Option<Value>,
}

#[derive(Deserialize)]
struct Choice {
    #[serde(default)]
    delta: Option<Delta>,
    finish_reason: Option<String>,
}

#[derive(Deserialize, Default)]
struct Delta {
    content: Option<String>,
    /// Ollama sends the reasoning here.
    reasoning: Option<String>,
    /// llama.cpp and vLLM send it here.
    reasoning_content: Option<String>,
}

#[derive(Deserialize)]
struct UsageBody {
    prompt_tokens: Option<u64>,
    completion_tokens: Option<u64>,
}

/// Handles the data of one event. Returns whether the stream is over.
fn handle(
    data: &str,
    meter: &mut Meter,
    usage: &mut Usage,
    finish_reason: &mut Option<String>,
    sink: &mut (dyn FnMut(Event<'_>) + Send),
) -> Result<bool, ProviderError> {
    let data = data.trim();
    if data == "[DONE]" {
        return Ok(true);
    }
    if data.is_empty() {
        return Ok(false);
    }
    let chunk: Chunk = serde_json::from_str(data).map_err(|err| {
        ProviderError::Protocol(format!("fragmento que no es JSON válido: {err}"))
    })?;
    if let Some(error) = chunk.error.filter(|error| !error.is_null()) {
        return Err(ProviderError::Server(error_message(&error)));
    }
    if let Some(body) = chunk.usage {
        usage.prompt_tokens = body.prompt_tokens.or(usage.prompt_tokens);
        usage.completion_tokens = body.completion_tokens.or(usage.completion_tokens);
    }
    for choice in chunk.choices {
        let delta = choice.delta.unwrap_or_default();
        for text in [delta.reasoning, delta.reasoning_content]
            .into_iter()
            .flatten()
        {
            if !text.is_empty() {
                let event = Event::Reasoning(&text);
                meter.token(&event);
                sink(event);
            }
        }
        if let Some(text) = delta.content.filter(|text| !text.is_empty()) {
            let event = Event::Content(&text);
            meter.token(&event);
            sink(event);
        }
        if let Some(reason) = choice.finish_reason {
            *finish_reason = Some(reason);
        }
    }
    Ok(false)
}

fn http_error(status: u16, body: &[u8]) -> ProviderError {
    ProviderError::Http {
        status,
        message: error_text(body),
    }
}

/// The message of an error body: `{"error": {"message": …}}`,
/// `{"error": "…"}` or plain text.
fn error_text(body: &[u8]) -> String {
    let text = match serde_json::from_slice::<Value>(body) {
        Ok(value) => match value.get("error") {
            Some(error) => error_message(error),
            None => value
                .get("message")
                .and_then(Value::as_str)
                .unwrap_or_default()
                .to_string(),
        },
        Err(_) => String::from_utf8_lossy(body).trim().to_string(),
    };
    shorten(&text)
}

fn error_message(error: &Value) -> String {
    let text = match error {
        Value::String(text) => text.clone(),
        Value::Object(map) => match map.get("message") {
            Some(Value::String(text)) => text.clone(),
            _ => error.to_string(),
        },
        other => other.to_string(),
    };
    shorten(&text)
}

fn shorten(text: &str) -> String {
    let text = text.trim();
    match text.char_indices().nth(MAX_ERROR_TEXT) {
        Some((cut, _)) => format!("{}…", &text[..cut]),
        None => text.to_string(),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::provider::Message;

    fn config() -> LocalConfig {
        crate::config::load_from(None, None).unwrap().local
    }

    fn collect(
        data: &[&str],
    ) -> (
        Result<bool, ProviderError>,
        Vec<String>,
        Usage,
        Option<String>,
    ) {
        let mut meter = Meter::start();
        let mut usage = Usage::default();
        let mut finish = None;
        let mut seen = Vec::new();
        let mut result = Ok(false);
        for item in data {
            result = handle(item, &mut meter, &mut usage, &mut finish, &mut |event| {
                seen.push(match event {
                    Event::Reasoning(text) => format!("R:{text}"),
                    Event::Content(text) => format!("C:{text}"),
                })
            });
            if !matches!(result, Ok(false)) {
                break;
            }
        }
        (result, seen, usage, finish)
    }

    #[test]
    fn chunks_from_ollama_llama_cpp_and_vllm() {
        let (result, seen, usage, finish) = collect(&[
            r#"{"choices":[{"index":0,"delta":{"role":"assistant","content":""}}]}"#,
            r#"{"choices":[{"index":0,"delta":{"reasoning":"pienso"}}]}"#,
            r#"{"choices":[{"index":0,"delta":{"reasoning_content":"más"}}]}"#,
            r#"{"choices":[{"index":0,"delta":{"content":"Hola"},"finish_reason":null}]}"#,
            r#"{"choices":[{"index":0,"delta":{},"finish_reason":"stop"}]}"#,
            r#"{"choices":[],"usage":{"prompt_tokens":31,"completion_tokens":4,"total_tokens":35}}"#,
            "[DONE]",
        ]);
        assert!(matches!(result, Ok(true)));
        assert_eq!(seen, vec!["R:pienso", "R:más", "C:Hola"]);
        assert_eq!(
            (usage.prompt_tokens, usage.completion_tokens),
            (Some(31), Some(4))
        );
        assert_eq!(finish.as_deref(), Some("stop"));
    }

    #[test]
    fn errors_inside_the_stream() {
        let (result, ..) = collect(&[r#"{"error":{"message":"model is loading","type":"x"}}"#]);
        assert_eq!(
            result.unwrap_err(),
            ProviderError::Server("model is loading".into())
        );
        let (result, ..) = collect(&[r#"{"error":"sin memoria"}"#]);
        assert_eq!(
            result.unwrap_err(),
            ProviderError::Server("sin memoria".into())
        );
        let (result, ..) = collect(&["{no es json"]);
        assert!(matches!(result.unwrap_err(), ProviderError::Protocol(_)));
    }

    #[test]
    fn error_bodies() {
        assert_eq!(
            error_text(br#"{"error":{"message":"model \"x\" not found"}}"#),
            "model \"x\" not found"
        );
        assert_eq!(error_text(br#"{"error":"bad"}"#), "bad");
        assert_eq!(error_text(br#"{"message":"nope"}"#), "nope");
        assert_eq!(error_text(b"  Not Found\n"), "Not Found");
        let long = "é".repeat(400);
        assert_eq!(
            error_text(long.as_bytes()).chars().count(),
            MAX_ERROR_TEXT + 1
        );
    }

    #[tokio::test]
    async fn the_request_body() {
        let mut config = config();
        config.extra_body.insert("model".into(), json!("otro"));
        config.extra_body.insert(
            "chat_template_kwargs".into(),
            json!({ "enable_thinking": false }),
        );
        let provider = OpenAiCompatible::new(&config, &["qwen3.5:4b".into()])
            .await
            .unwrap();
        let request = ChatRequest {
            messages: vec![Message::system("s"), Message::user("hola")],
            max_tokens: None,
        };
        let body = provider.body("qwen3.5:4b", &request, true);
        assert_eq!(
            body,
            json!({
                "chat_template_kwargs": { "enable_thinking": false },
                "model": "qwen3.5:4b",
                "messages": [
                    { "role": "system", "content": "s" },
                    { "role": "user", "content": "hola" }
                ],
                "stream": true,
                "max_tokens": 1024,
                "stream_options": { "include_usage": true },
                "reasoning_effort": "none"
            })
        );
        let plain = provider.body(
            "qwen3.5:4b",
            &ChatRequest {
                max_tokens: Some(1),
                ..request
            },
            false,
        );
        assert_eq!(plain["max_tokens"], json!(1));
        assert!(plain.get("reasoning_effort").is_none() && plain.get("stream_options").is_none());
    }

    #[tokio::test]
    async fn the_guard_runs_before_any_connection() {
        let mut config = config();
        config.base_url = "http://1.1.1.1:11434/v1".into();
        let err = OpenAiCompatible::new(&config, &["qwen3.5:4b".into()])
            .await
            .unwrap_err();
        assert!(matches!(
            err,
            ProviderError::Guard(guard::GuardError::NotLocal { .. })
        ));

        let mut config = self::config();
        config.model = "glm-5.3:cloud".into();
        let err = OpenAiCompatible::new(&config, &["glm-5.3:cloud".into()])
            .await
            .unwrap_err();
        assert!(matches!(
            err,
            ProviderError::Guard(guard::GuardError::CloudModel(_))
        ));
        assert!(
            err.to_string()
                .starts_with("la guardia de coste no lo permite")
        );

        config.model = "llama9:70b".into();
        let err = OpenAiCompatible::new(&config, &["qwen3.5:4b".into()])
            .await
            .unwrap_err();
        assert!(matches!(
            err,
            ProviderError::Guard(guard::GuardError::NotAllowed(_))
        ));
    }
}
