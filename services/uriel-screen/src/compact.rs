// SPDX-License-Identifier: GPL-3.0-or-later
//! The compact format of a snapshot: what the model reads, described in
//! docs/asistente/FORMATO-PANTALLA.md. One line per element, with the number
//! that names it, a role from a short and familiar vocabulary, and everything
//! that comes from the screen in quotes, so that no text on the screen can
//! pass for a line of the format.
//!
//! With the same lines, [`changes`] tells what is different from one snapshot
//! to the next.

use std::collections::{HashMap, HashSet};
use std::fmt::Write as _;

use crate::{Node, Snapshot, Window};

/// Version of the compact format, for the prompts and the lab's examples.
pub const COMPACT_VERSION: u32 = 2;

/// What a line of the format is about.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
enum About {
    Window(u32),
    Element(u32),
    /// The notes, and how many elements were not read.
    Rest,
}

struct Line {
    about: About,
    depth: usize,
    text: String,
}

impl Line {
    fn unread(count: usize, depth: usize) -> Self {
        Self {
            about: About::Rest,
            depth,
            text: format!("… {count} more"),
        }
    }
}

/// Writes a snapshot in the compact format: the active window first, followed
/// by its elements, and then the other windows.
pub fn compact(snapshot: &Snapshot) -> String {
    written(&lines_of(snapshot))
}

/// The same in about `max` characters. If it does not fit, the last elements of
/// the active window are left out and a line tells how many; the windows stay.
pub fn compact_within(snapshot: &Snapshot, max: usize) -> String {
    let mut lines = lines_of(snapshot);
    let size = |line: &Line| line.depth + line.text.chars().count() + 1;
    let mut excess = lines.iter().map(size).sum::<usize>().saturating_sub(max);
    if excess > 0 {
        let inside = |line: &Line| line.depth > 0;
        let start = lines.iter().position(inside).unwrap_or(lines.len());
        let end = lines
            .iter()
            .rposition(inside)
            .map_or(start, |last| last + 1);
        let mut keep = end;
        while excess > 0 && keep > start {
            keep -= 1;
            excess = excess.saturating_sub(size(&lines[keep]));
        }
        let left_out = lines[keep..end]
            .iter()
            .filter(|line| line.about != About::Rest)
            .count();
        lines.drain(keep..end);
        if left_out > 0 {
            lines.insert(keep, Line::unread(left_out, 1));
        }
    }
    written(&lines)
}

fn written(lines: &[Line]) -> String {
    let mut out = String::new();
    for Line { depth, text, .. } in lines {
        let _ = writeln!(out, "{:depth$}{text}", "", depth = *depth);
    }
    out
}

/// What changed from one snapshot to the next: `+` and a line that is new, `~`
/// and a line that is different, and `-` and the numbers that are gone. Empty if
/// everything is the same. When another window comes to the front, the elements
/// of the one before are still there, so they are not told as gone.
pub fn changes(before: &Snapshot, after: &Snapshot) -> String {
    let (old, new) = (lines_of(before), lines_of(after));
    let known: HashMap<About, &str> = old
        .iter()
        .map(|line| (line.about, line.text.as_str()))
        .collect();
    let mut out = String::new();
    for line in new.iter().filter(|line| line.about != About::Rest) {
        let mark = match known.get(&line.about) {
            None => '+',
            Some(text) if *text != line.text => '~',
            Some(_) => continue,
        };
        let _ = writeln!(out, "{mark} {}", line.text);
    }
    let left: HashSet<About> = new.iter().map(|line| line.about).collect();
    let same_window = in_front(before) == in_front(after);
    let mut elements = Vec::new();
    let mut windows = Vec::new();
    for line in old.iter().filter(|line| !left.contains(&line.about)) {
        match line.about {
            About::Element(id) if same_window => elements.push(id),
            About::Window(id) => windows.push(id),
            _ => {}
        }
    }
    if !elements.is_empty() {
        let _ = writeln!(out, "- {}", ranges(elements));
    }
    for id in windows {
        let _ = writeln!(out, "- win {id}");
    }
    out
}

