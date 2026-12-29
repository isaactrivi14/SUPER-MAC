// SPDX-License-Identifier: GPL-3.0-or-later
//! urield: Uriel's user service (docs/asistente/PLAN.md, phase A1).
//!
//! It owns `io.github.isaactrivi14.Uriel1` on the session bus. A program asks
//! with `Ask`, then calls `Next` until the answer is done: each call returns
//! the text that arrived since the last one, or waits a few seconds for more.
//! Answers are never broadcast: only the program that asked can read them.
//! `Screen` reads what is on the screen through the accessibility tree (A2),
//! and KWin says where each window is, through a script that urield loads in it.

use std::collections::HashMap;
use std::io::{ErrorKind, IsTerminal};
use std::os::unix::fs::MetadataExt;
use std::path::{Path, PathBuf};
use std::process::ExitCode;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant, SystemTime};

use serde_json::json;
use tokio::sync::{Notify, watch};
use tokio::task::AbortHandle;
use uriel_core::config;
use uriel_core::metrics::{self, Record};
use uriel_core::{Engine, Event, Screen, Stats, bus};
use zbus::{fdo, interface, message::Header};

/// How long `Next` waits for more text before returning empty-handed.
const POLL: Duration = Duration::from_secs(5);
/// Elements of the active window that go with a question, at most.
const NODES_TO_ANSWER: u32 = 400;
/// Answers being written at the same time.
const MAX_RUNNING: usize = 4;
/// A request whose program stopped asking for its answer is dropped.
const ABANDONED_AFTER: Duration = Duration::from_secs(30);
/// A finished answer that nobody collects is dropped.
const UNCOLLECTED_AFTER: Duration = Duration::from_secs(60);
/// Seconds between the tries to reach KWin when urield starts: it comes a little
/// later than urield in a session, and never in one without a screen.
const KWIN_TRIES: [u64; 8] = [0, 1, 1, 2, 3, 5, 10, 20];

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

#[derive(Debug, Clone, PartialEq, Eq)]
struct FileStamp {
    modified: Option<SystemTime>,
    len: u64,
    inode: u64,
}

#[derive(Debug, Clone, PartialEq, Eq)]
struct ConfigStamp {
    system: Option<FileStamp>,
    user_path: Option<PathBuf>,
    user: Option<FileStamp>,
}

/// Returns `Some(None)` when the file does not exist, `Some(Some(_))` when it
/// exists, and `None` if metadata cannot be read (so callers fall back to load).
fn file_stamp(path: &Path) -> Option<Option<FileStamp>> {
    match std::fs::metadata(path) {
        Ok(meta) => Some(Some(FileStamp {
            modified: meta.modified().ok(),
            len: meta.len(),
            inode: meta.ino(),
        })),
        Err(err) if err.kind() == ErrorKind::NotFound => Some(None),
        Err(_) => None,
    }
}

fn config_stamp() -> Option<ConfigStamp> {
    let system = file_stamp(Path::new(config::SYSTEM_PATH))?;
    let user_path = config::user_path();
    let user = match user_path.as_deref() {
        Some(path) => file_stamp(path)?,
        None => None,
    };
    Some(ConfigStamp {
        system,
        user_path,
        user,
    })
}

struct EngineState {
    engine: Arc<Engine>,
    stamp: Option<ConfigStamp>,
}

struct Shared {
    engine: tokio::sync::Mutex<EngineState>,
    /// The connection to the accessibility bus, opened on the first reading.
    screen: tokio::sync::Mutex<Option<uriel_screen::Reader>>,
    /// Where the windows are, as KWin tells it.
    desktop: Arc<uriel_screen::Desktop>,
    requests: Mutex<HashMap<u64, Request>>,
    /// Wakes the request sweeper only when a request is added.
    sweep_wake: Arc<Notify>,
    next_id: AtomicU64,
    metrics: Option<PathBuf>,
}

