// SPDX-License-Identifier: GPL-3.0-or-later
//! Uriel's configuration (plan, section 3.10).
//!
//! The defaults ship in `/usr/share/uriel/uriel.toml` (read-only, inside the
//! signed image) and are also built into the binaries, for development builds.
//! The user's file, `~/.config/uriel/uriel.toml`, only holds what the user
//! changes: its tables are merged over the defaults, key by key, and its arrays
//! replace the default ones.

use std::fmt;
use std::path::{Path, PathBuf};

use serde::Deserialize;

use crate::question::Look;

/// The defaults, as installed in [`SYSTEM_PATH`].
pub const DEFAULTS: &str = include_str!("../data/uriel.toml");

/// Where LUCIUS installs the defaults.
pub const SYSTEM_PATH: &str = "/usr/share/uriel/uriel.toml";

/// The providers of the cascade (ADR-004). There is no paid provider, and no
/// way to configure one.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum ProviderKind {
    /// A model server on this PC or on the local network.
    Local,
    /// The scripted provider, for tests without a network.
    Mock,
}

impl ProviderKind {
    pub fn as_str(self) -> &'static str {
        match self {
            ProviderKind::Local => "local",
            ProviderKind::Mock => "mock",
        }
    }
}

impl fmt::Display for ProviderKind {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(self.as_str())
    }
}

#[derive(Debug, Clone, PartialEq, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Config {
    pub cascade: Vec<ProviderKind>,
    pub assistant: AssistantConfig,
    pub local: LocalConfig,
    pub models: ModelsConfig,
    pub mock: MockConfig,
}

#[derive(Debug, Clone, PartialEq, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct AssistantConfig {
    pub system_prompt: String,
    pub screen: Look,
    pub screen_prompt: String,
    pub screen_max_chars: usize,
}

#[derive(Debug, Clone, PartialEq, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct LocalConfig {
    pub base_url: String,
    pub model: String,
    pub fast: bool,
    pub warmup: bool,
    pub max_tokens: u32,
    pub connect_timeout_secs: u64,
    pub idle_timeout_secs: u64,
    pub request_timeout_secs: u64,
    pub extra_body: serde_json::Map<String, serde_json::Value>,
}

#[derive(Debug, Clone, PartialEq, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ModelsConfig {
    pub allow: Vec<String>,
}

#[derive(Debug, Clone, PartialEq, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct MockConfig {
    pub reply: String,
    pub delay_ms: u64,
}

/// A configuration file that cannot be read or is not valid.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ConfigError {
    pub source: String,
    pub message: String,
}

impl fmt::Display for ConfigError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(
            f,
            "error en la configuración ({}): {}",
            self.source, self.message
        )
    }
}

impl std::error::Error for ConfigError {}

/// The user's configuration file: `$XDG_CONFIG_HOME/uriel/uriel.toml`, or
/// `~/.config/uriel/uriel.toml`.
pub fn user_path() -> Option<PathBuf> {
    let base = match std::env::var_os("XDG_CONFIG_HOME") {
        Some(dir) if !dir.is_empty() => PathBuf::from(dir),
        _ => PathBuf::from(std::env::var_os("HOME")?).join(".config"),
    };
    Some(base.join("uriel").join("uriel.toml"))
}

/// Loads the defaults (from [`SYSTEM_PATH`], or the built-in copy) and the
/// user's file, if there is one.
pub fn load() -> Result<Config, ConfigError> {
    let system = read_optional(Path::new(SYSTEM_PATH))?;
    let user = match user_path() {
        Some(path) => read_optional(&path)?.map(|text| (path.display().to_string(), text)),
        None => None,
    };
    let system = system.map(|text| (SYSTEM_PATH.to_string(), text));
    load_from(
        system
            .as_ref()
            .map(|(name, text)| (name.as_str(), text.as_str())),
        user.as_ref()
            .map(|(name, text)| (name.as_str(), text.as_str())),
    )
}

/// Builds the configuration from the text of the defaults (or the built-in
/// ones) and of the user's file. Each comes with the name used in errors.
pub fn load_from(
    system: Option<(&str, &str)>,
    user: Option<(&str, &str)>,
) -> Result<Config, ConfigError> {
    let (system_name, system_text) = system.unwrap_or(("valores por defecto", DEFAULTS));
    let mut table = parse(system_name, system_text)?;
    let mut source = system_name.to_string();
    if let Some((user_name, user_text)) = user {
        merge(&mut table, parse(user_name, user_text)?);
        source = user_name.to_string();
    }
    let config: Config = toml::Value::Table(table)
        .try_into()
        .map_err(|err: toml::de::Error| ConfigError {
            source: source.clone(),
            message: err.message().to_string(),
        })?;
    validate(&config).map_err(|message| ConfigError { source, message })?;
    Ok(config)
}