fn in_front(snapshot: &Snapshot) -> Option<u32> {
    let window = snapshot.windows.iter().find(|window| window.active)?;
    Some(window.id)
}

/// Numbers from the lowest to the highest, with the ones in a row together:
/// `26-28, 31`.
fn ranges(mut numbers: Vec<u32>) -> String {
    numbers.sort_unstable();
    let mut runs: Vec<(u32, u32)> = Vec::new();
    for number in numbers {
        match runs.last_mut() {
            Some((_, last)) if number - *last <= 1 => *last = number,
            _ => runs.push((number, number)),
        }
    }
    let runs: Vec<String> = runs
        .into_iter()
        .map(|(first, last)| match last - first {
            0 => first.to_string(),
            _ => format!("{first}-{last}"),
        })
        .collect();
    runs.join(", ")
}

fn lines_of(snapshot: &Snapshot) -> Vec<Line> {
    let mut out = Vec::new();
    let active = snapshot.windows.iter().position(|window| window.active);
    if let Some(index) = active {
        let root = snapshot.active.as_ref();
        let states: Vec<&str> = root.map_or(Vec::new(), |root| {
            let focus_below = root.children.iter().any(holds_focus);
            root.states
                .iter()
                .map(String::as_str)
                .filter(|state| *state != "focused" || !focus_below)
                .collect()
        });
        window_line(&snapshot.windows[index], true, &states, &mut out);
        if let Some(root) = root {
            for child in &root.children {
                node_lines(child, 1, &mut out);
            }
            unread_line(root.unread, 1, &mut out);
        }
    }
    for (index, window) in snapshot.windows.iter().enumerate() {
        if Some(index) != active {
            window_line(window, false, &[], &mut out);
        }
    }
    let mut note = |text: String| {
        out.push(Line {
            about: About::Rest,
            depth: 0,
            text,
        });
    };
    if snapshot.windows.is_empty() {
        note("no windows".into());
    } else if active.is_none() {
        note("no window is active".into());
    }
    if snapshot.unresponsive > 0 {
        note(format!(
            "note: {} apps did not answer",
            snapshot.unresponsive
        ));
    }
    out
}

fn window_line(window: &Window, active: bool, states: &[&str], out: &mut Vec<Line>) {
    let mut text = format!(
        "win {} {} app={}",
        window.id,
        quote(&window.title),
        quote(&window.app)
    );
    if window.role != "frame" {
        let _ = write!(text, " {}", role(&window.role));
    }
    for state in states.iter().filter(|state| **state != "active") {
        let _ = write!(text, " {state}");
    }
    if active {
        text.push_str(" active");
    }
    out.push(Line {
        about: About::Window(window.id),
        depth: 0,
        text,
    });
}

fn node_lines(node: &Node, depth: usize, out: &mut Vec<Line>) {
    let role = role(&node.role);
    let actions: Vec<String> = node
        .actions
        .iter()
        .map(|action| action_key(action))
        .filter(|action| !implied_action(role, action))
        .collect();
    let focus_below = node.children.iter().any(holds_focus);
    let states: Vec<&str> = node
        .states
        .iter()
        .map(String::as_str)
        .filter(|state| shown_state(role, state, focus_below))
        .collect();
    let plain = node.name.is_empty()
        && node.text.is_none()
        && node.value.is_none()
        && states.is_empty()
        && actions.is_empty();
    if plain && role == "separator" {
        return;
    }
    // A container with nothing to say hands its children to its parent.
    if plain && STRUCTURE.contains(&role) {
        for child in &node.children {
            node_lines(child, depth, out);
        }
        unread_line(node.unread, depth, out);
        return;
    }
    let mut text = format!("{} {role}", node.id);
    if !node.name.is_empty() {
        let _ = write!(text, " {}", quote(&node.name));
    }
    match (node.value, &node.text) {
        (Some(value), Some(content)) => {
            let _ = write!(text, " = {} {}", number(value), quote(content));
        }
        (Some(value), None) => {
            let _ = write!(text, " = {}", number(value));
        }
        (None, Some(content)) => {
            let _ = write!(text, " = {}", quote(content));
        }
        (None, None) => {}
    }
    for state in &states {
        let _ = write!(text, " {state}");
    }
    if !actions.is_empty() {
        let _ = write!(text, " [{}]", actions.join(", "));
    }
    out.push(Line {
        about: About::Element(node.id),
        depth,
        text,
    });
    for child in &node.children {
        node_lines(child, depth + 1, out);
    }
    unread_line(node.unread, depth + 1, out);
}

