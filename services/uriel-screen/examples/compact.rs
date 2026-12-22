// SPDX-License-Identifier: GPL-3.0-or-later
//! Writes snapshots in the compact format. It reads a JSON array of snapshots
//! (as `uriel screen --json` prints them) on standard input and prints a JSON
//! array with the compact text of each one. The lab uses it to check that its
//! Python copy of the format, ia/scripts/screen.py, writes the same text.

use std::io::Read as _;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut input = String::new();
    std::io::stdin().read_to_string(&mut input)?;
    let snapshots: Vec<uriel_screen::Snapshot> = serde_json::from_str(&input)?;
    let texts: Vec<String> = snapshots.iter().map(uriel_screen::compact).collect();
    println!("{}", serde_json::to_string(&texts)?);
    Ok(())
}
