// SPDX-License-Identifier: GPL-3.0-or-later
//! Uriel's eyes (docs/asistente/PLAN.md, phase A2): what is on the screen, read
//! through the accessibility tree of the desktop (AT-SPI) instead of pixels.
//!
//! [`Reader`] lists the open windows and reads the tree of the active one into
//! a [`Snapshot`], within the [`Limits`] given. Password fields are never read,
//! and nothing that is hidden is kept. [`Desktop`] knows from KWin where the
//! windows are, and with it a snapshot says where each element is on the
//! screen. [`render`] writes a snapshot as text for a person, and [`compact`]
//! in the format the model reads.

mod atspi;
mod compact;
mod kwin;
mod tables;

use std::fmt::Write as _;

use serde::{Deserialize, Serialize};

pub use atspi::{Error, Reader, ensure_enabled};
pub use compact::{COMPACT_VERSION, changes, compact, compact_within};
pub use kwin::{AttachError, Desktop, Inbox, WINDOWS_PATH};

/// How much of the screen one reading may cover.
#[derive(Clone, Debug)]
pub struct Limits {
    /// Elements read from the active window, at most.
    pub max_nodes: u32,
    /// Levels below the window, at most.
    pub max_depth: u32,
    /// Characters of text kept from one element.
    pub max_text: u32,
    /// Children read from one element; the rest are only counted.
    pub max_children: u32,
    /// Time for the whole reading; what is left is only counted.
    pub budget: std::time::Duration,
    /// Time for one call to an application, so a frozen one cannot stall Uriel.
    pub call_timeout: std::time::Duration,
}

impl Default for Limits {
    fn default() -> Self {
        Self {
            max_nodes: 400,
            max_depth: 40,
            max_text: 400,
            max_children: 200,
            budget: std::time::Duration::from_millis(1500),
            call_timeout: std::time::Duration::from_millis(400),
        }
    }
}

/// A rectangle on the screen, in the logical pixels of the desktop: on a screen
/// scaled to 150 %, each of them is one and a half real pixels. All the screens
/// share the same coordinates. In JSON it is `[x, y, width, height]`.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(from = "[i32; 4]", into = "[i32; 4]")]
pub struct Rect {
    pub x: i32,
    pub y: i32,
    pub width: i32,
    pub height: i32,
}

impl Rect {
    /// The nearest rectangle of whole pixels, or nothing if none is left.
    pub(crate) fn from_edges(left: f64, top: f64, right: f64, bottom: f64) -> Option<Self> {
        let (x, y) = (left.round() as i32, top.round() as i32);
        let width = (right.round() as i32).saturating_sub(x);
        let height = (bottom.round() as i32).saturating_sub(y);
        (width > 0 && height > 0).then_some(Self {
            x,
            y,
            width,
            height,
        })
    }
}

impl From<[i32; 4]> for Rect {
    fn from([x, y, width, height]: [i32; 4]) -> Self {
        Self {
            x,
            y,
            width,
            height,
        }
    }
}

impl From<Rect> for [i32; 4] {
    fn from(rect: Rect) -> Self {
        [rect.x, rect.y, rect.width, rect.height]
    }
}

/// A top-level window of an application.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Window {
    /// The number of its element, the same as the root of its tree.
    #[serde(default, skip_serializing_if = "is_zero")]
    pub id: u32,
    /// The application, as it names itself on the accessibility bus.
    pub app: String,
    pub title: String,
    pub role: String,
    /// Whether somebody is working in it. Only one window is, at most.
    pub active: bool,
    /// Where it is, with its title bar. Nothing when it cannot be seen, or when
    /// there is no KWin to say it.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub rect: Option<Rect>,
}

/// Programs whose windows belong to the desktop's machinery, by the name they give themselves:
/// the on-screen keyboard, which always says that it is the active window; the invisible window
/// that shares the screen with X11 programs; and Uriel's own bar, with its name for KWin too.
const MACHINERY: [&str; 4] = [
    "plasma-keyboard",
    "xwaylandvideobridge",
    "uriel-bar",
    "io.github.isaactrivi14.UrielBar1",
];

impl Window {
    /// Whether somebody can be working in this window. Some programs also keep empty windows
    /// around, which say nothing and would only take room in the prompt.
    pub(crate) fn is_for_people(&self) -> bool {
        let empty = !self.active
            && self.title.trim().is_empty()
            && matches!(self.role.as_str(), "frame" | "window" | "filler");
        !empty && !MACHINERY.contains(&self.app.as_str())
    }
}