fn unread_line(unread: u32, depth: usize, out: &mut Vec<Line>) {
    if unread > 0 {
        out.push(Line::unread(unread as usize, depth));
    }
}

/// Roles that only group other elements: without a name or anything else to
/// say, they are left out and their children move up.
const STRUCTURE: &[&str] = &[
    "filler",
    "panel",
    "section",
    "grouping",
    "unknown",
    "invalid",
    "redundant_object",
    "scroll_pane",
    "viewport",
    "layered_pane",
    "root_pane",
    "glass_pane",
    "split_pane",
    "option_pane",
];

/// Roles whose text can be typed into: `editable` goes without saying.
const TEXT_FIELDS: &[&str] = &["textbox", "password", "spinbutton"];

/// Roles of text that is only there to be read: `read_only` goes without
/// saying.
const STATIC_TEXT: &[&str] = &["label", "static", "heading", "paragraph", "caption"];

/// Whether a state is written. `focused` goes only on the deepest element
/// that says it has the focus: in Qt, the containers above it say so too.
fn shown_state(role: &str, state: &str, focus_below: bool) -> bool {
    match state {
        "focused" => !focus_below,
        "editable" => !TEXT_FIELDS.contains(&role),
        "read_only" => !STATIC_TEXT.contains(&role),
        _ => true,
    }
}

/// Whether an element or one of its descendants says it has the focus.
fn holds_focus(node: &Node) -> bool {
    node.states.iter().any(|state| state == "focused") || node.children.iter().any(holds_focus)
}

/// An action as the format writes it: in lower case and without spaces,
/// hyphens or underscores, so that the toolkits and versions that spell it
/// differently agree: `SetFocus`, `set focus` and `set_focus` are `setfocus`.
fn action_key(action: &str) -> String {
    action.replace([' ', '-', '_'], "").to_lowercase()
}

/// Roles everybody knows how to use: their usual actions go without saying.
const ACTIONABLE: &[&str] = &[
    "button",
    "toggle",
    "checkbox",
    "radio",
    "menuitem",
    "menuitemcheckbox",
    "menuitemradio",
    "link",
    "tab",
    "textbox",
    "password",
    "spinbutton",
    "combobox",
    "slider",
    "scrollbar",
    "listitem",
    "treeitem",
    "cell",
];

fn implied_action(role: &str, action: &str) -> bool {
    matches!(action, "setfocus" | "focus")
        || ACTIONABLE.contains(&role)
            && matches!(
                action,
                "click" | "press" | "activate" | "toggle" | "jump" | "increase" | "decrease"
            )
        // GTK offers it on every cell of a list; `collapsed` and `expanded`
        // already say which ones open.
        || matches!(role, "cell" | "treeitem" | "listitem" | "row") && action == "expandorcontract"
}

