// SPDX-License-Identifier: GPL-3.0-or-later
//! The core of Uriel, the LUCIUS assistant (docs/asistente/PLAN.md, phase A1):
//! configuration, the cost guard, the providers and local metrics. The
//! `urield` service and the `uriel` command are built on it.
//!
//! Zero cost (ADR-004): every provider here is local or scripted. There is no
//! code that could reach a paid model.

pub mod config;
pub mod engine;
pub mod guard;
pub mod metrics;
pub mod openai;
pub mod provider;
pub mod question;
pub mod sse;

pub use config::{Config, ProviderKind};
pub use engine::{ChatError, Engine};
pub use provider::{ChatRequest, Event, Message, ProviderError, Role, Stats};
pub use question::{Look, Screen};

/// The well-known D-Bus name, object path and interface of `urield`.
pub mod bus {
    pub const NAME: &str = "io.github.isaactrivi14.Uriel1";
    pub const PATH: &str = "/io/github/isaactrivi14/Uriel1";
    pub const INTERFACE: &str = "io.github.isaactrivi14.Uriel1";
    /// The longest question `urield` takes, in bytes.
    pub const MAX_PROMPT_BYTES: usize = 32 * 1024;
}
