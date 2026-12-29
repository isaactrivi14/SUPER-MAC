// SPDX-License-Identifier: GPL-3.0-or-later
//! uriel: talk to Uriel from a terminal (docs/asistente/PLAN.md, phase A1).
//!
//! `ask` and `status` go through the urield service on the session bus.
//! `bench` talks to the model server directly, to compare the installed models.

use std::io::Write;
use std::process::ExitCode;
use std::time::{Duration, Instant};

use clap::error::ErrorKind;
use clap::{ArgAction, Parser, Subcommand};
use serde_json::{Value, json};
use uriel_core::config::{self, Config};
use uriel_core::openai::OpenAiCompatible;
use uriel_core::{ChatRequest, Event, Message, Stats, guard};

const MAIN_TEMPLATE: &str = "\
{about-with-newline}
Uso: {usage}

Órdenes:
{subcommands}

Opciones:
{options}
";

const SUB_TEMPLATE: &str = "\
{about-with-newline}
Uso: {usage}

Opciones:
{options}{after-help}
";

const ASK_TEMPLATE: &str = "\
{about-with-newline}
Uso: {usage}

Argumentos:
{positionals}

Opciones:
{options}{after-help}
";

#[derive(Parser)]
#[command(
    name = "uriel",
    version,
    about = "Habla con Uriel, el asistente de LUCIUS. Coste cero: solo modelos locales y gratuitos.",
    help_template = MAIN_TEMPLATE,
    override_usage = "uriel <ORDEN> [OPCIONES]",
    disable_help_flag = true,
    disable_version_flag = true,
    disable_help_subcommand = true,
    subcommand_required = true,
    arg_required_else_help = true
)]
struct Cli {
    #[command(subcommand)]
    command: Command,

    /// Muestra esta ayuda
    #[arg(short = 'h', long = "help", action = ArgAction::Help, global = true)]
    help: Option<bool>,

    /// Muestra la versión
    #[arg(short = 'V', long = "version", action = ArgAction::Version)]
    version: Option<bool>,
}

#[derive(Subcommand)]
enum Command {
    /// Hace una pregunta y muestra la respuesta según llega
    #[command(
        help_template = ASK_TEMPLATE,
        override_usage = "uriel ask [OPCIONES] <TEXTO>...",
        after_help = "\nEjemplos: uriel ask \"¿qué hay en mi pantalla?\"\n          uriel ask \"¿cuánto es la raíz de dos?\"\nCtrl+C detiene la respuesta. Uriel mira la pantalla si la pregunta habla de ella."
    )]
    Ask {
        /// No muestra la línea de medidas al terminar
        #[arg(short, long)]
        quiet: bool,

        /// Escribe la respuesta y sus medidas como JSON, al terminar
        #[arg(long)]
        json: bool,

        /// Mira la pantalla antes de contestar, hable de ella la pregunta o no
        #[arg(long)]
        screen: bool,

        /// Contesta sin mirar la pantalla
        #[arg(long, conflicts_with = "screen")]
        no_screen: bool,

        /// La pregunta
        #[arg(required = true, num_args = 1.., trailing_var_arg = true, value_name = "TEXTO")]
        text: Vec<String>,
    },

    /// Muestra el estado de Uriel: proveedores, modelo y coste
    #[command(help_template = SUB_TEMPLATE, override_usage = "uriel status [OPCIONES]")]
    Status {
        /// Escribe el estado como JSON
        #[arg(long)]
        json: bool,
    },

    /// Lee la pantalla: las ventanas abiertas y lo que hay en la activa
    #[command(
        help_template = SUB_TEMPLATE,
        override_usage = "uriel screen [OPCIONES]",
        after_help = "\nLee el árbol de accesibilidad del escritorio, no los píxeles. Los campos de contraseña nunca se leen, y lo oculto no se muestra."
    )]
    Screen {
        /// Escribe la lectura como JSON
        #[arg(long)]
        json: bool,
        /// Escribe la lectura en el formato compacto, el que lee el modelo
        #[arg(long, conflicts_with = "json")]
        compact: bool,
        /// Elementos de la ventana activa que se leen, como mucho
        #[arg(long, default_value_t = 400, value_name = "N", value_parser = clap::value_parser!(u32).range(1..=5000))]
        max: u32,
    },

    /// Mide qué modelo instalado responde más rápido en este PC
    #[command(
        help_template = SUB_TEMPLATE,
        override_usage = "uriel bench [OPCIONES]",
        after_help = "\nPrueba los modelos de la lista blanca que estén instalados y recomienda uno. No cambia nada: dice qué poner en ~/.config/uriel/uriel.toml."
    )]
    Bench {
        /// Preguntas por modelo, después de cargarlo
        #[arg(long, default_value_t = 3, value_name = "N", value_parser = clap::value_parser!(u32).range(1..=20))]
        rounds: u32,

        /// Mide solo este modelo (se puede repetir)
        #[arg(long, value_name = "MODELO")]
        model: Vec<String>,

        /// Escribe los resultados como JSON
        #[arg(long)]
        json: bool,
    },
}