/// One element of a window: a button, a text field, a list…
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Node {
    /// A number that names this element while urield runs, the same from one
    /// reading to the next.
    #[serde(default, skip_serializing_if = "is_zero")]
    pub id: u32,
    /// The AT-SPI role, such as `push_button` or `text`.
    pub role: String,
    #[serde(default, skip_serializing_if = "String::is_empty")]
    pub name: String,
    /// The text it shows, when it differs from its name. Never set for a
    /// password field.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub text: Option<String>,
    /// The current value of a slider, a spin button or a progress bar.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub value: Option<f64>,
    /// The states that matter to act on it: `focused`, `checked`, `disabled`…
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub states: Vec<String>,
    /// What can be done with it, as the application names it: `click`…
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub actions: Vec<String>,
    /// Where it is on the screen: the part of it that is inside its window.
    /// Nothing when it is not known.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub rect: Option<Rect>,
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub children: Vec<Node>,
    /// Children left unread because of the limits.
    #[serde(default, skip_serializing_if = "is_zero")]
    pub unread: u32,
}

/// What was on the screen at one moment.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Snapshot {
    pub windows: Vec<Window>,
    /// The tree of the active window, if there is one.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub active: Option<Node>,
    /// Elements read from the active window.
    pub nodes: u32,
    /// Whether a limit left part of the active window unread.
    pub truncated: bool,
    /// Applications that did not answer in time.
    #[serde(default, skip_serializing_if = "is_zero")]
    pub unresponsive: u32,
    /// Whether this reading had to turn the accessibility of the session on.
    /// Applications that were already open can take a few seconds to appear.
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub enabled_now: bool,
    pub elapsed_ms: u64,
}

fn is_zero(value: &u32) -> bool {
    *value == 0
}

/// The name of an AT-SPI role, from its value on the bus.
pub fn role_name(role: u32) -> String {
    tables::ROLES
        .get(role as usize)
        .map_or_else(|| format!("role_{role}"), |name| (*name).to_string())
}

/// Bit numbers of the AT-SPI states that Uriel looks at (AtspiStateType).
pub(crate) mod state {
    pub const ACTIVE: u32 = 1;
    pub const BUSY: u32 = 3;
    pub const CHECKED: u32 = 4;
    pub const COLLAPSED: u32 = 5;
    pub const EDITABLE: u32 = 7;
    pub const ENABLED: u32 = 8;
    pub const EXPANDABLE: u32 = 9;
    pub const EXPANDED: u32 = 10;
    pub const FOCUSED: u32 = 12;
    pub const MODAL: u32 = 16;
    pub const PRESSED: u32 = 20;
    pub const SELECTED: u32 = 23;
    pub const SENSITIVE: u32 = 24;
    pub const SHOWING: u32 = 25;
    pub const INDETERMINATE: u32 = 32;
    pub const REQUIRED: u32 = 33;
    pub const INVALID_ENTRY: u32 = 36;
    pub const READ_ONLY: u32 = 43;
}

/// The state set of `GetState`: bit `n` is bit `n % 32` of word `n / 32`.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub(crate) struct States(u64);

impl States {
    pub(crate) fn from_words(words: &[u32]) -> Self {
        let low = u64::from(words.first().copied().unwrap_or(0));
        let high = u64::from(words.get(1).copied().unwrap_or(0));
        Self(low | high << 32)
    }

    pub(crate) fn has(self, bit: u32) -> bool {
        bit < 64 && self.0 >> bit & 1 == 1
    }

    /// The states worth telling, in a fixed order. `editable` is the exception
    /// for text that cannot be changed: it says `read_only` instead.
    pub(crate) fn notable(self, interactive: bool) -> Vec<String> {
        use state::*;
        let mut out = Vec::new();
        let mut push = |cond: bool, name: &str| {
            if cond {
                out.push(name.to_string());
            }
        };
        push(self.has(ACTIVE), "active");
        push(self.has(FOCUSED), "focused");
        push(self.has(SELECTED), "selected");
        push(self.has(CHECKED), "checked");
        push(self.has(INDETERMINATE), "indeterminate");
        push(self.has(PRESSED), "pressed");
        push(self.has(EXPANDED), "expanded");
        push(
            self.has(EXPANDABLE) && !self.has(EXPANDED) || self.has(COLLAPSED),
            "collapsed",
        );
        push(self.has(EDITABLE), "editable");
        push(self.has(READ_ONLY), "read_only");
        push(self.has(REQUIRED), "required");
        push(self.has(INVALID_ENTRY), "invalid");
        push(self.has(MODAL), "modal");
        push(self.has(BUSY), "busy");
        push(
            interactive && !self.has(ENABLED) && !self.has(SENSITIVE),
            "disabled",
        );
        out
    }
}