impl Shared {
    fn requests(&self) -> std::sync::MutexGuard<'_, HashMap<u64, Request>> {
        self.requests.lock().unwrap_or_else(|e| e.into_inner())
    }

    /// The engine for the current configuration. Metadata is checked on every
    /// call so unchanged files skip disk reads and TOML parsing, while edits
    /// apply to the next question.
    async fn engine(&self) -> Result<Arc<Engine>, String> {
        let stamp = config_stamp();
        let mut state = self.engine.lock().await;
        if stamp.is_some() && state.stamp == stamp {
            return Ok(state.engine.clone());
        }
        let config = config::load().map_err(|err| err.to_string())?;
        state.stamp = stamp;
        if state.engine.config() != &config {
            tracing::info!("configuration changed; setting up the providers again");
            state.engine = Arc::new(Engine::new(config).await);
        }
        Ok(state.engine.clone())
    }

    /// Reads the screen, and turns the accessibility of the session on if needed.
    async fn read_screen(
        &self,
        connection: &zbus::Connection,
        max_nodes: u32,
    ) -> Result<uriel_screen::Snapshot, String> {
        let limits = uriel_screen::Limits {
            max_nodes: max_nodes.clamp(1, 5000),
            ..uriel_screen::Limits::default()
        };
        let enabled_now = uriel_screen::ensure_enabled(connection)
            .await
            .map_err(|err| err.to_string())?;
        // Without KWin, the reading only lacks the places.
        if let Err(err) = self.desktop.attach(connection).await {
            tracing::debug!("no places on the screen: {err}");
        }
        let mut reader = self.screen.lock().await;
        let mut last_error = None;
        // A cached connection can be stale (the accessibility bus restarted):
        // the second attempt opens a new one.
        for _ in 0..2 {
            if reader.is_none() {
                match uriel_screen::Reader::connect(connection, &limits).await {
                    Ok(new) => *reader = Some(new),
                    Err(err) => return Err(err.to_string()),
                }
            }
            let Some(current) = reader.as_ref() else {
                continue;
            };
            match current.snapshot(&limits, &self.desktop).await {
                Ok(mut snapshot) => {
                    snapshot.enabled_now = enabled_now;
                    let placed = snapshot
                        .active
                        .as_ref()
                        .is_some_and(|root| root.rect.is_some());
                    tracing::info!(
                        windows = snapshot.windows.len(),
                        nodes = snapshot.nodes,
                        placed,
                        truncated = snapshot.truncated,
                        unresponsive = snapshot.unresponsive,
                        elapsed_ms = snapshot.elapsed_ms,
                        "screen read"
                    );
                    return Ok(snapshot);
                }
                Err(err) => {
                    tracing::warn!("reading the screen failed: {err}");
                    last_error = Some(err.to_string());
                    *reader = None;
                }
            }
        }
        Err(last_error.unwrap_or_else(|| "no pude leer la pantalla".into()))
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

impl Service {
    /// Starts an answer to `owner` and returns its number. `look` says whether to
    /// look at the screen first; without it, the configuration and the question
    /// decide.
    async fn start(
        &self,
        prompt: &str,
        look: Option<bool>,
        owner: String,
        connection: &zbus::Connection,
    ) -> fdo::Result<u64> {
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
        self.shared.sweep_wake.notify_one();

        let shared = self.shared.clone();
        let connection = connection.clone();
        let task = tokio::spawn(async move {
            let assistant = &engine.config().assistant;
            let seen = if look.unwrap_or_else(|| assistant.screen.at_the_screen_for(&prompt)) {
                Some(shared.read_screen(&connection, NODES_TO_ANSWER).await)
            } else {
                None
            };
            let text = match &seen {
                Some(Ok(snapshot)) => {
                    uriel_screen::compact_within(snapshot, assistant.screen_max_chars)
                }
                _ => String::new(),
            };
            let screen = match &seen {
                None => Screen::NotAsked,
                Some(Err(_)) => Screen::Unreadable,
                Some(Ok(_)) => Screen::Seen(&text),
            };
            let request = engine.request(&prompt, screen);
            let writer = shared.clone();
            let mut result = engine
                .chat(&request, &mut move |event| {
                    if let Event::Content(piece) = event
                        && let Some(request) = writer.requests().get_mut(&id)
                    {
                        request.text.push_str(piece);
                        request.changed.send_replace(());
                    }
                })
                .await;
            if let (Ok(stats), Some(Ok(snapshot))) = (&mut result, &seen) {
                stats.screen_ms = Some(snapshot.elapsed_ms);
            }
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
}

#[interface(name = "io.github.isaactrivi14.Uriel1")]
impl Service {
    /// Starts an answer and returns its number. If the question is about the
    /// screen, Uriel looks at it first.
    async fn ask(
        &self,
        prompt: &str,
        #[zbus(header)] header: Header<'_>,
        #[zbus(connection)] connection: &zbus::Connection,
    ) -> fdo::Result<u64> {
        self.start(prompt, None, caller(&header)?, connection).await
    }

    /// The same, but the program that asks says whether Uriel looks at the screen.
    async fn ask_looking(
        &self,
        prompt: &str,
        look: bool,
        #[zbus(header)] header: Header<'_>,
        #[zbus(connection)] connection: &zbus::Connection,
    ) -> fdo::Result<u64> {
        self.start(prompt, Some(look), caller(&header)?, connection)
            .await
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

    /// What is on the screen, as JSON: the open windows and the tree of the
    /// active one, with at most `max_nodes` elements. The text never goes to
    /// the log.
    async fn screen(
        &self,
        max_nodes: u32,
        #[zbus(connection)] connection: &zbus::Connection,
    ) -> fdo::Result<String> {
        let snapshot = self
            .shared
            .read_screen(connection, max_nodes)
            .await
            .map_err(fdo::Error::Failed)?;
        serde_json::to_string(&snapshot).map_err(|err| fdo::Error::Failed(err.to_string()))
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

/// Asks KWin to tell its windows as soon as it is there, so that Uriel knows
/// which one was in use before its own bar opened.
async fn reach_kwin(desktop: &uriel_screen::Desktop, session: &zbus::Connection) {
    for wait in KWIN_TRIES {
        tokio::time::sleep(Duration::from_secs(wait)).await;
        match desktop.attach(session).await {
            Ok(()) => {
                tracing::info!("KWin tells where the windows are");
                return;
            }
            Err(uriel_screen::AttachError::NoKwin) => {}
            Err(err) => tracing::warn!("no places on the screen: {err}"),
        }
    }
    tracing::debug!("no KWin in this session yet; each reading looks for it again");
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

#[tokio::main(flavor = "current_thread")]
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

    let initial_stamp = config_stamp();
    let (config, stamp) = match config::load() {
        Ok(config) => (config, initial_stamp),
        Err(err) => {
            tracing::error!("{err}; using the defaults until it is fixed");
            (
                config::load_from(None, None).expect("the built-in configuration is valid"),
                None,
            )
        }
    };
    let warm_up = config.local.warmup;
    let engine = Arc::new(Engine::new(config).await);
    let shared = Arc::new(Shared {
        engine: tokio::sync::Mutex::new(EngineState {
            engine: engine.clone(),
            stamp,
        }),
        screen: tokio::sync::Mutex::new(None),
        desktop: Arc::default(),
        requests: Mutex::new(HashMap::new()),
        sweep_wake: Arc::new(Notify::new()),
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
        .serve_at(uriel_screen::WINDOWS_PATH, shared.desktop.inbox())
        .build()
        .await;
    let connection = match connection {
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

    // Uriel sees the screen through the accessibility tree, which Qt
    // applications only publish while it is on.
    let session = connection.clone();
    tokio::spawn(async move {
        match uriel_screen::ensure_enabled(&session).await {
            Ok(true) => tracing::info!("accessibility of the session turned on"),
            Ok(false) => {}
            Err(err) => tracing::warn!("{err}"),
        }
    });
    let (session, desktop) = (connection.clone(), shared.desktop.clone());
    tokio::spawn(async move { reach_kwin(&desktop, &session).await });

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
        loop {
            if sweeper.requests().is_empty() {
                sweeper.sweep_wake.notified().await;
                continue;
            }
            tokio::time::sleep(Duration::from_secs(5)).await;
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
    shared.desktop.detach(&connection).await;
    ExitCode::SUCCESS
}