#[zbus::proxy(
    interface = "io.github.isaactrivi14.Uriel1",
    default_service = "io.github.isaactrivi14.Uriel1",
    default_path = "/io/github/isaactrivi14/Uriel1"
)]
trait Uriel {
    fn ask(&self, prompt: &str) -> zbus::Result<u64>;
    fn ask_looking(&self, prompt: &str, look: bool) -> zbus::Result<u64>;
    fn next(&self, id: u64) -> zbus::Result<(String, bool, String)>;
    fn cancel(&self, id: u64) -> zbus::Result<()>;
    fn status(&self) -> zbus::Result<String>;
    fn screen(&self, max_nodes: u32) -> zbus::Result<String>;
}

/// Exit codes: 1 when Uriel cannot answer, 2 for usage or bus problems.
const FAILED: u8 = 1;
const USAGE: u8 = 2;
const INTERRUPTED: u8 = 130;

#[tokio::main(flavor = "current_thread")]
async fn main() -> ExitCode {
    let cli = match Cli::try_parse() {
        Ok(cli) => cli,
        Err(err) => return usage_error(err),
    };
    match cli.command {
        Command::Ask {
            quiet,
            json,
            screen,
            no_screen,
            text,
        } => {
            let look = (screen || no_screen).then_some(screen);
            ask(&text.join(" "), look, quiet, json).await
        }
        Command::Status { json } => status(json).await,
        Command::Screen { json, compact, max } => screen(json, compact, max).await,
        Command::Bench {
            rounds,
            model,
            json,
        } => bench(rounds, &model, json).await,
    }
}

/// clap writes its errors in English; these are the ones a person meets.
fn usage_error(err: clap::Error) -> ExitCode {
    let message = match err.kind() {
        ErrorKind::DisplayHelp | ErrorKind::DisplayVersion => {
            let _ = err.print();
            return ExitCode::SUCCESS;
        }
        ErrorKind::DisplayHelpOnMissingArgumentOrSubcommand | ErrorKind::MissingSubcommand => {
            let _ = err.print();
            return ExitCode::from(USAGE);
        }
        ErrorKind::MissingRequiredArgument => "falta la pregunta".to_string(),
        ErrorKind::InvalidSubcommand => {
            match err.get(clap::error::ContextKind::InvalidSubcommand) {
                Some(name) => format!("no conozco la orden «{name}»"),
                None => "no conozco esa orden".to_string(),
            }
        }
        ErrorKind::UnknownArgument => match err.get(clap::error::ContextKind::InvalidArg) {
            Some(arg) => format!("no conozco la opción «{arg}»"),
            None => "no conozco esa opción".to_string(),
        },
        ErrorKind::InvalidValue | ErrorKind::ValueValidation => {
            match err.get(clap::error::ContextKind::InvalidValue) {
                Some(value) => format!("el valor «{value}» no vale"),
                None => "un valor no vale".to_string(),
            }
        }
        _ => err
            .to_string()
            .trim()
            .trim_start_matches("error: ")
            .to_string(),
    };
    eprintln!("uriel: {message}. Prueba «uriel --help».");
    ExitCode::from(USAGE)
}

async fn connect() -> Result<UrielProxy<'static>, ExitCode> {
    let connection = zbus::Connection::session().await.map_err(|err| {
        eprintln!("uriel: no puedo conectar con el bus de sesión de D-Bus: {err}");
        ExitCode::from(USAGE)
    })?;
    UrielProxy::new(&connection).await.map_err(|err| {
        eprintln!("uriel: no puedo hablar con urield: {}", bus_message(&err));
        ExitCode::from(USAGE)
    })
}

