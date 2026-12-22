// SPDX-License-Identifier: GPL-3.0-or-later
//! The local provider against a fake OpenAI-compatible server on 127.0.0.1.

use std::net::SocketAddr;
use std::sync::{Arc, Mutex};
use std::time::Duration;

use serde_json::{Value, json};
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::{TcpListener, TcpStream};
use uriel_core::config::{self, Config};
use uriel_core::openai::OpenAiCompatible;
use uriel_core::{Engine, Event, ProviderError};

#[derive(Clone, Default)]
struct Script {
    models: Vec<&'static str>,
    /// Answer 400 when the body has reasoning_effort or stream_options.
    refuse_optional: bool,
    /// Status and body for every chat request, instead of a stream.
    chat_error: Option<(u16, &'static str)>,
    /// The data of each event of the stream.
    events: Vec<String>,
    /// Send the headers, then nothing.
    stall: bool,
}

#[derive(Debug, Clone)]
struct Seen {
    method: String,
    path: String,
    body: Value,
}

struct FakeServer {
    addr: SocketAddr,
    seen: Arc<Mutex<Vec<Seen>>>,
}

impl FakeServer {
    async fn start(script: Script) -> FakeServer {
        let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
        let addr = listener.local_addr().unwrap();
        let seen = Arc::new(Mutex::new(Vec::new()));
        let log = seen.clone();
        tokio::spawn(async move {
            loop {
                let Ok((stream, _)) = listener.accept().await else {
                    return;
                };
                tokio::spawn(serve(stream, script.clone(), log.clone()));
            }
        });
        FakeServer { addr, seen }
    }

    fn url(&self) -> String {
        format!("http://{}/v1", self.addr)
    }

    fn seen(&self) -> Vec<Seen> {
        self.seen.lock().unwrap().clone()
    }