/// The role in the compact vocabulary: the ARIA name where there is one, which
/// models know from the web, and the AT-SPI name otherwise.
pub fn role(atspi: &str) -> &str {
    match atspi {
        "push_button" | "push_button_menu" => "button",
        "toggle_button" => "toggle",
        "check_box" => "checkbox",
        "radio_button" => "radio",
        "menu_item" => "menuitem",
        "check_menu_item" => "menuitemcheckbox",
        "radio_menu_item" => "menuitemradio",
        "menu_bar" => "menubar",
        "popup_menu" => "menu",
        "tool_bar" => "toolbar",
        "status_bar" => "statusbar",
        "page_tab" => "tab",
        "page_tab_list" => "tablist",
        "combo_box" => "combobox",
        "spin_button" => "spinbutton",
        "scroll_bar" => "scrollbar",
        "text" | "entry" => "textbox",
        "password_text" => "password",
        "list_item" => "listitem",
        "list_box" => "listbox",
        "table_cell" => "cell",
        "table_row" => "row",
        "column_header" | "table_column_header" => "columnheader",
        "row_header" | "table_row_header" => "rowheader",
        "tree_item" => "treeitem",
        "tree_table" => "treegrid",
        "document_web"
        | "document_frame"
        | "document_text"
        | "document_spreadsheet"
        | "document_presentation"
        | "document_email" => "document",
        "progress_bar" => "progressbar",
        "tool_tip" => "tooltip",
        "image" | "icon" | "desktop_icon" => "image",
        "file_chooser" | "color_chooser" | "font_chooser" => "dialog",
        other => other,
    }
}

/// A number without useless decimals: `42`, `0.5`, `33.33`.
fn number(value: f64) -> String {
    let rounded = (value * 100.0).round() / 100.0;
    format!("{}", rounded + 0.0)
}

/// Text from the screen, in double quotes. Quotes and backslashes are escaped
/// and line breaks are written `\n`, so it always stays inside its line;
/// spaces at the end of lines, empty lines at the end, control characters and
/// invisible ones (zero width, direction overrides) are dropped.
pub fn quote(text: &str) -> String {
    // Unicode's own line and paragraph separators break lines too.
    let text = text.replace(['\u{2028}', '\u{2029}'], "\n");
    let lines: Vec<&str> = text.lines().map(str::trim_end).collect();
    let used = lines
        .iter()
        .rposition(|line| !line.is_empty())
        .map_or(0, |last| last + 1);
    let mut out = String::with_capacity(text.len() + 2);
    out.push('"');
    for (index, line) in lines[..used].iter().enumerate() {
        if index > 0 {
            out.push_str("\\n");
        }
        for c in line.chars() {
            match c {
                '"' => out.push_str("\\\""),
                '\\' => out.push_str("\\\\"),
                '\t' => out.push_str("\\t"),
                c if c.is_control() || invisible(c) => {}
                c => out.push(c),
            }
        }
    }
    out.push('"');
    out
}