/// The message of a D-Bus error, without its name when urield sent one.
fn bus_message(err: &zbus::Error) -> String {
    match err {
        zbus::Error::MethodError(_, Some(message), _) => message.clone(),
        zbus::Error::MethodError(name, None, _) => name.to_string(),
        zbus::Error::FDO(fdo) => fdo_message(fdo),
        other => other.to_string(),
    }
}

fn fdo_message(err: &zbus::fdo::Error) -> String {
    let text = err.to_string();
    match text.split_once(": ") {
        Some((name, message)) if name.starts_with("org.freedesktop.DBus.Error.") => {
            message.to_string()
        }
        _ => text,
    }
}

async fn ask(prompt: &str, look: Option<bool>, quiet: bool, json: bool) -> ExitCode {
    let proxy = match connect().await {
        Ok(proxy) => proxy,
        Err(code) => return code,
    };
    let started = match look {
        None => proxy.ask(prompt).await,
        Some(look) => proxy.ask_looking(prompt, look).await,
    };
    let id = match started {
        Ok(id) => id,
        Err(err) => {
            eprintln!("uriel: {}", bus_message(&err));
            return ExitCode::from(FAILED);
        }
    };

    let mut interrupted = std::pin::pin!(tokio::signal::ctrl_c());
    let mut answer = String::new();
    let mut stdout = std::io::stdout();
    let stats = loop {
        let step = tokio::select! {
            step = proxy.next(id) => step,
            _ = &mut interrupted => {
                let _ = tokio::time::timeout(Duration::from_secs(2), proxy.cancel(id)).await;
                if !json {
                    let _ = writeln!(stdout);
                }
                eprintln!("uriel: respuesta interrumpida");
                return ExitCode::from(INTERRUPTED);
            }
        };
        match step {
            Ok((piece, done, stats)) => {
                if !piece.is_empty() {
                    if !json {
                        let _ = write!(stdout, "{piece}");
                        let _ = stdout.flush();
                    }
                    answer.push_str(&piece);
                }
                if done {
                    break serde_json::from_str::<Stats>(&stats).ok();
                }
            }
            Err(err) => {
                if !json && !answer.is_empty() {
                    let _ = writeln!(stdout);
                }
                eprintln!("uriel: {}", bus_message(&err));
                return ExitCode::from(FAILED);
            }
        }
    };

    if json {
        let output = json!({ "text": answer, "stats": stats, "cost": 0 });
        println!("{output}");
    } else {
        if !answer.ends_with('\n') {
            let _ = writeln!(stdout);
        }
        if let (false, Some(stats)) = (quiet, &stats) {
            eprintln!("{}", stats_line(stats));
        }
    }
    ExitCode::SUCCESS
}

/// «— local · qwen3.5:4b · primer token 180 ms · 41,5 tokens/s · coste 0»
fn stats_line(stats: &Stats) -> String {
    let mut parts = vec![format!("— {}", stats.provider), stats.model.clone()];
    if let Some(ms) = stats.screen_ms {
        parts.push(format!("pantalla leída en {ms} ms"));
    }
    if let Some(ttft) = stats.ttft_ms {
        parts.push(format!("primer token {ttft} ms"));
        if let Some(content) = stats.first_content_ms.filter(|&c| c > ttft + 50) {
            parts.push(format!("respuesta a los {content} ms"));
        }
    }
    if let Some(rate) = stats.tokens_per_sec {
        let approx = if stats.tokens_estimated { "≈" } else { "" };
        parts.push(format!("{approx}{} tokens/s", decimal(rate)));
    }
    if stats.finish_reason.as_deref() == Some("length") {
        parts.push("cortada por max_tokens".into());
    }
    parts.push("coste 0".into());
    parts.join(" · ")
}

/// A number with one decimal and a decimal comma.
fn decimal(value: f64) -> String {
    format!("{value:.1}").replace('.', ",")
}

