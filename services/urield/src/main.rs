// SPDX-License-Identifier: GPL-3.0-or-later
//! urield: Uriel's user service (docs/asistente/PLAN.md, phase A1).
//!
//! It owns `io.github.isaactrivi14.Uriel1` on the session bus. A program asks
//! with `Ask`, then calls `Next` until the answer is done: each call returns
//! the text that arrived since the last one, or waits a few seconds for more.
//! Answers are never broadcast: only the program that asked can read them.

use std::collections::HashMap;
use std::io::IsTerminal;
use std::path::PathBuf;
use std::process::ExitCode;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

use serde_json::json;
use tokio::sync::watch;
use tokio::task::AbortHandle;
use uriel_core::config;
use uriel_core::metrics::{self, Record};
use uriel_core::{Engine, Event, Stats, bus};
use zbus::{fdo, interface, message::Header};

/// How long `Next` waits for more text before returning empty-handed.
const POLL: Duration = Duration::from_secs(5);
/// Answers being written at the same time.
const MAX_RUNNING: usize = 4;
/// A request whose program stopped asking for its answer is dropped.
const ABANDONED_AFTER: Duration = Duration::from_secs(30);
/// A finished answer that nobody collects is dropped.
const UNCOLLECTED_AFTER: Duration = Duration::from_secs(60);

struct Request {
    /// The unique bus name of the program that asked.
    owner: String,
    text: String,
    /// How much of `text` was already returned.
    read: usize,
    /// `None` while the answer is being written.
    outcome: Option<Result<Stats, String>>,
    changed: watch::Sender<()>,
    abort: Option<AbortHandle>,
    last_poll: Instant,
    finished_at: Option<Instant>,
}

struct Shared {
    engine: tokio::sync::Mutex<Arc<Engine>>,
    requests: Mutex<HashMap<u64, Request>>,
    next_id: AtomicU64,
    metrics: Option<PathBuf>,
}

impl Shared {
    fn requests(&self) -> std::sync::MutexGuard<'_, HashMap<u64, Request>> {
        self.requests.lock().unwrap_or_else(|e| e.into_inner())
    }

    /// The engine for the current configuration. The configuration is read
    /// again on every call, so a change applies to the next question.
    async fn engine(&self) -> Result<Arc<Engine>, String> {
        let config = config::load().map_err(|err| err.to_string())?;
        let mut engine = self.engine.lock().await;
        if engine.config() != &config {
            tracing::info!("configuration changed; setting up the providers again");
            *engine = Arc::new(Engine::new(config).await);
        }
        Ok(engine.clone())
    }

    fn record(&self, record: &Record<'_>) {
        if let Some(path) = &self.metrics
            && let Err(err) = metrics::append(path, record)
        {
            tracing::warn!("cannot write the metrics to {}: {err}", path.display());
        }
    }

    /// Drops the requests of programs that went away and the answers that
    /// nobody collected.
    fn sweep(&self) {
        let now = Instant::now();
        let mut abandoned = 0;
        self.requests().retain(|_, request| {
            let keep = match request.finished_at {
                Some(at) => now.duration_since(at) < UNCOLLECTED_AFTER,
                None => now.duration_since(request.last_poll) < ABANDONED_AFTER,
            };
            if !keep && request.outcome.is_none() {
                abandoned += 1;
                if let Some(abort) = &request.abort {
                    abort.abort();
                }
            }
            keep
        });
        for _ in 0..abandoned {
            self.record(&Record::new("cancelled", None));
        }
    }
}

struct Service {
    shared: Arc<Shared>,
}

fn caller(header: &Header<'_>) -> fdo::Result<String> {
    header
        .sender()
        .map(|name| name.to_string())
        .ok_or_else(|| fdo::Error::AccessDenied("no sé qué programa pregunta".into()))
}

