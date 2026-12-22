// SPDX-License-Identifier: GPL-3.0-or-later
//! Writes snapshots in the compact format. It reads a JSON array on standard
//! input, with snapshots (as `uriel screen --json` prints them) and pairs of
//! them, and prints a JSON array with the text of each one: the screen, or what
//! changed from the first to the second. The lab uses it to check that its
//! Python copy of the format, ia/scripts/screen.py, writes the same text.

use std::io::Read as _;

use uriel_screen::{Snapshot, changes, compact};

#[derive(serde::Deserialize)]
#[serde(untagged)]
enum Asked {
    Changes(Box<(Snapshot, Snapshot)>),
    Screen(Box<Snapshot>),
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut input = String::new();
    std::io::stdin().read_to_string(&mut input)?;
    let asked: Vec<Asked> = serde_json::from_str(&input)?;
    let texts: Vec<String> = asked
        .iter()
        .map(|asked| match asked {
            Asked::Changes(pair) => changes(&pair.0, &pair.1),
            Asked::Screen(snapshot) => compact(snapshot),
        })
        .collect();
    println!("{}", serde_json::to_string(&texts)?);
    Ok(())
}