async fn screen(json: bool, compact: bool, max: u32) -> ExitCode {
    let proxy = match connect().await {
        Ok(proxy) => proxy,
        Err(code) => return code,
    };
    let text = match proxy.screen(max).await {
        Ok(text) => text,
        Err(err) => {
            eprintln!("uriel: {}", bus_message(&err));
            return ExitCode::from(FAILED);
        }
    };
    let snapshot: uriel_screen::Snapshot = match serde_json::from_str(&text) {
        Ok(snapshot) => snapshot,
        Err(err) => {
            eprintln!("uriel: urield devolvió una lectura que no entiendo: {err}");
            return ExitCode::from(FAILED);
        }
    };
    if json {
        println!("{text}");
    } else if compact {
        print!("{}", uriel_screen::compact(&snapshot));
    } else {
        print!("{}", uriel_screen::render(&snapshot));
    }
    if snapshot.enabled_now {
        eprintln!(
            "uriel: he activado la accesibilidad del escritorio. Las apps que ya estaban abiertas pueden tardar unos segundos en aparecer."
        );
    }
    ExitCode::SUCCESS
}

async fn status(json: bool) -> ExitCode {
    let proxy = match connect().await {
        Ok(proxy) => proxy,
        Err(code) => return code,
    };
    let text = match proxy.status().await {
        Ok(text) => text,
        Err(err) => {
            eprintln!("uriel: {}", bus_message(&err));
            return ExitCode::from(FAILED);
        }
    };
    if json {
        println!("{text}");
        return ExitCode::SUCCESS;
    }
    let status: Value = serde_json::from_str(&text).unwrap_or(Value::Null);
    println!(
        "Uriel {} · coste 0",
        status["version"].as_str().unwrap_or("?")
    );
    let cascade: Vec<&str> = status["cascade"]
        .as_array()
        .map(|kinds| kinds.iter().filter_map(Value::as_str).collect())
        .unwrap_or_default();
    println!("Proveedores, en orden: {}", cascade.join(", "));
    for provider in status["providers"].as_array().into_iter().flatten() {
        let kind = provider["kind"].as_str().unwrap_or("?");
        if provider["ready"] != json!(true) {
            println!(
                "  {kind}: no disponible: {}",
                provider["error"].as_str().unwrap_or("?")
            );
            continue;
        }
        match kind {
            "local" => println!(
                "  local: {} · modelo {} · respuestas rápidas: {}",
                provider["base_url"].as_str().unwrap_or("?"),
                provider["model"]
                    .as_str()
                    .map_or("«se elige al preguntar»".to_string(), |m| format!(
                        "«{m}»"
                    )),
                if provider["fast"] == json!(true) {
                    "sí"
                } else {
                    "no"
                }
            ),
            "mock" => println!("  mock: proveedor simulado, para pruebas"),
            other => println!("  {other}: listo"),
        }
    }
    println!(
        "Preguntas en curso: {}",
        status["running"].as_u64().unwrap_or(0)
    );
    ExitCode::SUCCESS
}

/// The question every model gets in the benchmark, and the most tokens of
/// its answer.
const BENCH_PROMPT: &str = "Escribe dos frases sobre el mar.";
const BENCH_TOKENS: u32 = 48;
/// The targets of plan section 7.5 that a recommended model meets.
const TARGET_TTFT_MS: u64 = 300;
const TARGET_TOKENS_PER_SEC: f64 = 20.0;

struct BenchResult {
    model: String,
    load_ms: Option<u64>,
    ttft_ms: Option<u64>,
    tokens_per_sec: Option<f64>,
    error: Option<String>,
}

impl BenchResult {
    fn meets_targets(&self) -> bool {
        self.ttft_ms.is_some_and(|t| t <= TARGET_TTFT_MS)
            && self
                .tokens_per_sec
                .is_some_and(|r| r >= TARGET_TOKENS_PER_SEC)
    }
}