fn read_optional(path: &Path) -> Result<Option<String>, ConfigError> {
    match std::fs::read_to_string(path) {
        Ok(text) => Ok(Some(text)),
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => Ok(None),
        Err(err) => Err(ConfigError {
            source: path.display().to_string(),
            message: err.to_string(),
        }),
    }
}

fn parse(name: &str, text: &str) -> Result<toml::Table, ConfigError> {
    text.parse::<toml::Table>().map_err(|err| ConfigError {
        source: name.to_string(),
        message: err.message().to_string(),
    })
}

/// Merges `over` into `base`: tables key by key, everything else replaced.
fn merge(base: &mut toml::Table, over: toml::Table) {
    for (key, value) in over {
        match (base.get_mut(&key), value) {
            (Some(toml::Value::Table(base_table)), toml::Value::Table(over_table)) => {
                merge(base_table, over_table);
            }
            (_, value) => {
                base.insert(key, value);
            }
        }
    }
}

fn validate(config: &Config) -> Result<(), String> {
    if config.cascade.is_empty() {
        return Err("«cascade» no puede estar vacía".into());
    }
    if config.models.allow.is_empty() {
        return Err("la lista blanca ([models] allow) no puede estar vacía".into());
    }
    let local = &config.local;
    if !(1..=32_768).contains(&local.max_tokens) {
        return Err("«max_tokens» tiene que estar entre 1 y 32768".into());
    }
    for (name, value) in [
        ("connect_timeout_secs", local.connect_timeout_secs),
        ("idle_timeout_secs", local.idle_timeout_secs),
        ("request_timeout_secs", local.request_timeout_secs),
    ] {
        if !(1..=3600).contains(&value) {
            return Err(format!("«{name}» tiene que estar entre 1 y 3600 segundos"));
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_defaults_are_valid() {
        let config = load_from(None, None).unwrap();
        assert_eq!(config.cascade, vec![ProviderKind::Local]);
        assert_eq!(config.local.base_url, "http://127.0.0.1:11434/v1");
        assert!(config.local.model.is_empty());
        assert!(config.local.fast && config.local.warmup);
        assert_eq!(
            config.models.allow.first().map(String::as_str),
            Some("qwen3.5:4b")
        );
        assert!(config.local.extra_body.is_empty());
    }

    #[test]
    fn the_user_file_overrides_key_by_key() {
        let user = r#"
            cascade = ["mock", "local"]
            [local]
            base_url = "http://10.0.2.2:11434/v1"
            [local.extra_body]
            chat_template_kwargs = { enable_thinking = false }
            [models]
            allow = ["lucius-test:1b"]
        "#;
        let config = load_from(None, Some(("user", user))).unwrap();
        assert_eq!(
            config.cascade,
            vec![ProviderKind::Mock, ProviderKind::Local]
        );
        assert_eq!(config.local.base_url, "http://10.0.2.2:11434/v1");
        // Keys the user did not write keep their defaults.
        assert_eq!(config.local.max_tokens, 1024);
        assert!(config.local.fast);
        // Arrays replace the default ones.
        assert_eq!(config.models.allow, vec!["lucius-test:1b"]);
        assert_eq!(
            config.local.extra_body["chat_template_kwargs"],
            serde_json::json!({ "enable_thinking": false })
        );
    }

    #[test]
    fn unknown_keys_are_errors() {
        let err = load_from(None, Some(("user", "[local]\nbase_ulr = \"x\"\n"))).unwrap_err();
        assert_eq!(err.source, "user");
        assert!(err.message.contains("base_ulr"), "{err}");
    }

    #[test]
    fn there_is_no_paid_provider_to_configure() {
        for name in ["anthropic", "openai", "claude", "cloud"] {
            let user = format!("cascade = [\"{name}\"]\n");
            assert!(
                load_from(None, Some(("user", &user))).is_err(),
                "{name} was accepted"
            );
        }
    }

    #[test]
    fn invalid_values_are_rejected() {
        for user in [
            "cascade = []\n",
            "[models]\nallow = []\n",
            "[local]\nmax_tokens = 0\n",
            "[local]\nidle_timeout_secs = 0\n",
        ] {
            assert!(
                load_from(None, Some(("user", user))).is_err(),
                "{user} was accepted"
            );
        }
    }

    #[test]
    fn syntax_errors_name_the_file() {
        let err = load_from(None, Some(("~/.config/uriel/uriel.toml", "cascade = ["))).unwrap_err();
        assert_eq!(err.source, "~/.config/uriel/uriel.toml");
        assert!(err.to_string().starts_with("error en la configuración"));
    }
}