#[interface(name = "io.github.isaactrivi14.Uriel1")]
impl Service {
    /// Starts an answer and returns its number.
    async fn ask(&self, prompt: String, #[zbus(header)] header: Header<'_>) -> fdo::Result<u64> {
        let owner = caller(&header)?;
        let prompt = prompt.trim().to_string();
        if prompt.is_empty() {
            return Err(fdo::Error::InvalidArgs("la pregunta está vacía".into()));
        }
        if prompt.len() > bus::MAX_PROMPT_BYTES {
            return Err(fdo::Error::LimitsExceeded(format!(
                "la pregunta es demasiado larga: el máximo son {} KiB",
                bus::MAX_PROMPT_BYTES / 1024
            )));
        }
        let engine = self.shared.engine().await.map_err(fdo::Error::Failed)?;
        let id = self.shared.next_id.fetch_add(1, Ordering::Relaxed);
        {
            let mut requests = self.shared.requests();
            let running = requests.values().filter(|r| r.outcome.is_none()).count();
            if running >= MAX_RUNNING {
                return Err(fdo::Error::LimitsExceeded(format!(
                    "Uriel ya está respondiendo a {MAX_RUNNING} preguntas; espera a que termine alguna"
                )));
            }
            requests.insert(
                id,
                Request {
                    owner,
                    text: String::new(),
                    read: 0,
                    outcome: None,
                    changed: watch::channel(()).0,
                    abort: None,
                    last_poll: Instant::now(),
                    finished_at: None,
                },
            );
        }

        let shared = self.shared.clone();
        let task = tokio::spawn(async move {
            let request = engine.request(&prompt);
            let writer = shared.clone();
            let result = engine
                .chat(&request, &mut move |event| {
                    if let Event::Content(piece) = event
                        && let Some(request) = writer.requests().get_mut(&id)
                    {
                        request.text.push_str(piece);
                        request.changed.send_replace(());
                    }
                })
                .await;
            match &result {
                Ok(stats) => {
                    tracing::info!(
                        provider = %stats.provider,
                        model = %stats.model,
                        ttft_ms = stats.ttft_ms,
                        tokens_per_sec = stats.tokens_per_sec,
                        "answered"
                    );
                    shared.record(&Record::new("ok", Some(stats)));
                }
                Err(err) => {
                    tracing::warn!("no answer: {err}");
                    let mut record = Record::new("error", None);
                    record.providers =
                        Some(err.attempts.iter().map(|(kind, _)| kind.as_str()).collect());
                    shared.record(&record);
                }
            }
            if let Some(request) = shared.requests().get_mut(&id) {
                request.outcome = Some(result.map_err(|err| err.to_string()));
                request.finished_at = Some(Instant::now());
                request.changed.send_replace(());
            }
        });
        if let Some(request) = self.shared.requests().get_mut(&id) {
            request.abort = Some(task.abort_handle());
        }
        Ok(id)
    }

    /// The text since the last call, whether the answer is done and, when it
    /// is, its measurements as JSON. A failed answer ends with an error.
    async fn next(
        &self,
        id: u64,
        #[zbus(header)] header: Header<'_>,
    ) -> fdo::Result<(String, bool, String)> {
        let owner = caller(&header)?;
        let deadline = tokio::time::Instant::now() + POLL;
        loop {
            let mut changed = {
                let mut requests = self.shared.requests();
                let Some(request) = requests.get_mut(&id) else {
                    return Err(fdo::Error::UnknownObject(format!(
                        "no hay ninguna pregunta {id}"
                    )));
                };
                if request.owner != owner {
                    return Err(fdo::Error::AccessDenied(format!(
                        "la pregunta {id} es de otro programa"
                    )));
                }
                request.last_poll = Instant::now();
                if request.read < request.text.len() {
                    let piece = request.text[request.read..].to_string();
                    request.read = request.text.len();
                    return Ok((piece, false, String::new()));
                }
                match request.outcome.take() {
                    Some(Ok(stats)) => {
                        requests.remove(&id);
                        let stats = serde_json::to_string(&stats).unwrap_or_default();
                        return Ok((String::new(), true, stats));
                    }
                    Some(Err(message)) => {
                        requests.remove(&id);
                        return Err(fdo::Error::Failed(message));
                    }
                    None => request.changed.subscribe(),
                }
            };
            if tokio::time::timeout_at(deadline, changed.changed())
                .await
                .is_err()
            {
                return Ok((String::new(), false, String::new()));
            }
        }
    }