/// Writes a snapshot as text for a person, in Spanish.
pub fn render(snapshot: &Snapshot) -> String {
    let mut out = String::new();
    if snapshot.windows.is_empty() {
        out.push_str("No hay ventanas abiertas que se puedan leer.\n");
    } else {
        let _ = writeln!(out, "Ventanas abiertas ({}):", snapshot.windows.len());
        for window in &snapshot.windows {
            let mark = if window.active { "*" } else { " " };
            let title = if window.title.is_empty() {
                "sin título".to_string()
            } else {
                format!("«{}»", window.title)
            };
            let active = if window.active { " (activa)" } else { "" };
            let place = window.rect.map_or_else(String::new, |rect| {
                format!(
                    ", de {} × {} en {},{}",
                    rect.width, rect.height, rect.x, rect.y
                )
            });
            let _ = writeln!(out, "  {mark} {title} — {}{active}{place}", window.app);
        }
    }
    match &snapshot.active {
        Some(root) => {
            out.push('\n');
            render_node(root, 0, &mut out);
        }
        None if snapshot.windows.iter().any(|window| window.active) => {
            out.push_str("\nLa aplicación de la ventana activa no dice qué tiene dentro.\n");
        }
        None if !snapshot.windows.is_empty() => {
            out.push_str("\nNinguna ventana está activa ahora mismo.\n");
        }
        None => {}
    }
    let limits = if snapshot.truncated {
        ", sin leer todo por los límites"
    } else {
        ""
    };
    let _ = writeln!(
        out,
        "\n{} elementos leídos en {} ms{limits}.",
        snapshot.nodes, snapshot.elapsed_ms
    );
    if snapshot.unresponsive > 0 {
        let _ = writeln!(
            out,
            "{} aplicaciones no contestaron a tiempo.",
            snapshot.unresponsive
        );
    }
    out
}

fn render_node(node: &Node, depth: usize, out: &mut String) {
    let indent = "  ".repeat(depth);
    let _ = write!(out, "{indent}{}", node.role);
    if !node.name.is_empty() {
        let _ = write!(out, " «{}»", one_line(&node.name));
    }
    if node.role == "password_text" {
        out.push_str(" (texto oculto)");
    } else if let Some(text) = &node.text {
        let _ = write!(out, ": {}", one_line(text));
    }
    if let Some(value) = node.value {
        let _ = write!(out, " = {value}");
    }
    if !node.states.is_empty() {
        let _ = write!(out, " [{}]", node.states.join(", "));
    }
    out.push('\n');
    for child in &node.children {
        render_node(child, depth + 1, out);
    }
    if node.unread > 0 {
        let _ = writeln!(out, "{indent}  … y {} más sin leer", node.unread);
    }
}

