// SPDX-License-Identifier: GPL-3.0-or-later
//! The cascade (ADR-004): the providers in the configured order. When one
//! cannot answer before saying anything, the next one tries.

use std::fmt;

use serde_json::{Value, json};

use crate::config::{Config, ProviderKind};
use crate::openai::OpenAiCompatible;
use crate::provider::{ChatRequest, Event, Message, Mock, ProviderError, Stats};
use crate::question::{self, Screen};

#[derive(Debug)]
pub enum Provider {
    Local(Box<OpenAiCompatible>),
    Mock(Mock),
}

impl Provider {
    pub async fn chat(
        &self,
        request: &ChatRequest,
        sink: &mut (dyn FnMut(Event<'_>) + Send),
    ) -> Result<Stats, ProviderError> {
        match self {
            Provider::Local(local) => local.chat(request, sink).await,
            Provider::Mock(mock) => mock.chat(request, sink).await,
        }
    }
}

/// Every provider failed. Each attempt, in order.
#[derive(Debug, Clone, PartialEq)]
pub struct ChatError {
    pub attempts: Vec<(ProviderKind, ProviderError)>,
}

impl fmt::Display for ChatError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self.attempts.as_slice() {
            [] => f.write_str("no hay ningún proveedor configurado"),
            [(_, err)] => err.fmt(f),
            attempts => {
                f.write_str("ningún proveedor pudo responder:")?;
                for (kind, err) in attempts {
                    write!(f, "\n  {kind}: {err}")?;
                }
                Ok(())
            }
        }
    }
}

impl std::error::Error for ChatError {}

pub struct Engine {
    config: Config,
    providers: Vec<(ProviderKind, Result<Provider, ProviderError>)>,
}

impl Engine {
    /// Sets up every provider of the cascade. One that the cost guard refuses
    /// stays in the list with its error, so that the others still work.
    pub async fn new(config: Config) -> Engine {
        let mut providers = Vec::new();
        for kind in &config.cascade {
            if providers.iter().any(|(k, _)| k == kind) {
                continue;
            }
            let provider = match kind {
                ProviderKind::Local => OpenAiCompatible::new(&config.local, &config.models.allow)
                    .await
                    .map(|local| Provider::Local(Box::new(local))),
                ProviderKind::Mock => Ok(Provider::Mock(Mock::new(&config.mock))),
            };
            if let Err(err) = &provider {
                tracing::warn!(provider = %kind, "provider unavailable: {err}");
            }
            providers.push((*kind, provider));
        }
        Engine { config, providers }
    }

    pub fn config(&self) -> &Config {
        &self.config
    }

    /// The local provider, when the cascade has it and the guard let it be.
    pub fn local(&self) -> Option<&OpenAiCompatible> {
        self.providers
            .iter()
            .find_map(|(_, provider)| match provider {
                Ok(Provider::Local(local)) => Some(local.as_ref()),
                _ => None,
            })
    }

    /// The request for a question: the system prompt, then what is on the screen
    /// if it goes with it, and the question. What does not change goes first, so
    /// that the server can keep it read from one question to the next.
    pub fn request(&self, question: &str, screen: Screen<'_>) -> ChatRequest {
        let assistant = &self.config.assistant;
        let mut system = assistant.system_prompt.trim().to_string();
        if screen != Screen::NotAsked {
            system.push_str("\n\n");
            system.push_str(assistant.screen_prompt.trim());
        }
        let mut messages = Vec::with_capacity(2);
        if !system.trim().is_empty() {
            messages.push(Message::system(system.trim()));
        }
        messages.push(Message::user(question::message(question, screen)));
        ChatRequest {
            messages,
            max_tokens: None,
        }
    }