    /// Stops an answer.
    async fn cancel(&self, id: u64, #[zbus(header)] header: Header<'_>) -> fdo::Result<()> {
        let owner = caller(&header)?;
        let removed = {
            let mut requests = self.shared.requests();
            match requests.get(&id) {
                None => return Ok(()),
                Some(request) if request.owner != owner => {
                    return Err(fdo::Error::AccessDenied(format!(
                        "la pregunta {id} es de otro programa"
                    )));
                }
                Some(_) => requests.remove(&id),
            }
        };
        if let Some(request) = removed
            && request.outcome.is_none()
        {
            if let Some(abort) = request.abort {
                abort.abort();
            }
            self.shared.record(&Record::new("cancelled", None));
        }
        Ok(())
    }

    /// The version, the providers and the questions in progress, as JSON.
    async fn status(&self) -> fdo::Result<String> {
        let engine = self.shared.engine().await.map_err(fdo::Error::Failed)?;
        let mut status = engine.describe();
        let running = self
            .shared
            .requests()
            .values()
            .filter(|r| r.outcome.is_none())
            .count();
        status["running"] = json!(running);
        Ok(status.to_string())
    }
}

fn init_logging() {
    let level = std::env::var("URIEL_LOG")
        .ok()
        .and_then(|text| text.parse::<tracing::Level>().ok())
        .unwrap_or(tracing::Level::INFO);
    tracing_subscriber::fmt()
        .with_writer(std::io::stderr)
        .with_ansi(std::io::stderr().is_terminal())
        .with_max_level(level)
        .with_target(false)
        .init();
}

#[tokio::main]
async fn main() -> ExitCode {
    let mut args = std::env::args().skip(1);
    match args.next().as_deref() {
        None => {}
        Some("--version" | "-V") => {
            println!("urield {}", env!("CARGO_PKG_VERSION"));
            return ExitCode::SUCCESS;
        }
        Some(_) => {
            eprintln!(
                "urield es el servicio de Uriel y no tiene opciones, salvo --version. Para hablar con Uriel, usa «uriel»."
            );
            return ExitCode::from(2);
        }
    }
    init_logging();

    let config = match config::load() {
        Ok(config) => config,
        Err(err) => {
            tracing::error!("{err}; using the defaults until it is fixed");
            config::load_from(None, None).expect("the built-in configuration is valid")
        }
    };
    let warm_up = config.local.warmup;
    let engine = Arc::new(Engine::new(config).await);
    let shared = Arc::new(Shared {
        engine: tokio::sync::Mutex::new(engine.clone()),
        requests: Mutex::new(HashMap::new()),
        next_id: AtomicU64::new(1),
        metrics: metrics::default_path(),
    });

    let connection = zbus::connection::Builder::session()
        .name(bus::NAME)
        .serve_at(
            bus::PATH,
            Service {
                shared: shared.clone(),
            },
        )
        .build()
        .await;
    let _connection = match connection {
        Ok(connection) => connection,
        Err(err) => {
            tracing::error!("cannot own {} on the session bus: {err}", bus::NAME);
            return ExitCode::FAILURE;
        }
    };
    tracing::info!(
        version = env!("CARGO_PKG_VERSION"),
        "urield ready on {}",
        bus::NAME
    );

    if warm_up {
        tokio::spawn(async move {
            match engine.warm_up().await {
                Ok(stats) => tracing::info!(
                    provider = %stats.provider,
                    model = %stats.model,
                    total_ms = stats.total_ms,
                    "model warmed up"
                ),
                Err(err) => tracing::warn!("warm-up failed: {err}"),
            }
        });
    }

    let sweeper = shared.clone();
    tokio::spawn(async move {
        let mut tick = tokio::time::interval(Duration::from_secs(5));
        loop {
            tick.tick().await;
            sweeper.sweep();
        }
    });

    let mut terminate =
        match tokio::signal::unix::signal(tokio::signal::unix::SignalKind::terminate()) {
            Ok(signal) => signal,
            Err(err) => {
                tracing::error!("cannot listen for SIGTERM: {err}");
                return ExitCode::FAILURE;
            }
        };
    tokio::select! {
        _ = terminate.recv() => {}
        _ = tokio::signal::ctrl_c() => {}
    }
    tracing::info!("urield stopping");
    ExitCode::SUCCESS
}