async fn bench(rounds: u32, only: &[String], json: bool) -> ExitCode {
    let config = match config::load() {
        Ok(config) => config,
        Err(err) => {
            eprintln!("uriel: {err}");
            return ExitCode::from(FAILED);
        }
    };
    let base = match OpenAiCompatible::new(&config.local, &config.models.allow).await {
        Ok(provider) => provider,
        Err(err) => {
            eprintln!("uriel: {err}");
            return ExitCode::from(FAILED);
        }
    };
    let models = match bench_models(&base, &config, only).await {
        Ok(models) => models,
        Err(message) => {
            eprintln!("uriel: {message}");
            return ExitCode::from(FAILED);
        }
    };
    if !json {
        println!(
            "Midiendo {} modelo(s) en {} · coste 0",
            models.len(),
            base.base_url()
        );
    }

    let mut results = Vec::new();
    for model in models {
        if !json {
            eprint!("  {model}… ");
        }
        let result = bench_model(&config, &model, rounds).await;
        if !json {
            match &result.error {
                Some(err) => eprintln!("error: {err}"),
                None => eprintln!("hecho"),
            }
        }
        results.push(result);
    }

    let recommended = results
        .iter()
        .find(|r| r.error.is_none() && r.meets_targets())
        .or_else(|| {
            results
                .iter()
                .filter(|r| r.error.is_none() && r.ttft_ms.is_some())
                .min_by_key(|r| r.ttft_ms)
        });

    if json {
        let list: Vec<Value> = results
            .iter()
            .map(|r| {
                json!({
                    "model": r.model,
                    "load_ms": r.load_ms,
                    "ttft_ms": r.ttft_ms,
                    "tokens_per_sec": r.tokens_per_sec,
                    "meets_targets": r.meets_targets(),
                    "error": r.error,
                })
            })
            .collect();
        let output = json!({
            "server": base.base_url(),
            "rounds": rounds,
            "results": list,
            "recommended": recommended.map(|r| r.model.clone()),
            "cost": 0,
        });
        println!("{output}");
    } else {
        print_bench(&results, recommended);
    }
    if results.iter().all(|r| r.error.is_some()) {
        ExitCode::from(FAILED)
    } else {
        ExitCode::SUCCESS
    }
}

async fn bench_models(
    base: &OpenAiCompatible,
    config: &Config,
    only: &[String],
) -> Result<Vec<String>, String> {
    if !only.is_empty() {
        for model in only {
            guard::check_model(model, &config.models.allow).map_err(|err| err.to_string())?;
        }
        return Ok(only.to_vec());
    }
    let installed = base.models().await.map_err(|err| err.to_string())?;
    let models: Vec<String> = config
        .models
        .allow
        .iter()
        .filter_map(|entry| {
            installed
                .iter()
                .find(|name| guard::check_model(name, std::slice::from_ref(entry)).is_ok())
                .cloned()
        })
        .collect();
    if models.is_empty() {
        let suggestion = config.models.allow.first().cloned().unwrap_or_default();
        return Err(format!(
            "no hay instalado ningún modelo de la lista blanca. Con Ollama: «ollama pull {suggestion}»"
        ));
    }
    Ok(models)
}

async fn bench_model(config: &Config, model: &str, rounds: u32) -> BenchResult {
    let mut result = BenchResult {
        model: model.to_string(),
        load_ms: None,
        ttft_ms: None,
        tokens_per_sec: None,
        error: None,
    };
    let mut local = config.local.clone();
    local.model = model.to_string();
    let provider = match OpenAiCompatible::new(&local, &config.models.allow).await {
        Ok(provider) => provider,
        Err(err) => {
            result.error = Some(err.to_string());
            return result;
        }
    };
    let system = Message::system(config.assistant.system_prompt.trim());
    // The first question loads the model; its time is the load time.
    let warm = ChatRequest {
        messages: vec![system.clone(), Message::user("hola")],
        max_tokens: Some(1),
    };
    let started = Instant::now();
    if let Err(err) = provider.chat(&warm, &mut |_| {}).await {
        result.error = Some(err.to_string());
        return result;
    }
    result.load_ms = Some(u64::try_from(started.elapsed().as_millis()).unwrap_or(u64::MAX));

    let request = ChatRequest {
        messages: vec![system, Message::user(BENCH_PROMPT)],
        max_tokens: Some(BENCH_TOKENS),
    };
    let mut ttfts = Vec::new();
    let mut rates = Vec::new();
    for _ in 0..rounds {
        match provider.chat(&request, &mut |_: Event<'_>| {}).await {
            Ok(stats) => {
                ttfts.extend(stats.ttft_ms);
                rates.extend(stats.tokens_per_sec);
            }
            Err(err) => {
                result.error = Some(err.to_string());
                return result;
            }
        }
    }
    result.ttft_ms = median_u64(&mut ttfts);
    result.tokens_per_sec = median_f64(&mut rates);
    result
}

fn median_u64(values: &mut [u64]) -> Option<u64> {
    values.sort_unstable();
    values.get(values.len() / 2).copied()
}

fn median_f64(values: &mut [f64]) -> Option<f64> {
    values.sort_by(f64::total_cmp);
    values.get(values.len() / 2).copied()
}