fn one_line(text: &str) -> String {
    text.split_whitespace().collect::<Vec<_>>().join(" ")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_tables_match_atspi() {
        assert_eq!(tables::ROLES[0], "invalid");
        assert_eq!(role_name(23), "frame");
        assert_eq!(role_name(40), "password_text");
        assert_eq!(role_name(43), "push_button");
        assert_eq!(role_name(60), "terminal");
        assert_eq!(role_name(61), "text");
        assert_eq!(role_name(9999), "role_9999");
        for (bit, name) in [
            (state::ACTIVE, "active"),
            (state::BUSY, "busy"),
            (state::CHECKED, "checked"),
            (state::COLLAPSED, "collapsed"),
            (state::EDITABLE, "editable"),
            (state::ENABLED, "enabled"),
            (state::EXPANDABLE, "expandable"),
            (state::EXPANDED, "expanded"),
            (state::FOCUSED, "focused"),
            (state::MODAL, "modal"),
            (state::PRESSED, "pressed"),
            (state::SELECTED, "selected"),
            (state::SENSITIVE, "sensitive"),
            (state::SHOWING, "showing"),
            (state::INDETERMINATE, "indeterminate"),
            (state::REQUIRED, "required"),
            (state::INVALID_ENTRY, "invalid_entry"),
            (state::READ_ONLY, "read_only"),
        ] {
            assert_eq!(tables::STATES[bit as usize], name, "bit {bit}");
        }
    }

    #[test]
    fn state_words() {
        // The frame of the GTK test window: active, enabled, sensitive,
        // showing, visible… (read from at-spi2-core 2.52 on 21-12-2026).
        let states = States::from_words(&[1_126_170_882, 0]);
        assert!(states.has(state::ACTIVE));
        assert!(states.has(state::SHOWING));
        assert!(!states.has(state::FOCUSED));
        let high = States::from_words(&[0, 1 << (state::REQUIRED - 32)]);
        assert!(high.has(state::REQUIRED));
        assert!(!high.has(64));
        assert_eq!(States::from_words(&[]), States::default());
    }

    #[test]
    fn windows_for_people() {
        let window = |app: &str, title: &str, role: &str, active| Window {
            id: 1,
            app: app.into(),
            title: title.into(),
            role: role.into(),
            active,
            rect: None,
        };
        for (expected, window) in [
            (
                true,
                window("dolphin", "Proyectos — Dolphin", "frame", false),
            ),
            // Untitled, but in front: the launcher of Plasma, for example.
            (true, window("plasmashell", "", "frame", true)),
            // An open menu and a question without a title do matter.
            (true, window("dolphin", "", "popup_menu", false)),
            (true, window("kwrite", " ", "dialog", false)),
            // What the first desktop of LUCIUS showed (22-12-2026).
            (false, window("plasmashell", "", "frame", false)),
            (false, window("systemsettings", " ", "filler", false)),
            (false, window("plasma-keyboard", "", "frame", true)),
            (false, window("plasma-keyboard", "", "frame", false)),
            (
                false,
                window(
                    "xwaylandvideobridge",
                    "Pasarela de grabación",
                    "frame",
                    false,
                ),
            ),
            (false, window("uriel-bar", "Uriel", "frame", true)),
        ] {
            assert_eq!(window.is_for_people(), expected, "{window:?}");
        }
    }

    #[test]
    fn notable_states() {
        let bits = |list: &[u32]| States(list.iter().fold(0, |acc, bit| acc | 1 << bit));
        assert_eq!(
            bits(&[state::ENABLED, state::SENSITIVE, state::CHECKED]).notable(true),
            ["checked"]
        );
        assert_eq!(
            bits(&[state::EXPANDABLE]).notable(true),
            ["collapsed", "disabled"]
        );
        assert_eq!(bits(&[]).notable(false), Vec::<String>::new());
    }

    fn sample() -> Snapshot {
        Snapshot {
            windows: vec![
                Window {
                    id: 1,
                    app: "atspi-app.py".into(),
                    title: "Prueba de Uriel".into(),
                    role: "frame".into(),
                    active: true,
                    rect: Some([320, 100, 1280, 800].into()),
                },
                Window {
                    id: 9,
                    app: "dolphin".into(),
                    title: String::new(),
                    role: "frame".into(),
                    active: false,
                    rect: None,
                },
            ],
            active: Some(Node {
                role: "frame".into(),
                name: "Prueba de Uriel".into(),
                states: vec!["active".into()],
                children: vec![
                    Node {
                        role: "password_text".into(),
                        name: "Contraseña".into(),
                        ..Node::default()
                    },
                    Node {
                        role: "text".into(),
                        text: Some("dos\n  líneas".into()),
                        states: vec!["editable".into()],
                        ..Node::default()
                    },
                    Node {
                        role: "spin_button".into(),
                        value: Some(42.0),
                        rect: Some([340, 600, 120, 28].into()),
                        ..Node::default()
                    },
                ],
                unread: 3,
                ..Node::default()
            }),
            nodes: 4,
            truncated: true,
            elapsed_ms: 12,
            ..Snapshot::default()
        }
    }

    #[test]
    fn the_text_for_people() {
        let text = render(&sample());
        assert_eq!(
            text,
            "Ventanas abiertas (2):\n\
             \x20 * «Prueba de Uriel» — atspi-app.py (activa), de 1280 × 800 en 320,100\n\
             \x20   sin título — dolphin\n\
             \n\
             frame «Prueba de Uriel» [active]\n\
             \x20 password_text «Contraseña» (texto oculto)\n\
             \x20 text: dos líneas [editable]\n\
             \x20 spin_button = 42\n\
             \x20 … y 3 más sin leer\n\
             \n\
             4 elementos leídos en 12 ms, sin leer todo por los límites.\n"
        );
        assert!(render(&Snapshot::default()).starts_with("No hay ventanas"));
    }

    #[test]
    fn rectangles_keep_to_whole_pixels() {
        let rect = |edges: [f64; 4]| {
            Rect::from_edges(edges[0], edges[1], edges[2], edges[3]).map(<[i32; 4]>::from)
        };
        assert_eq!(
            rect([680.0, 340.5, 1440.0, 890.5]),
            Some([680, 341, 760, 550])
        );
        // Neighbours stay together: one ends where the next starts.
        assert_eq!(rect([0.0, 0.0, 10.4, 5.0]), Some([0, 0, 10, 5]));
        assert_eq!(rect([10.4, 0.0, 20.0, 5.0]), Some([10, 0, 10, 5]));
        assert_eq!(rect([10.0, 0.0, 10.2, 5.0]), None);
        assert_eq!(rect([10.0, 0.0, 5.0, 5.0]), None);
        assert_eq!(rect([f64::NAN, 0.0, 0.0, 5.0]), None);
    }

    #[test]
    fn json_round_trip_leaves_out_empty_fields() {
        let snapshot = sample();
        let json = serde_json::to_string(&snapshot).unwrap();
        assert!(!json.contains("\"actions\""));
        assert!(!json.contains("enabled_now"));
        assert!(!json.contains("null"));
        assert!(json.contains("\"rect\":[340,600,120,28]"));
        let back: Snapshot = serde_json::from_str(&json).unwrap();
        assert_eq!(back, snapshot);
    }
}