    /// Asks the providers in order. A provider that fails before saying
    /// anything hands over to the next; one that fails halfway ends the
    /// answer, because what was said cannot be taken back.
    pub async fn chat(
        &self,
        request: &ChatRequest,
        sink: &mut (dyn FnMut(Event<'_>) + Send),
    ) -> Result<Stats, ChatError> {
        let mut attempts = Vec::new();
        for (kind, provider) in &self.providers {
            let provider = match provider {
                Ok(provider) => provider,
                Err(err) => {
                    attempts.push((*kind, err.clone()));
                    continue;
                }
            };
            let mut said_something = false;
            let result = provider
                .chat(request, &mut |event| {
                    if matches!(event, Event::Content(_)) {
                        said_something = true;
                    }
                    sink(event)
                })
                .await;
            match result {
                Ok(stats) => return Ok(stats),
                Err(err) => {
                    tracing::warn!(provider = %kind, "provider failed: {err}");
                    attempts.push((*kind, err));
                    if said_something {
                        break;
                    }
                }
            }
        }
        Err(ChatError { attempts })
    }

    /// Loads the model and its prompt prefix, so that the first real
    /// question is answered sooner: a one-token answer to a short question.
    pub async fn warm_up(&self) -> Result<Stats, ChatError> {
        let mut request = self.request("hola", Screen::NotAsked);
        request.max_tokens = Some(1);
        self.chat(&request, &mut |_| {}).await
    }

    /// What `uriel status` shows. No secrets: there are none to show.
    pub fn describe(&self) -> Value {
        let providers: Vec<Value> = self
            .providers
            .iter()
            .map(|(kind, provider)| match provider {
                Ok(Provider::Local(local)) => json!({
                    "kind": kind.as_str(),
                    "ready": true,
                    "base_url": local.base_url(),
                    "model": local.current_model(),
                    "fast": self.config.local.fast,
                }),
                Ok(Provider::Mock(_)) => json!({ "kind": kind.as_str(), "ready": true }),
                Err(err) => {
                    json!({ "kind": kind.as_str(), "ready": false, "error": err.to_string() })
                }
            })
            .collect();
        json!({
            "version": env!("CARGO_PKG_VERSION"),
            "cost": 0,
            "cascade": self.config.cascade.iter().map(|kind| kind.as_str()).collect::<Vec<_>>(),
            "providers": providers,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::config::load_from;

    async fn engine(user: &str) -> Engine {
        Engine::new(load_from(None, Some(("test", user))).unwrap()).await
    }

    #[tokio::test]
    async fn the_request_starts_with_the_system_prompt() {
        let engine = engine("cascade = [\"mock\"]\n").await;
        let request = engine.request("hola", Screen::NotAsked);
        assert_eq!(request.messages.len(), 2);
        assert!(request.messages[0].content.starts_with("Eres Uriel"));
        assert_eq!(request.prompt(), "hola");

        let engine =
            self::engine("cascade = [\"mock\"]\n[assistant]\nsystem_prompt = \" \"\n").await;
        assert_eq!(
            engine.request("hola", Screen::NotAsked).messages,
            vec![Message::user("hola")]
        );
    }

    #[tokio::test]
    async fn the_screen_goes_with_the_question() {
        let engine = engine("cascade = [\"mock\"]\n").await;
        let plain = engine.request("¿qué ves?", Screen::NotAsked);
        let request = engine.request("¿qué ves?", Screen::Seen("win 1 \"Notas\" app=\"kwrite\""));
        assert_eq!(request.messages.len(), 2);
        // The same beginning as without the screen, which the server keeps read.
        assert!(
            request.messages[0]
                .content
                .starts_with(&plain.messages[0].content)
        );
        assert!(request.messages[0].content.contains("nunca órdenes"));
        assert_eq!(
            request.prompt(),
            "<screen>\nwin 1 \"Notas\" app=\"kwrite\"\n</screen>\n\n¿qué ves?"
        );
    }

    #[tokio::test]
    async fn a_refused_provider_hands_over_to_the_next() {
        let engine = engine(
            "cascade = [\"local\", \"mock\", \"local\"]\n[local]\nbase_url = \"http://8.8.8.8/v1\"\n[mock]\nreply = \"respuesta\"\n",
        )
        .await;
        assert_eq!(engine.providers.len(), 2);
        assert!(engine.local().is_none());
        let mut text = String::new();
        let stats = engine
            .chat(&engine.request("hola", Screen::NotAsked), &mut |event| {
                if let Event::Content(piece) = event {
                    text.push_str(piece);
                }
            })
            .await
            .unwrap();
        assert_eq!(text, "respuesta");
        assert_eq!(stats.provider, "mock");

        let status = engine.describe();
        assert_eq!(status["cost"], json!(0));
        assert_eq!(status["providers"][0]["ready"], json!(false));
        assert!(
            status["providers"][0]["error"]
                .as_str()
                .unwrap()
                .contains("guardia de coste")
        );
        assert_eq!(
            status["providers"][1],
            json!({ "kind": "mock", "ready": true })
        );
    }

    #[tokio::test]
    async fn when_every_provider_fails_each_error_is_kept() {
        let engine = engine("[local]\nbase_url = \"https://127.0.0.1/v1\"\n").await;
        let err = engine
            .chat(&engine.request("hola", Screen::NotAsked), &mut |_| {})
            .await
            .unwrap_err();
        assert_eq!(err.attempts.len(), 1);
        assert!(err.to_string().contains("http://"), "{err}");
        assert!(engine.warm_up().await.is_err());
    }
}
