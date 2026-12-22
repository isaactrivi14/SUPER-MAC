// SPDX-License-Identifier: GPL-3.0-or-later
//! Local metrics (ADR-004, rule 10): one JSON line per answer, with timings
//! and token counts, never the text of a question or an answer. They stay in
//! `~/.local/state/uriel/metrics.jsonl` and never leave the PC.

use std::fs::{self, OpenOptions};
use std::io::{self, Write};
use std::path::{Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};

use serde::Serialize;

use crate::provider::Stats;

/// When the file grows past this size, it becomes `metrics.jsonl.1`.
pub const MAX_BYTES: u64 = 1024 * 1024;

/// `$XDG_STATE_HOME/uriel/metrics.jsonl`, or `~/.local/state/uriel/metrics.jsonl`.
pub fn default_path() -> Option<PathBuf> {
    let base = match std::env::var_os("XDG_STATE_HOME") {
        Some(dir) if !dir.is_empty() => PathBuf::from(dir),
        _ => PathBuf::from(std::env::var_os("HOME")?)
            .join(".local")
            .join("state"),
    };
    Some(base.join("uriel").join("metrics.jsonl"))
}

#[derive(Debug, Serialize)]
pub struct Record<'a> {
    /// Seconds since 1970.
    pub ts: u64,
    /// `ok`, `error` or `cancelled`.
    pub outcome: &'a str,
    #[serde(flatten)]
    pub stats: Option<&'a Stats>,
    /// For errors: which providers were tried.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub providers: Option<Vec<&'a str>>,
}

impl<'a> Record<'a> {
    pub fn new(outcome: &'a str, stats: Option<&'a Stats>) -> Self {
        let ts = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map_or(0, |elapsed| elapsed.as_secs());
        Record {
            ts,
            outcome,
            stats,
            providers: None,
        }
    }
}

/// Appends a record, rotating the file when it is too big.
pub fn append(path: &Path, record: &Record<'_>) -> io::Result<()> {
    if let Some(dir) = path.parent() {
        fs::create_dir_all(dir)?;
    }
    if fs::metadata(path).is_ok_and(|meta| meta.len() >= MAX_BYTES) {
        let mut rotated = path.as_os_str().to_owned();
        rotated.push(".1");
        fs::rename(path, rotated)?;
    }
    let mut line = serde_json::to_vec(record).map_err(io::Error::other)?;
    line.push(b'\n');
    let mut file = OpenOptions::new().create(true).append(true).open(path)?;
    file.write_all(&line)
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
            tokens_per_sec: Some(41.5),
            finish_reason: Some("stop".into()),
            fast: true,
            screen_ms: None,
        }
    }

    fn temp_dir(name: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!("uriel-metrics-{name}-{}", std::process::id()));
        let _ = fs::remove_dir_all(&dir);
        dir
    }

    #[test]
    fn records_are_json_lines_without_text() {
        let dir = temp_dir("lines");
        let path = dir.join("uriel").join("metrics.jsonl");
        let stats = stats();
        append(&path, &Record::new("ok", Some(&stats))).unwrap();
        let mut failed = Record::new("error", None);
        failed.providers = Some(vec!["local"]);
        append(&path, &failed).unwrap();

        let text = fs::read_to_string(&path).unwrap();
        let lines: Vec<serde_json::Value> = text
            .lines()
            .map(|line| serde_json::from_str(line).unwrap())
            .collect();
        assert_eq!(lines.len(), 2);
        assert_eq!(lines[0]["outcome"], "ok");
        assert_eq!(lines[0]["model"], "qwen3.5:4b");
        assert_eq!(lines[0]["ttft_ms"], 180);
        assert!(lines[0]["ts"].as_u64().unwrap() > 1_700_000_000);
        assert_eq!(
            lines[1],
            serde_json::json!({ "ts": lines[1]["ts"], "outcome": "error", "providers": ["local"] })
        );
        fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn big_files_are_rotated() {
        let dir = temp_dir("rotate");
        fs::create_dir_all(&dir).unwrap();
        let path = dir.join("metrics.jsonl");
        fs::write(&path, vec![b'x'; MAX_BYTES as usize]).unwrap();
        append(&path, &Record::new("cancelled", None)).unwrap();
        assert_eq!(
            fs::metadata(dir.join("metrics.jsonl.1")).unwrap().len(),
            MAX_BYTES
        );
        assert!(fs::read_to_string(&path).unwrap().contains("\"cancelled\""));
        fs::remove_dir_all(dir).unwrap();
    }
}