fn print_bench(results: &[BenchResult], recommended: Option<&BenchResult>) {
    println!();
    println!(
        "{:<24} {:>10} {:>14} {:>10}",
        "Modelo", "Carga", "Primer token", "Tokens/s"
    );
    for r in results {
        if let Some(err) = &r.error {
            println!("{:<24} {err}", r.model);
            continue;
        }
        let load = r.load_ms.map_or("—".into(), |ms| {
            format!("{} s", decimal(ms as f64 / 1000.0))
        });
        let ttft = r.ttft_ms.map_or("—".into(), |ms| format!("{ms} ms"));
        let rate = r.tokens_per_sec.map_or("—".into(), decimal);
        let mark = if r.meets_targets() { "  ✓" } else { "" };
        println!("{:<24} {load:>10} {ttft:>14} {rate:>10}{mark}", r.model);
    }
    println!();
    println!(
        "✓ = cumple el objetivo de tiempo real: primer token en {TARGET_TTFT_MS} ms o menos y {} tokens/s o más.",
        decimal(TARGET_TOKENS_PER_SEC)
    );
    match recommended {
        Some(r) => {
            let why = if r.meets_targets() {
                "el primero de tu lista blanca que cumple el objetivo"
            } else {
                "ninguno cumple el objetivo; este es el que antes responde"
            };
            println!("Recomendado: {} ({why}).", r.model);
            println!("Para usarlo siempre, pon en ~/.config/uriel/uriel.toml:");
            println!("  [local]");
            println!("  model = \"{}\"", r.model);
        }
        None => println!("Ningún modelo respondió."),
    }
    println!("Coste: 0.");
}

#[cfg(test)]
mod tests {
    use super::*;

    fn stats() -> Stats {
        Stats {
            provider: "local".into(),
            model: "qwen3.5:4b".into(),
            ttft_ms: Some(180),
            first_content_ms: Some(180),
            total_ms: 900,
            prompt_tokens: Some(40),
            completion_tokens: Some(30),
            tokens_estimated: false,
            tokens_per_sec: Some(41.53),
            finish_reason: Some("stop".into()),
            fast: true,
            screen_ms: None,
        }
    }

    #[test]
    fn the_stats_line() {
        assert_eq!(
            stats_line(&stats()),
            "— local · qwen3.5:4b · primer token 180 ms · 41,5 tokens/s · coste 0"
        );
        let mut stats = stats();
        stats.first_content_ms = Some(2400);
        stats.tokens_estimated = true;
        stats.finish_reason = Some("length".into());
        assert_eq!(
            stats_line(&stats),
            "— local · qwen3.5:4b · primer token 180 ms · respuesta a los 2400 ms · ≈41,5 tokens/s · cortada por max_tokens · coste 0"
        );
    }

    #[test]
    fn medians() {
        assert_eq!(median_u64(&mut [300, 100, 200]), Some(200));
        assert_eq!(median_u64(&mut []), None);
        assert_eq!(median_f64(&mut [3.0, 1.0, 2.0, 4.0]), Some(3.0));
    }

    #[test]
    fn the_command_line() {
        Cli::command_for_tests().debug_assert();
        let cli = Cli::try_parse_from(["uriel", "ask", "hola", "Uriel"]).unwrap();
        assert!(matches!(cli.command, Command::Ask { ref text, .. } if text == &["hola", "Uriel"]));
        let cli = Cli::try_parse_from(["uriel", "ask", "-q", "--", "-x"]).unwrap();
        assert!(
            matches!(cli.command, Command::Ask { quiet: true, ref text, .. } if text == &["-x"])
        );
        assert!(Cli::try_parse_from(["uriel", "ask"]).is_err());
        assert!(Cli::try_parse_from(["uriel", "bench", "--rounds", "0"]).is_err());
        let cli = Cli::try_parse_from(["uriel", "bench", "--model", "a", "--model", "b"]).unwrap();
        assert!(
            matches!(cli.command, Command::Bench { rounds: 3, ref model, .. } if model == &["a", "b"])
        );
    }

    #[test]
    fn the_help_is_in_spanish() {
        let help = Cli::command_for_tests().render_help().to_string();
        assert!(help.contains("Uso: uriel <ORDEN> [OPCIONES]"), "{help}");
        assert!(help.contains("Órdenes:") && help.contains("Muestra esta ayuda"));
        assert!(!help.contains("Usage") && !help.contains("Print help"));
    }

    impl Cli {
        fn command_for_tests() -> clap::Command {
            <Cli as clap::CommandFactory>::command()
        }
    }
}
