// SPDX-License-Identifier: GPL-3.0-or-later
//! What every provider shares: the request, the streamed events, the
//! measurements of each answer and the errors.

use std::fmt;
use std::time::{Duration, Instant};

use serde::{Deserialize, Serialize};

use crate::config::ConfigError;
use crate::guard::GuardError;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Role {
    System,
    User,
    Assistant,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct Message {
    pub role: Role,
    pub content: String,
}

impl Message {
    pub fn system(content: impl Into<String>) -> Self {
        Message {
            role: Role::System,
            content: content.into(),
        }
    }

    pub fn user(content: impl Into<String>) -> Self {
        Message {
            role: Role::User,
            content: content.into(),
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ChatRequest {
    pub messages: Vec<Message>,
    /// Overrides the configured maximum, for warm-ups and benchmarks.
    pub max_tokens: Option<u32>,
}

impl ChatRequest {
    /// The text of the last user message.
    pub fn prompt(&self) -> &str {
        self.messages
            .iter()
            .rev()
            .find(|message| message.role == Role::User)
            .map_or("", |message| message.content.as_str())
    }
}

/// A piece of the answer, as it arrives.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Event<'a> {
    /// Text of the model's reasoning, when the server sends it apart.
    Reasoning(&'a str),
    /// Text of the answer.
    Content(&'a str),
}

/// The measurements of one answer. No text of the question or the answer.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct Stats {
    pub provider: String,
    pub model: String,
    /// Time to the first token of any kind, reasoning included.
    pub ttft_ms: Option<u64>,
    /// Time to the first token of the answer itself.
    pub first_content_ms: Option<u64>,
    pub total_ms: u64,
    pub prompt_tokens: Option<u64>,
    pub completion_tokens: Option<u64>,
    /// The token counts were estimated, because the server did not send them.
    pub tokens_estimated: bool,
    /// Generation speed, from the first token to the last.
    pub tokens_per_sec: Option<f64>,
    pub finish_reason: Option<String>,
    /// The model was asked not to reason first (`reasoning_effort: "none"`).
    pub fast: bool,
    /// Time to read the screen, before asking, when the question took it along.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub screen_ms: Option<u64>,
}

/// Collects the timings of a streamed answer.
#[derive(Debug)]
pub struct Meter {
    start: Instant,
    first_token: Option<Duration>,
    first_content: Option<Duration>,
    last_token: Option<Duration>,
    chunks: u64,
}

impl Meter {
    pub fn start() -> Self {
        Self::since(Instant::now())
    }

    pub fn since(start: Instant) -> Self {
        Meter {
            start,
            first_token: None,
            first_content: None,
            last_token: None,
            chunks: 0,
        }
    }

    pub fn token(&mut self, event: &Event<'_>) {
        let now = self.start.elapsed();
        self.first_token.get_or_insert(now);
        if matches!(event, Event::Content(_)) {
            self.first_content.get_or_insert(now);
        }
        self.last_token = Some(now);
        self.chunks += 1;
    }

    pub fn has_tokens(&self) -> bool {
        self.chunks > 0
    }

    /// The stats, with the server's token counts when it sent them.
    pub fn finish(
        &self,
        provider: &str,
        model: &str,
        prompt_tokens: Option<u64>,
        completion_tokens: Option<u64>,
        finish_reason: Option<String>,
        fast: bool,
    ) -> Stats {
        let estimated = completion_tokens.is_none();
        let completion = completion_tokens.or((self.chunks > 0).then_some(self.chunks));
        let tokens_per_sec = match (completion, self.first_token, self.last_token) {
            (Some(n), Some(first), Some(last)) if n > 1 && last > first => {
                let rate = (n - 1) as f64 / (last - first).as_secs_f64();
                Some((rate * 10.0).round() / 10.0)
            }
            _ => None,
        };
        Stats {
            provider: provider.to_string(),
            model: model.to_string(),
            ttft_ms: self.first_token.map(millis),
            first_content_ms: self.first_content.map(millis),
            total_ms: millis(self.start.elapsed()),
            prompt_tokens,
            completion_tokens: completion,
            tokens_estimated: estimated,
            tokens_per_sec,
            finish_reason,
            fast,
            screen_ms: None,
        }
    }
}

fn millis(duration: Duration) -> u64 {
    u64::try_from(duration.as_millis()).unwrap_or(u64::MAX)
}

/// Why a provider could not answer. The messages are for the person.
#[derive(Debug, Clone, PartialEq)]
pub enum ProviderError {
    Config(ConfigError),
    Guard(GuardError),
    /// Nothing answers at the server's address.
    Unreachable {
        url: String,
    },
    /// The server took too long.
    Timeout {
        url: String,
    },
    /// The server answered with an error status.
    Http {
        status: u16,
        message: String,
    },
    /// The server does not know the model, or the address is wrong.
    NotFound {
        model: String,
        message: String,
    },
    /// The server reported an error inside the answer.
    Server(String),
    /// The answer is not what the protocol says.
    Protocol(String),
    /// No model of the allowlist is installed.
    NoModel {
        installed: Vec<String>,
        suggestion: String,
    },
    /// The client could not be set up.
    Client(String),
}

impl fmt::Display for ProviderError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            ProviderError::Config(err) => err.fmt(f),
            ProviderError::Guard(err) => write!(f, "la guardia de coste no lo permite: {err}"),
            ProviderError::Unreachable { url } => write!(
                f,
                "no hay ningún servidor de modelos en {url}. ¿Está en marcha? Con Ollama: «ollama serve»"
            ),
            ProviderError::Timeout { url } => {
                write!(f, "el servidor de modelos de {url} no responde a tiempo")
            }
            ProviderError::Http { status, message } if message.is_empty() => {
                write!(f, "el servidor de modelos respondió con el error {status}")
            }
            ProviderError::Http { status, message } => {
                write!(
                    f,
                    "el servidor de modelos respondió con el error {status}: {message}"
                )
            }
            ProviderError::NotFound { model, message } => write!(
                f,
                "el servidor no encuentra el modelo «{model}» ({message}). Si usas Ollama, instálalo con «ollama pull {model}»; si no, revisa base_url"
            ),
            ProviderError::Server(message) => {
                write!(f, "el servidor de modelos dio un error: {message}")
            }
            ProviderError::Protocol(detail) => {
                write!(
                    f,
                    "no entiendo la respuesta del servidor de modelos: {detail}"
                )
            }
            ProviderError::NoModel {
                installed,
                suggestion,
            } => {
                write!(f, "no hay instalado ningún modelo de la lista blanca")?;
                if !installed.is_empty() {
                    write!(f, " (el servidor tiene: {})", installed.join(", "))?;
                }
                write!(f, ". Con Ollama: «ollama pull {suggestion}»")
            }
            ProviderError::Client(detail) => {
                write!(
                    f,
                    "no puedo preparar la conexión con el servidor de modelos: {detail}"
                )
            }
        }
    }
}

impl std::error::Error for ProviderError {}

impl From<GuardError> for ProviderError {
    fn from(err: GuardError) -> Self {
        ProviderError::Guard(err)
    }
}

impl From<ConfigError> for ProviderError {
    fn from(err: ConfigError) -> Self {
        ProviderError::Config(err)
    }
}

/// The scripted provider, for tests without a network.
#[derive(Debug, Clone)]
pub struct Mock {
    reply: String,
    delay: Duration,
}

impl Mock {
    pub fn new(config: &crate::config::MockConfig) -> Self {
        Mock {
            reply: config.reply.clone(),
            delay: Duration::from_millis(config.delay_ms),
        }
    }

    pub async fn chat(
        &self,
        request: &ChatRequest,
        sink: &mut (dyn FnMut(Event<'_>) + Send),
    ) -> Result<Stats, ProviderError> {
        let mut meter = Meter::start();
        let reply = self.reply.replace("{prompt}", request.prompt());
        let limit = request.max_tokens.map_or(usize::MAX, |n| n as usize);
        let mut finish = "stop";
        for (count, word) in reply.split_inclusive(' ').enumerate() {
            if count == limit {
                finish = "length";
                break;
            }
            if !self.delay.is_zero() {
                tokio::time::sleep(self.delay).await;
            }
            let event = Event::Content(word);
            meter.token(&event);
            sink(event);
        }
        Ok(meter.finish("mock", "mock", None, None, Some(finish.to_string()), false))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::config::MockConfig;

    #[tokio::test]
    async fn the_mock_streams_its_reply_word_by_word() {
        let mock = Mock::new(&MockConfig {
            reply: "Has dicho: {prompt}".into(),
            delay_ms: 0,
        });
        let request = ChatRequest {
            messages: vec![Message::system("x"), Message::user("hola Uriel")],
            max_tokens: None,
        };
        let mut words = Vec::new();
        let stats = mock
            .chat(&request, &mut |event| {
                if let Event::Content(text) = event {
                    words.push(text.to_string());
                }
            })
            .await
            .unwrap();
        assert_eq!(words, vec!["Has ", "dicho: ", "hola ", "Uriel"]);
        assert_eq!(stats.provider, "mock");
        assert_eq!(stats.completion_tokens, Some(4));
        assert!(stats.tokens_estimated);
        assert_eq!(stats.finish_reason.as_deref(), Some("stop"));
        assert!(stats.ttft_ms.is_some() && stats.first_content_ms.is_some());
    }

    #[tokio::test]
    async fn the_mock_honours_max_tokens() {
        let mock = Mock::new(&MockConfig {
            reply: "uno dos tres".into(),
            delay_ms: 1,
        });
        let request = ChatRequest {
            messages: vec![Message::user("x")],
            max_tokens: Some(1),
        };
        let mut text = String::new();
        let stats = mock
            .chat(&request, &mut |event| {
                if let Event::Content(piece) = event {
                    text.push_str(piece);
                }
            })
            .await
            .unwrap();
        assert_eq!(text, "uno ");
        assert_eq!(stats.finish_reason.as_deref(), Some("length"));
    }

    #[test]
    fn the_meter_measures_speed_between_first_and_last_token() {
        let start = Instant::now() - Duration::from_millis(1000);
        let mut meter = Meter::since(start);
        meter.first_token = Some(Duration::from_millis(200));
        meter.first_content = Some(Duration::from_millis(400));
        meter.last_token = Some(Duration::from_millis(1200));
        meter.chunks = 3;
        let stats = meter.finish("local", "m", Some(12), Some(21), None, true);
        assert_eq!(stats.ttft_ms, Some(200));
        assert_eq!(stats.first_content_ms, Some(400));
        assert_eq!(stats.tokens_per_sec, Some(20.0));
        assert!(!stats.tokens_estimated);

        let stats = meter.finish("local", "m", None, None, None, false);
        assert_eq!(stats.completion_tokens, Some(3));
        assert!(stats.tokens_estimated);
        assert_eq!(stats.tokens_per_sec, Some(2.0));
    }

    #[test]
    fn errors_speak_to_the_person() {
        let err = ProviderError::NoModel {
            installed: vec!["llama9:70b".into()],
            suggestion: "qwen3.5:4b".into(),
        };
        assert_eq!(
            err.to_string(),
            "no hay instalado ningún modelo de la lista blanca (el servidor tiene: llama9:70b). Con Ollama: «ollama pull qwen3.5:4b»"
        );
        let err = ProviderError::Http {
            status: 500,
            message: String::new(),
        };
        assert_eq!(
            err.to_string(),
            "el servidor de modelos respondió con el error 500"
        );
    }
}