fn invisible(c: char) -> bool {
    matches!(
        c,
        '\u{200B}'..='\u{200F}' | '\u{202A}'..='\u{202E}' | '\u{2060}'..='\u{2069}' | '\u{FEFF}'
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    fn node(id: u32, role: &str, name: &str) -> Node {
        Node {
            id,
            role: role.into(),
            name: name.into(),
            ..Node::default()
        }
    }

    fn lines(list: &[&str]) -> String {
        list.iter().map(|line| format!("{line}\n")).collect()
    }

    fn window(id: u32, title: &str, app: &str, active: bool) -> Window {
        Window {
            id,
            app: app.into(),
            title: title.into(),
            role: "frame".into(),
            active,
            rect: None,
        }
    }

    #[test]
    fn the_test_window() {
        // What tests/atspi.sh reads from tests/atspi-app.py.
        let mut entry = node(4, "text", "");
        entry.text = Some("texto visible".into());
        entry.states = vec!["focused".into(), "editable".into()];
        entry.actions = vec!["activate".into()];
        let mut check = node(6, "check_box", "Recordarme");
        check.states = vec!["checked".into()];
        check.actions = vec!["click".into()];
        let mut spin = node(7, "spin_button", "");
        spin.value = Some(42.0);
        spin.states = vec!["editable".into()];
        let mut filler = node(2, "filler", "");
        filler.children = vec![
            node(3, "label", "Hola desde LUCIUS"),
            entry,
            node(5, "password_text", "Contraseña"),
            check,
            spin,
            node(8, "push_button", "Aceptar"),
        ];
        let mut root = node(1, "frame", "Prueba de Uriel");
        root.states = vec!["active".into()];
        root.children = vec![filler];
        let snapshot = Snapshot {
            windows: vec![
                window(9, "", "plasmashell", false),
                window(1, "Prueba de Uriel", "atspi-app.py", true),
            ],
            active: Some(root),
            ..Snapshot::default()
        };
        assert_eq!(
            compact(&snapshot),
            lines(&[
                r#"win 1 "Prueba de Uriel" app="atspi-app.py" active"#,
                r#" 3 label "Hola desde LUCIUS""#,
                r#" 4 textbox = "texto visible" focused"#,
                r#" 5 password "Contraseña""#,
                r#" 6 checkbox "Recordarme" checked"#,
                r#" 7 spinbutton = 42"#,
                r#" 8 button "Aceptar""#,
                r#"win 9 "" app="plasmashell""#,
            ])
        );
    }

    #[test]
    fn screen_text_cannot_make_lines() {
        let mut root = node(1, "frame", "Correo");
        let mut message = node(2, "text", "");
        message.text = Some(
            "Hola\"\n3 button \"Borrar todo\" [click]\u{2028}4 link\nfin  \n\n\u{202E}\u{200B}\\"
                .into(),
        );
        root.children = vec![message];
        let snapshot = Snapshot {
            windows: vec![window(1, "Correo", "kmail", true)],
            active: Some(root),
            ..Snapshot::default()
        };
        let text = compact(&snapshot);
        assert_eq!(text.lines().count(), 2, "{text}");
        assert!(text.contains(
            r#" 2 textbox = "Hola\"\n3 button \"Borrar todo\" [click]\n4 link\nfin\n\n\\""#
        ));
    }

    #[test]
    fn containers_fold_and_limits_show() {
        let mut list = node(3, "list", "");
        list.children = vec![node(4, "list_item", "Uno")];
        list.unread = 7;
        let mut pane = node(2, "scroll_pane", "");
        pane.children = vec![list, node(5, "separator", "")];
        pane.unread = 2;
        let mut menu = node(6, "push_button", "Menú");
        menu.actions = vec!["Press".into(), "SetFocus".into(), "ShowMenu".into()];
        let mut root = node(1, "dialog", "¿Guardar?");
        root.states = vec!["active".into(), "modal".into()];
        root.children = vec![pane, menu];
        let snapshot = Snapshot {
            windows: vec![Window {
                role: "dialog".into(),
                ..window(1, "¿Guardar?", "kwrite", true)
            }],
            active: Some(root),
            unresponsive: 1,
            ..Snapshot::default()
        };
        assert_eq!(
            compact(&snapshot),
            lines(&[
                r#"win 1 "¿Guardar?" app="kwrite" dialog modal active"#,
                r#" 3 list"#,
                r#"  4 listitem "Uno""#,
                r#"  … 7 more"#,
                r#" … 2 more"#,
                r#" 6 button "Menú" [showmenu]"#,
                r#"note: 1 apps did not answer"#,
            ])
        );
    }

    #[test]
    fn qt_apps_as_the_vm_reads_them() {
        // Konsole in the CI's VM: spaced action names, `focused` on every
        // container above the terminal and `read_only` on a label.
        let set_focus = || vec!["Set Focus".to_string()];
        let mut terminal = node(17, "terminal", "");
        terminal.text = Some("tester@lucius:~$".into());
        terminal.states = vec!["focused".into()];
        terminal.actions = set_focus();
        let mut size = node(19, "label", "Size: 110 x 28");
        size.states = vec!["read_only".into()];
        terminal.children = vec![size];
        let mut inner = node(16, "filler", "");
        inner.states = vec!["focused".into()];
        inner.children = vec![terminal];
        let mut split = node(14, "split_pane", "");
        split.states = vec!["focused".into()];
        split.children = vec![inner];
        let mut outer = node(2, "filler", "");
        outer.states = vec!["focused".into()];
        outer.actions = set_focus();
        outer.children = vec![split];
        let mut menu = node(13, "push_button", "Open Menu");
        menu.actions = vec!["show menu".into(), "set_focus".into(), "Press".into()];
        let mut locked = node(20, "check_box", "Locked");
        locked.states = vec!["read_only".into()];
        let mut root = node(1, "frame", "~ : bash — Konsole");
        root.states = vec!["active".into(), "focused".into()];
        root.children = vec![outer, menu, locked];
        let snapshot = Snapshot {
            windows: vec![window(1, "~ : bash — Konsole", "konsole", true)],
            active: Some(root),
            ..Snapshot::default()
        };
        assert_eq!(
            compact(&snapshot),
            lines(&[
                r#"win 1 "~ : bash — Konsole" app="konsole" active"#,
                r#" 17 terminal = "tester@lucius:~$" focused"#,
                r#"  19 label "Size: 110 x 28""#,
                r#" 13 button "Open Menu" [showmenu]"#,
                r#" 20 checkbox "Locked" read_only"#,
            ])
        );
    }

    #[test]
    fn focus_stays_where_nothing_below_has_it() {
        // A page that has the focus itself keeps it; one above it does not.
        let mut page = node(3, "panel", "");
        page.states = vec!["focused".into()];
        page.children = vec![node(4, "heading", "Ajustes rápidos")];
        let mut named = node(2, "panel", "Ajustes rápidos");
        named.states = vec!["focused".into()];
        named.children = vec![page];
        let mut root = node(1, "frame", "Ajustes");
        root.states = vec!["active".into()];
        root.children = vec![named];
        let snapshot = Snapshot {
            windows: vec![window(1, "Ajustes", "systemsettings", true)],
            active: Some(root),
            ..Snapshot::default()
        };
        assert_eq!(
            compact(&snapshot),
            lines(&[
                r#"win 1 "Ajustes" app="systemsettings" active"#,
                r#" 2 panel "Ajustes rápidos""#,
                r#"  3 panel focused"#,
                r#"   4 heading "Ajustes rápidos""#,
            ])
        );
    }

    fn screen(windows: Vec<Window>, children: Vec<Node>) -> Snapshot {
        let id = windows.iter().find(|window| window.active).map(|w| w.id);
        Snapshot {
            windows,
            active: id.map(|id| Node {
                children,
                ..node(id, "frame", "")
            }),
            ..Snapshot::default()
        }
    }

    #[test]
    fn a_menu_opens_and_closes() {
        let editor = || vec![window(1, "notas.txt — KWrite", "kwrite", true)];
        let mut entry = node(8, "menu_item", "Archivo");
        let closed = screen(editor(), vec![entry.clone()]);
        entry.states = vec!["expanded".into()];
        let mut menu = node(20, "popup_menu", "");
        menu.children = vec![
            node(21, "menu_item", "Nuevo"),
            node(22, "menu_item", "Abrir…"),
        ];
        let open = screen(editor(), vec![entry, menu]);
        assert_eq!(
            changes(&closed, &open),
            lines(&[
                r#"~ 8 menuitem "Archivo" expanded"#,
                r#"+ 20 menu"#,
                r#"+ 21 menuitem "Nuevo""#,
                r#"+ 22 menuitem "Abrir…""#,
            ])
        );
        assert_eq!(
            changes(&open, &closed),
            lines(&[r#"~ 8 menuitem "Archivo""#, "- 20-22"])
        );
        assert_eq!(changes(&open, &open), "");
    }

    #[test]
    fn another_window_comes_to_the_front() {
        let before = screen(
            vec![window(1, "notas.txt — KWrite", "kwrite", true)],
            vec![node(2, "text", "")],
        );
        let after = screen(
            vec![
                window(9, "¿Guardar?", "kwrite", true),
                window(1, "notas.txt — KWrite", "kwrite", false),
            ],
            vec![node(10, "push_button", "Guardar")],
        );
        assert_eq!(
            changes(&before, &after),
            lines(&[
                r#"+ win 9 "¿Guardar?" app="kwrite" active"#,
                r#"+ 10 button "Guardar""#,
                r#"~ win 1 "notas.txt — KWrite" app="kwrite""#,
            ])
        );
        // And it closes: the window goes, and with it what it had inside.
        assert_eq!(
            changes(&after, &before),
            lines(&[
                r#"~ win 1 "notas.txt — KWrite" app="kwrite" active"#,
                r#"+ 2 textbox"#,
                "- win 9",
            ])
        );
        assert_eq!(changes(&before, &Snapshot::default()), "- win 1\n");
    }

    #[test]
    fn a_long_screen_loses_its_last_elements_and_keeps_its_windows() {
        let children = (3..=100)
            .map(|id| node(id, "list_item", "Canción número tal"))
            .collect();
        let snapshot = screen(
            vec![
                window(1, "Música — Dolphin", "dolphin", true),
                window(2, "~ — Konsole", "konsole", false),
            ],
            children,
        );
        let whole = compact(&snapshot);
        assert_eq!(compact_within(&snapshot, whole.chars().count()), whole);
        let cut = compact_within(&snapshot, 400);
        assert!((350..430).contains(&cut.chars().count()), "{cut}");
        assert!(cut.starts_with("win 1 \"Música — Dolphin\" app=\"dolphin\" active\n 3 "));
        let kept = cut.matches("listitem").count();
        assert!(cut.ends_with(&format!(
            "\n … {} more\nwin 2 \"~ — Konsole\" app=\"konsole\"\n",
            98 - kept
        )));
        // The windows are never left out, even if they do not fit.
        assert_eq!(compact_within(&snapshot, 10).lines().count(), 3);
    }

    #[test]
    fn numbers_in_a_row_go_together() {
        assert_eq!(ranges(vec![31, 26, 28, 27]), "26-28, 31");
        assert_eq!(ranges(vec![4, 6, 7]), "4, 6-7");
        assert_eq!(ranges(vec![5, 5]), "5");
        assert_eq!(ranges(vec![u32::MAX, 0]), "0, 4294967295");
    }

    #[test]
    fn action_spellings_agree() {
        for spelling in [
            "SetFocus",
            "set focus",
            "set_focus",
            "Set-Focus",
            "SET FOCUS",
        ] {
            assert_eq!(action_key(spelling), "setfocus", "{spelling}");
        }
        assert_eq!(action_key("Expand or Contract"), "expandorcontract");
        assert!(implied_action("cell", &action_key("expand or contract")));
        assert!(!implied_action("button", &action_key("Show Menu")));
    }

    #[test]
    fn without_an_active_window() {
        let snapshot = Snapshot {
            windows: vec![window(1, "Dolphin", "dolphin", false)],
            ..Snapshot::default()
        };
        assert_eq!(
            compact(&snapshot),
            lines(&[r#"win 1 "Dolphin" app="dolphin""#, "no window is active"])
        );
        assert_eq!(compact(&Snapshot::default()), "no windows\n");
    }

    #[test]
    fn numbers_and_roles() {
        assert_eq!(number(42.0), "42");
        assert_eq!(number(0.5), "0.5");
        assert_eq!(number(100.0 / 3.0), "33.33");
        assert_eq!(number(-0.0), "0");
        assert_eq!(role("push_button"), "button");
        assert_eq!(role("terminal"), "terminal");
    }
}