    fn posts(&self) -> Vec<Value> {
        self.seen()
            .into_iter()
            .filter(|s| s.method == "POST")
            .map(|s| s.body)
            .collect()
    }
}

async fn serve(mut stream: TcpStream, script: Script, seen: Arc<Mutex<Vec<Seen>>>) {
    let mut buffer = Vec::new();
    let mut chunk = [0u8; 4096];
    let header_end = loop {
        let n = stream.read(&mut chunk).await.unwrap();
        if n == 0 {
            return;
        }
        buffer.extend_from_slice(&chunk[..n]);
        if let Some(end) = buffer.windows(4).position(|w| w == b"\r\n\r\n") {
            break end + 4;
        }
    };
    let head = String::from_utf8_lossy(&buffer[..header_end]).to_string();
    let mut lines = head.lines();
    let mut request_line = lines.next().unwrap().split(' ');
    let method = request_line.next().unwrap().to_string();
    let path = request_line.next().unwrap().to_string();
    let length: usize = lines
        .filter_map(|line| line.split_once(':'))
        .find(|(name, _)| name.eq_ignore_ascii_case("content-length"))
        .map_or(0, |(_, value)| value.trim().parse().unwrap());
    while buffer.len() < header_end + length {
        let n = stream.read(&mut chunk).await.unwrap();
        buffer.extend_from_slice(&chunk[..n]);
    }
    let body: Value =
        serde_json::from_slice(&buffer[header_end..header_end + length]).unwrap_or(Value::Null);
    seen.lock().unwrap().push(Seen {
        method: method.clone(),
        path: path.clone(),
        body: body.clone(),
    });

    let reply = |status: u16, kind: &str, text: &str| {
        format!(
            "HTTP/1.1 {status} X\r\nContent-Type: {kind}\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{text}",
            text.len()
        )
    };
    let response = match (method.as_str(), path.as_str()) {
        ("GET", "/v1/models") => {
            let data: Vec<Value> = script
                .models
                .iter()
                .map(|id| json!({ "id": id, "object": "model" }))
                .collect();
            reply(
                200,
                "application/json",
                &json!({ "object": "list", "data": data }).to_string(),
            )
        }
        ("POST", "/v1/chat/completions") => {
            if script.refuse_optional
                && (body.get("reasoning_effort").is_some() || body.get("stream_options").is_some())
            {
                reply(
                    400,
                    "application/json",
                    r#"{"error":{"message":"unknown field"}}"#,
                )
            } else if let Some((status, text)) = script.chat_error {
                reply(status, "application/json", text)
            } else {
                let head = "HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nConnection: close\r\n\r\n";
                stream.write_all(head.as_bytes()).await.unwrap();
                if script.stall {
                    tokio::time::sleep(Duration::from_secs(30)).await;
                    return;
                }
                for data in &script.events {
                    let event = format!("data: {data}\n\n");
                    if stream.write_all(event.as_bytes()).await.is_err() {
                        return;
                    }
                    stream.flush().await.unwrap();
                }
                let _ = stream.shutdown().await;
                return;
            }
        }
        _ => reply(404, "text/plain", "404 page not found"),
    };
    let _ = stream.write_all(response.as_bytes()).await;
    let _ = stream.shutdown().await;
}

fn content(text: &str) -> String {
    json!({ "choices": [{ "index": 0, "delta": { "content": text }, "finish_reason": null }] })
        .to_string()
}

fn ending(prompt: u64, completion: u64) -> Vec<String> {
    vec![
        json!({ "choices": [{ "index": 0, "delta": {}, "finish_reason": "stop" }] }).to_string(),
        json!({ "choices": [], "usage": { "prompt_tokens": prompt, "completion_tokens": completion } }).to_string(),
        "[DONE]".to_string(),
    ]
}

fn config_for(url: &str, extra: &str) -> Config {
    let user = format!(
        "[local]\nbase_url = \"{url}\"\nconnect_timeout_secs = 2\n{extra}\n[models]\nallow = [\"lucius-test:1b\", \"otro-permitido:2b\"]\n"
    );
    config::load_from(None, Some(("test", &user))).unwrap()
}

async fn local_provider(url: &str, extra: &str) -> OpenAiCompatible {
    let config = config_for(url, extra);
    OpenAiCompatible::new(&config.local, &config.models.allow)
        .await
        .unwrap()
}

async fn ask(provider: &OpenAiCompatible) -> (Result<uriel_core::Stats, ProviderError>, String) {
    let engine_request = uriel_core::ChatRequest {
        messages: vec![
            uriel_core::Message::system("Eres Uriel."),
            uriel_core::Message::user("hola"),
        ],
        max_tokens: None,
    };
    let mut text = String::new();
    let result = provider
        .chat(&engine_request, &mut |event| {
            if let Event::Content(piece) = event {
                text.push_str(piece);
            }
        })
        .await;
    (result, text)
}

#[tokio::test]
async fn picks_the_first_allowed_model_and_streams_the_answer() {
    let mut events = vec![content("Hola"), content(" desde"), content(" el servidor.")];
    events.extend(ending(21, 3));
    let server = FakeServer::start(Script {
        models: vec!["otro:7b", "otro-permitido:2b", "lucius-test:1b"],
        events,
        ..Script::default()
    })
    .await;
    let provider = local_provider(&server.url(), "").await;

    let (result, text) = ask(&provider).await;
    let stats = result.unwrap();
    assert_eq!(text, "Hola desde el servidor.");
    assert_eq!(stats.provider, "local");
    assert_eq!(stats.model, "lucius-test:1b");
    assert_eq!(
        (stats.prompt_tokens, stats.completion_tokens),
        (Some(21), Some(3))
    );
    assert!(!stats.tokens_estimated);
    assert!(stats.fast);
    assert_eq!(stats.finish_reason.as_deref(), Some("stop"));
    assert!(stats.ttft_ms.unwrap() <= stats.total_ms);

    let posts = server.posts();
    assert_eq!(posts.len(), 1);
    assert_eq!(posts[0]["model"], "lucius-test:1b");
    assert_eq!(posts[0]["stream"], true);
    assert_eq!(posts[0]["reasoning_effort"], "none");
    assert_eq!(posts[0]["stream_options"], json!({ "include_usage": true }));
    assert_eq!(
        posts[0]["messages"][1],
        json!({ "role": "user", "content": "hola" })
    );

    // The pick is kept: the second question does not list the models again.
    let (result, _) = ask(&provider).await;
    assert!(result.is_ok());
    let gets = server
        .seen()
        .iter()
        .filter(|s| s.path == "/v1/models")
        .count();
    assert_eq!(gets, 1);
    assert_eq!(provider.current_model().as_deref(), Some("lucius-test:1b"));
}

#[tokio::test]
async fn servers_that_refuse_the_optional_fields_get_plain_requests() {
    let mut events = vec![content("vale")];
    events.extend(ending(5, 1));
    let server = FakeServer::start(Script {
        models: vec!["lucius-test:1b"],
        refuse_optional: true,
        events,
        ..Script::default()
    })
    .await;
    let provider = local_provider(&server.url(), "").await;

    let (result, text) = ask(&provider).await;
    assert_eq!(text, "vale");
    assert!(!result.unwrap().fast);
    let (result, _) = ask(&provider).await;
    assert!(result.is_ok());

    let posts = server.posts();
    assert_eq!(
        posts.len(),
        3,
        "one refused request, its retry and one plain request"
    );
    assert!(posts[0].get("reasoning_effort").is_some());
    assert!(posts[1].get("reasoning_effort").is_none() && posts[1].get("stream_options").is_none());
    assert!(posts[2].get("reasoning_effort").is_none());
}

#[tokio::test]
async fn reasoning_is_streamed_apart_and_counts_for_the_first_token() {
    let events = vec![
        json!({ "choices": [{ "delta": { "reasoning": "a ver" } }] }).to_string(),
        content("Sí."),
        "[DONE]".to_string(),
    ];
    let server = FakeServer::start(Script {
        models: vec!["lucius-test:1b"],
        events,
        ..Script::default()
    })
    .await;
    let config = config_for(&server.url(), "fast = false\n");
    let provider = OpenAiCompatible::new(&config.local, &config.models.allow)
        .await
        .unwrap();
    let request = uriel_core::ChatRequest {
        messages: vec![uriel_core::Message::user("¿sí?")],
        max_tokens: Some(8),
    };
    let mut seen = Vec::new();
    let stats = provider
        .chat(&request, &mut |event| {
            seen.push(match event {
                Event::Reasoning(text) => format!("R:{text}"),
                Event::Content(text) => format!("C:{text}"),
            })
        })
        .await
        .unwrap();
    assert_eq!(seen, vec!["R:a ver", "C:Sí."]);
    assert!(stats.ttft_ms <= stats.first_content_ms);
    assert!(stats.tokens_estimated, "no usage was sent");
    assert_eq!(stats.completion_tokens, Some(2));
    assert!(!stats.fast);
    let posts = server.posts();
    assert!(posts[0].get("reasoning_effort").is_none());
    assert_eq!(posts[0]["max_tokens"], 8);
}

#[tokio::test]
async fn no_allowed_model_is_installed() {
    let server = FakeServer::start(Script {
        models: vec!["otro:7b", "glm-5.3:cloud"],
        ..Script::default()
    })
    .await;
    let provider = local_provider(&server.url(), "").await;
    let (result, _) = ask(&provider).await;
    let err = result.unwrap_err();
    assert_eq!(
        err,
        ProviderError::NoModel {
            installed: vec!["otro:7b".into()],
            suggestion: "lucius-test:1b".into()
        }
    );
    assert!(err.to_string().contains("ollama pull lucius-test:1b"));
    assert!(server.posts().is_empty());
}

#[tokio::test]
async fn a_missing_model_and_server_errors() {
    let server = FakeServer::start(Script {
        models: vec![],
        chat_error: Some((
            404,
            r#"{"error":{"message":"model \"lucius-test:1b\" not found, try pulling it first"}}"#,
        )),
        ..Script::default()
    })
    .await;
    let provider = local_provider(&server.url(), "model = \"lucius-test:1b\"\n").await;
    let (result, _) = ask(&provider).await;
    let err = result.unwrap_err();
    assert!(
        matches!(&err, ProviderError::NotFound { model, .. } if model == "lucius-test:1b"),
        "{err:?}"
    );
    assert!(err.to_string().contains("ollama pull lucius-test:1b"));
    assert!(
        server.seen().iter().all(|s| s.path != "/v1/models"),
        "a configured model is not looked up"
    );

    let server = FakeServer::start(Script {
        models: vec!["lucius-test:1b"],
        chat_error: Some((500, r#"{"error":"sin memoria"}"#)),
        ..Script::default()
    })
    .await;
    let provider = local_provider(&server.url(), "").await;
    let (result, _) = ask(&provider).await;
    assert_eq!(
        result.unwrap_err(),
        ProviderError::Http {
            status: 500,
            message: "sin memoria".into()
        }
    );
}

#[tokio::test]
async fn errors_in_the_stream_and_streams_without_done() {
    let server = FakeServer::start(Script {
        models: vec!["lucius-test:1b"],
        events: vec![
            content("Ho"),
            json!({ "error": { "message": "boom" } }).to_string(),
        ],
        ..Script::default()
    })
    .await;
    let provider = local_provider(&server.url(), "").await;
    let (result, text) = ask(&provider).await;
    assert_eq!(text, "Ho");
    assert_eq!(result.unwrap_err(), ProviderError::Server("boom".into()));

    let server = FakeServer::start(Script {
        models: vec!["lucius-test:1b"],
        events: vec![content("fin sin DONE")],
        ..Script::default()
    })
    .await;
    let provider = local_provider(&server.url(), "").await;
    let (result, text) = ask(&provider).await;
    assert_eq!(text, "fin sin DONE");
    assert!(result.is_ok());

    let server = FakeServer::start(Script {
        models: vec!["lucius-test:1b"],
        events: vec![],
        ..Script::default()
    })
    .await;
    let provider = local_provider(&server.url(), "").await;
    let (result, _) = ask(&provider).await;
    assert!(matches!(result.unwrap_err(), ProviderError::Protocol(_)));
}

#[tokio::test]
async fn a_silent_server_times_out() {
    let server = FakeServer::start(Script {
        models: vec!["lucius-test:1b"],
        stall: true,
        ..Script::default()
    })
    .await;
    let provider = local_provider(&server.url(), "idle_timeout_secs = 1\n").await;
    let started = std::time::Instant::now();
    let (result, _) = ask(&provider).await;
    assert!(matches!(result.unwrap_err(), ProviderError::Timeout { .. }));
    assert!(started.elapsed() < Duration::from_secs(10));
}

#[tokio::test]
async fn nothing_listening_and_the_cascade() {
    let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
    let url = format!("http://{}/v1", listener.local_addr().unwrap());
    drop(listener);
    let provider = local_provider(&url, "").await;
    let (result, _) = ask(&provider).await;
    let err = result.unwrap_err();
    assert!(matches!(err, ProviderError::Unreachable { .. }), "{err:?}");
    assert!(err.to_string().contains("ollama serve"));

    // With the mock after the local provider, the mock answers.
    let mut config = config_for(&url, "");
    config.cascade = vec![
        uriel_core::ProviderKind::Local,
        uriel_core::ProviderKind::Mock,
    ];
    config.mock.reply = "Respuesta simulada a: {prompt}".into();
    let engine = Engine::new(config).await;
    let mut text = String::new();
    let stats = engine
        .chat(
            &engine.request("hola", uriel_core::Screen::NotAsked),
            &mut |event| {
                if let Event::Content(piece) = event {
                    text.push_str(piece);
                }
            },
        )
        .await
        .unwrap();
    assert_eq!(text, "Respuesta simulada a: hola");
    assert_eq!(stats.provider, "mock");
}

#[tokio::test]
async fn host_names_connect_to_the_checked_addresses() {
    let mut events = vec![content("hola")];
    events.extend(ending(1, 1));
    let server = FakeServer::start(Script {
        models: vec!["lucius-test:1b"],
        events,
        ..Script::default()
    })
    .await;
    let url = format!("http://localhost:{}/v1", server.addr.port());
    let provider = local_provider(&url, "").await;
    let (result, text) = ask(&provider).await;
    assert_eq!(text, "hola");
    assert!(result.is_ok());
    assert_eq!(provider.base_url(), format!("{url}/"));
}

#[tokio::test]
async fn the_warm_up_asks_for_a_single_token() {
    let mut events = vec![content("H")];
    events.extend(ending(30, 1));
    let server = FakeServer::start(Script {
        models: vec!["lucius-test:1b"],
        events,
        ..Script::default()
    })
    .await;
    let engine = Engine::new(config_for(&server.url(), "")).await;
    let stats = engine.warm_up().await.unwrap();
    assert_eq!(stats.model, "lucius-test:1b");
    let posts = server.posts();
    assert_eq!(posts[0]["max_tokens"], 1);
    assert_eq!(posts[0]["messages"][0]["role"], "system");
    assert_eq!(engine.describe()["providers"][0]["model"], "lucius-test:1b");
}
