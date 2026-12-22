// SPDX-License-Identifier: GPL-3.0-or-later
//! Where the windows are: what KWin, the compositor, says about them.
//!
//! On Wayland an application does not know where its windows are, so AT-SPI only gives the
//! place of an element inside its window. [`Desktop`] loads a small script in KWin (`kwin.js`)
//! that sends the list of windows here after each change. The rest of this module puts together
//! what the applications and KWin say about the same window, and turns the places inside a
//! window into places on the screen. Custodio takes over from the script in phase A3.

use std::io::Write as _;
use std::os::unix::fs::OpenOptionsExt as _;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, MutexGuard};
use std::time::Duration;

use serde::{Deserialize, Serialize};
use tokio::sync::watch;
use zbus::message::Header;
use zbus::wire::DynamicDeserialize;
use zbus::{Connection, DynamicType, fdo};

use crate::{MACHINERY, Rect};

/// The object of urield that KWin's script calls.
pub const WINDOWS_PATH: &str = "/io/github/isaactrivi14/Uriel1/Windows";

const KWIN: &str = "org.kde.KWin";
const SCRIPTING_PATH: &str = "/Scripting";
const SCRIPTING: &str = "org.kde.kwin.Scripting";
const SCRIPT_INTERFACE: &str = "org.kde.kwin.Script";
/// The name of our script in KWin. A second urield finds the script of the first by it.
const PLUGIN: &str = "uriel-windows";
const SCRIPT: &str = include_str!("kwin.js");

/// Time for one call to KWin, so that a frozen one cannot stall Uriel.
const PATIENCE: Duration = Duration::from_secs(2);
/// Time for the first list, once the script has run.
const FIRST_LIST: Duration = Duration::from_millis(500);
/// A longer list than this is not KWin's.
const MAX_MESSAGE: usize = 1 << 20;
/// Two sizes that differ in less than this are the same, with the rounding of a scaled screen.
const SLACK: f64 = 2.0;

/// Why there is nothing from KWin.
#[derive(Debug, PartialEq)]
pub enum AttachError {
    /// The session has no KWin: it is not graphical, or it is another desktop.
    NoKwin,
    Failed(String),
}

impl std::fmt::Display for AttachError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            AttachError::NoKwin => f.write_str("there is no KWin in this session"),
            AttachError::Failed(detail) => f.write_str(detail),
        }
    }
}

impl std::error::Error for AttachError {}

/// What part of the desktop a window is.
#[derive(Clone, Copy, Debug, PartialEq, Deserialize)]
#[serde(rename_all = "snake_case")]
pub(crate) enum Kind {
    Window,
    Desktop,
    Panel,
    Popup,
    Notice,
    Keyboard,
}

/// A window, as KWin describes it. The measures are in the logical pixels of the screen.
#[derive(Clone, Debug, PartialEq, Deserialize)]
pub(crate) struct OnScreen {
    pub id: String,
    pub pid: i64,
    pub title: String,
    pub app: String,
    /// The program behind it, which is all there is for the layers of the desktop.
    pub program: String,
    pub kind: Kind,
    /// With its title bar.
    pub frame: Area,
    /// Without its title bar.
    pub client: Area,
    /// Everything it draws, with the shadows that some programs draw themselves.
    pub buffer: Area,
    pub active: bool,
    /// Not minimized, and on the desktop and the activity in use.
    pub visible: bool,
}

impl OnScreen {
    /// Uriel's own windows and the on-screen keyboard, which take the place of the active window
    /// while somebody is still working in another one.
    fn is_machinery(&self) -> bool {
        self.kind == Kind::Keyboard
            || MACHINERY.contains(&self.program.as_str())
            || MACHINERY.contains(&self.app.as_str())
    }

    /// Whether it is a window that a person would name: not a panel, a menu or a notice.
    pub(crate) fn is_for_people(&self) -> bool {
        self.kind == Kind::Window && !self.is_machinery() && !self.title.trim().is_empty()
    }

    /// Whether it says something while somebody works in another one. The desktop and the panels
    /// are always there.
    pub(crate) fn is_worth_telling(&self) -> bool {
        matches!(self.kind, Kind::Window | Kind::Popup)
    }

    /// Where it is, with its title bar, when it can be seen.
    pub(crate) fn place(&self) -> Option<Rect> {
        self.visible.then(|| self.frame.rect()).flatten()
    }
}

/// A rectangle as KWin gives it: left, top, width and height.
#[derive(Clone, Copy, Debug, PartialEq, Deserialize)]
pub(crate) struct Area(pub f64, pub f64, pub f64, pub f64);

impl Area {
    fn rect(self) -> Option<Rect> {
        Rect::from_edges(self.0, self.1, self.0 + self.2, self.1 + self.3)
    }

    fn has_size(self, (width, height): (i32, i32)) -> bool {
        (self.2 - f64::from(width)).abs() < SLACK && (self.3 - f64::from(height)).abs() < SLACK
    }
}

#[derive(Deserialize)]
struct Update {
    visit: u32,
    serial: u64,
    windows: Vec<OnScreen>,
}

#[derive(Default)]
struct State {
    /// The unique name on the bus of the KWin that has our script.
    kwin: Option<String>,
    /// Which time the script was loaded, so that a list from a script already gone is known.
    visit: u32,
    serial: u64,
    windows: Vec<OnScreen>,
    /// The windows that have been active and are still open, the last one at the end.
    history: Vec<String>,
}

impl State {
    /// The window somebody is working in: the active one or, when Uriel's bar or the on-screen
    /// keyboard took its place, the one that was active before and is still in sight.
    fn front(&self) -> Option<usize> {
        let active = self.windows.iter().position(|window| window.active)?;
        if !self.windows[active].is_machinery() {
            return Some(active);
        }
        let in_sight = |index: &usize| {
            let window = &self.windows[*index];
            window.visible && !window.is_machinery()
        };
        self.history
            .iter()
            .rev()
            .filter_map(|id| self.windows.iter().position(|window| window.id == *id))
            .find(in_sight)
            .or_else(|| {
                (0..self.windows.len())
                    .rev()
                    .find(|index| self.windows[*index].kind == Kind::Window && in_sight(index))
            })
    }
}

/// The windows at one moment, from the one at the bottom to the one on top.
#[derive(Clone, Debug)]
pub(crate) struct Layout {
    pub windows: Vec<OnScreen>,
    /// The window somebody is working in, among them.
    pub front: Option<usize>,
    /// How many lists had arrived, to wait for the next one.
    pub news: u64,
}

/// Why a list of windows was not taken.
#[derive(Debug, PartialEq)]
enum Refusal {
    Stranger,
    Unreadable(String),
}

/// The windows of the session, kept up to date by KWin.
#[derive(Default)]
pub struct Desktop {
    state: Mutex<State>,
    news: watch::Sender<u64>,
    attaching: tokio::sync::Mutex<()>,
}

impl Desktop {
    fn state(&self) -> MutexGuard<'_, State> {
        self.state.lock().unwrap_or_else(|err| err.into_inner())
    }

    /// The object for KWin's script, which the service puts at [`WINDOWS_PATH`].
    pub fn inbox(self: &Arc<Self>) -> Inbox {
        Inbox(self.clone())
    }

    /// Makes sure that the KWin of this session tells its windows here. It costs one question to
    /// the bus when it already does, so it goes before each reading: KWin may have restarted.
    pub async fn attach(&self, session: &Connection) -> Result<(), AttachError> {
        let _turn = self.attaching.lock().await;
        let Some(kwin) = kwin_of(session).await else {
            self.forget();
            return Err(AttachError::NoKwin);
        };
        if self.state().kwin.as_deref() == Some(kwin.as_str()) {
            return Ok(());
        }
        let loaded = self.load(session, &kwin).await;
        if loaded.is_err() {
            self.forget();
            unload(session).await;
        }
        loaded.map_err(AttachError::Failed)
    }

    async fn load(&self, session: &Connection, kwin: &str) -> Result<(), String> {
        let ourselves = session
            .unique_name()
            .ok_or("this connection has no name on the bus")?;
        let mut news = self.news.subscribe();
        let visit = self.expect(kwin);
        let script = ScriptFile::write(&script_for(ourselves.as_str(), visit))
            .map_err(|err| format!("cannot write the script for KWin: {err}"))?;
        // One that an earlier urield left behind. KWin says no to a second script with the same
        // name, and it takes a moment to let the first one go.
        unload(session).await;
        let mut number = -1;
        for wait in [0, 20, 100, 500] {
            tokio::time::sleep(Duration::from_millis(wait)).await;
            let question = (script.path(), PLUGIN);
            number = call(session, SCRIPTING_PATH, SCRIPTING, "loadScript", &question).await?;
            if number >= 0 {
                break;
            }
        }
        if number < 0 {
            return Err("KWin does not let go of an earlier script of Uriel".into());
        }
        call::<()>(
            session,
            &format!("{SCRIPTING_PATH}/Script{number}"),
            SCRIPT_INTERFACE,
            "run",
            &(),
        )
        .await?;
        if arrives(&mut news, FIRST_LIST).await {
            return Ok(());
        }
        // KWin numbers its scripts by how many there are, so after one leaves, two can have the
        // same number and `run` reaches the other. `start` runs all those that are not running.
        call::<()>(session, SCRIPTING_PATH, SCRIPTING, "start", &()).await?;
        if arrives(&mut news, PATIENCE).await {
            return Ok(());
        }
        Err("KWin took the script, but it does not tell its windows".into())
    }

    /// Takes the script out of KWin.
    pub async fn detach(&self, session: &Connection) {
        let _turn = self.attaching.lock().await;
        if self.state().kwin.is_some() {
            self.forget();
            unload(session).await;
        }
    }

    /// From now on, the windows come from this KWin.
    fn expect(&self, kwin: &str) -> u32 {
        let mut state = self.state();
        let visit = state.visit.wrapping_add(1);
        *state = State {
            kwin: Some(kwin.to_string()),
            visit,
            ..State::default()
        };
        visit
    }

    fn forget(&self) {
        let mut state = self.state();
        *state = State {
            visit: state.visit,
            ..State::default()
        };
    }

    fn update(&self, sender: &str, message: &str) -> Result<(), Refusal> {
        let mut state = self.state();
        if state.kwin.as_deref() != Some(sender) {
            return Err(Refusal::Stranger);
        }
        if message.len() > MAX_MESSAGE {
            return Err(Refusal::Unreadable("it is too long".into()));
        }
        let update: Update =
            serde_json::from_str(message).map_err(|err| Refusal::Unreadable(err.to_string()))?;
        // Late lists: calls are answered at the same time, so they can overtake each other.
        if update.visit != state.visit || update.serial <= state.serial {
            return Ok(());
        }
        state.serial = update.serial;
        state.windows = update.windows;
        let State {
            windows, history, ..
        } = &mut *state;
        if let Some(active) = windows.iter().find(|window| window.active) {
            history.retain(|id| *id != active.id);
            history.push(active.id.clone());
        }
        history.retain(|id| windows.iter().any(|window| window.id == *id));
        drop(state);
        self.news.send_modify(|count| *count += 1);
        Ok(())
    }

    /// The windows now, or nothing when no KWin tells them.
    pub(crate) fn layout(&self) -> Option<Layout> {
        let state = self.state();
        // Before the first list, there is nothing to say yet.
        (state.kwin.is_some() && state.serial > 0).then(|| Layout {
            windows: state.windows.clone(),
            front: state.front(),
            news: *self.news.borrow(),
        })
    }

    /// Waits for a list newer than `news`. Returns whether there is one.
    pub(crate) async fn newer_than(&self, news: u64, patience: Duration) -> bool {
        let mut receiver = self.news.subscribe();
        tokio::time::timeout(patience, receiver.wait_for(|count| *count > news))
            .await
            .is_ok_and(|waited| waited.is_ok())
    }
}

/// What KWin's script calls after each change. It only listens to the KWin that has the script.
pub struct Inbox(Arc<Desktop>);

#[zbus::interface(name = "io.github.isaactrivi14.Uriel1.Windows")]
impl Inbox {
    async fn update(&self, windows: String, #[zbus(header)] header: Header<'_>) -> fdo::Result<()> {
        let sender = header.sender().map_or("", |name| name.as_str());
        self.0
            .update(sender, &windows)
            .map_err(|refusal| match refusal {
                Refusal::Stranger => fdo::Error::AccessDenied(
                    "solo KWin puede decir dónde están las ventanas".into(),
                ),
                Refusal::Unreadable(detail) => {
                    tracing::warn!("KWin sent a list of windows that cannot be read: {detail}");
                    fdo::Error::InvalidArgs(format!(
                        "la lista de ventanas no se entiende: {detail}"
                    ))
                }
            })
    }
}

async fn arrives(news: &mut watch::Receiver<u64>, patience: Duration) -> bool {
    tokio::time::timeout(patience, news.changed())
        .await
        .is_ok_and(|changed| changed.is_ok())
}

/// The unique name of the KWin of this session, if there is one.
async fn kwin_of(session: &Connection) -> Option<String> {
    let question = session.call_method(
        Some("org.freedesktop.DBus"),
        "/org/freedesktop/DBus",
        Some("org.freedesktop.DBus"),
        "GetNameOwner",
        &KWIN,
    );
    let reply = tokio::time::timeout(PATIENCE, question).await.ok()?.ok()?;
    reply.body().deserialize().ok()
}

async fn unload(session: &Connection) {
    // It says false when there was none, which is fine.
    if let Err(err) =
        call::<bool>(session, SCRIPTING_PATH, SCRIPTING, "unloadScript", &PLUGIN).await
    {
        tracing::debug!("cannot take the script out of KWin: {err}");
    }
}

async fn call<R>(
    session: &Connection,
    path: &str,
    interface: &str,
    method: &str,
    body: &(impl Serialize + DynamicType),
) -> Result<R, String>
where
    R: for<'d> DynamicDeserialize<'d>,
{
    let question = session.call_method(Some(KWIN), path, Some(interface), method, body);
    match tokio::time::timeout(PATIENCE, question).await {
        Ok(Ok(reply)) => reply
            .body()
            .deserialize()
            .map_err(|err| format!("KWin's answer to {method} cannot be read: {err}")),
        Ok(Err(err)) => Err(format!("KWin's {method} failed: {err}")),
        Err(_) => Err(format!("KWin does not answer to {method}")),
    }
}

fn script_for(target: &str, visit: u32) -> String {
    SCRIPT
        .replace("@TARGET@", target)
        .replace("@VISIT@", &visit.to_string())
}

/// The script on disk while KWin reads it, in the private folder of the session.
struct ScriptFile(PathBuf);

impl ScriptFile {
    fn write(text: &str) -> std::io::Result<Self> {
        let folder = std::env::var_os("XDG_RUNTIME_DIR")
            .filter(|folder| Path::new(folder).is_absolute())
            .ok_or_else(|| std::io::Error::other("XDG_RUNTIME_DIR is not set"))?;
        let path = Path::new(&folder).join(format!("uriel-kwin-{}.js", std::process::id()));
        // One that a urield with the same number left behind.
        let _ = std::fs::remove_file(&path);
        let mut file = std::fs::OpenOptions::new()
            .write(true)
            .create_new(true)
            .mode(0o600)
            .open(&path)?;
        let script = Self(path);
        file.write_all(text.as_bytes())?;
        Ok(script)
    }

    fn path(&self) -> &str {
        self.0.to_str().unwrap_or_default()
    }
}

impl Drop for ScriptFile {
    fn drop(&mut self) {
        let _ = std::fs::remove_file(&self.0);
    }
}

/// What an application says about one of its windows.
#[derive(Clone, Copy, Debug)]
pub(crate) struct Said<'a> {
    pub pid: Option<u32>,
    pub title: &'a str,
    /// As the application counts it.
    pub size: Option<(i32, i32)>,
    pub active: bool,
}

/// Which window of KWin each window of the applications is.
pub(crate) fn pair(said: &[Said<'_>], windows: &[OnScreen]) -> Vec<Option<usize>> {
    let mut candidates: Vec<(i32, usize, usize)> = Vec::new();
    for (one, window) in said.iter().enumerate() {
        for (other, on_screen) in windows.iter().enumerate() {
            if let Some(likeness) = likeness(window, on_screen) {
                candidates.push((likeness, one, other));
            }
        }
    }
    // The surest pairs first. The sort is stable, so equal ones keep the order of the lists.
    candidates.sort_by_key(|(likeness, _, _)| -likeness);
    let mut pairs = vec![None; said.len()];
    let mut taken = vec![false; windows.len()];
    for (_, one, other) in candidates {
        if pairs[one].is_none() && !taken[other] {
            pairs[one] = Some(other);
            taken[other] = true;
        }
    }
    pairs
}

/// How sure it is that both speak of the same window; nothing when they cannot.
fn likeness(said: &Said<'_>, window: &OnScreen) -> Option<i32> {
    let same_program = said.pid.is_some_and(|pid| i64::from(pid) == window.pid);
    let (ours, theirs) = (one_line(said.title), one_line(&window.title));
    let titles = if ours.is_empty() || theirs.is_empty() {
        0
    } else if ours == theirs {
        4
    } else if begins(&ours, &theirs) || begins(&theirs, &ours) {
        2
    } else {
        // A title can change between the two answers, as the one of a terminal does.
        -3
    };
    // Flatpak puts a proxy between a program and the accessibility bus, which then knows the
    // number of the proxy and not the one of the program: only the title tells.
    if !same_program && titles < 4 {
        return None;
    }
    let sizes = match said.size {
        None => 0,
        Some(size) if window.client.has_size(size) || window.buffer.has_size(size) => 3,
        Some(_) => -2,
    };
    let likeness =
        if same_program { 4 } else { 0 } + titles + sizes + i32::from(said.active && window.active);
    (likeness >= 4).then_some(likeness)
}

/// Whether `long` is `short` and something more, such as the name of the application.
fn begins(long: &str, short: &str) -> bool {
    long.strip_prefix(short)
        .is_some_and(|rest| rest.starts_with(' '))
}

fn one_line(text: &str) -> String {
    text.split(|c: char| c.is_whitespace() || c.is_control())
        .filter(|word| !word.is_empty())
        .collect::<Vec<_>>()
        .join(" ")
}

/// The way from the places inside a window to the places on the screen.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct Placement {
    left: f64,
    top: f64,
    /// Logical pixels of the screen for each one that the application counts.
    scale: f64,
    /// What can be seen of the window: nothing outside it is on the screen.
    inside: Area,
}

impl Placement {
    /// Where the application starts to count, from the size it gives to its window. Nothing when
    /// the sizes do not agree: a place that may be wrong is worse than none.
    pub(crate) fn of(window: &OnScreen, size: (i32, i32)) -> Option<Self> {
        let at = |area: Area, scale: f64| Self {
            left: area.0,
            top: area.1,
            scale,
            inside: window.client,
        };
        // Most count from the window without its title bar; those that draw their own shadows,
        // from the corner of the shadows.
        let areas = [window.client, window.buffer];
        if let Some(area) = areas.iter().find(|area| area.has_size(size)) {
            return Some(at(*area, 1.0));
        }
        // Programs that count the real pixels of a scaled screen.
        areas.iter().find_map(|area| {
            let (across, down) = (area.2 / f64::from(size.0), area.3 / f64::from(size.1));
            let same_shape = (across / down - 1.0).abs() < 0.01;
            (same_shape && (0.25..=4.0).contains(&across)).then(|| at(*area, across))
        })
    }

    /// A rectangle inside the window, on the screen: the part of it that can be seen.
    pub(crate) fn put(&self, rect: Rect) -> Option<Rect> {
        let left = self.left + f64::from(rect.x) * self.scale;
        let top = self.top + f64::from(rect.y) * self.scale;
        let right = left + f64::from(rect.width) * self.scale;
        let bottom = top + f64::from(rect.height) * self.scale;
        let Area(x, y, width, height) = self.inside;
        Rect::from_edges(
            left.max(x),
            top.max(y),
            right.min(x + width),
            bottom.min(y + height),
        )
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn window(id: &str, title: &str, client: Area) -> OnScreen {
        OnScreen {
            id: id.into(),
            pid: 100,
            title: title.into(),
            app: "org.kde.dolphin".into(),
            program: "org.kde.dolphin".into(),
            kind: Kind::Window,
            frame: Area(client.0, client.1 - 36.0, client.2, client.3 + 36.0),
            client,
            buffer: client,
            active: false,
            visible: true,
        }
    }

    fn json(window: &OnScreen) -> serde_json::Value {
        let area = |area: Area| serde_json::json!([area.0, area.1, area.2, area.3]);
        serde_json::json!({
            "id": window.id, "pid": window.pid, "title": window.title, "app": window.app,
            "program": window.program,
            "kind": match window.kind {
                Kind::Window => "window",
                Kind::Desktop => "desktop",
                Kind::Panel => "panel",
                Kind::Popup => "popup",
                Kind::Notice => "notice",
                Kind::Keyboard => "keyboard",
            },
            "frame": area(window.frame), "client": area(window.client),
            "buffer": area(window.buffer),
            "active": window.active, "visible": window.visible,
        })
    }

    fn list(visit: u32, serial: u64, windows: &[OnScreen]) -> String {
        let windows: Vec<_> = windows.iter().map(json).collect();
        serde_json::json!({"visit": visit, "serial": serial, "windows": windows}).to_string()
    }

    const WIDE: Area = Area(100.0, 86.0, 800.0, 600.0);

    /// Two windows, the desktop, and what takes the place of the active one: Uriel's bar and the
    /// on-screen keyboard. The number says which one is active.
    fn desk(active: usize) -> Vec<OnScreen> {
        let mut windows = vec![
            window("desktop", "", Area(0.0, 0.0, 1920.0, 1080.0)),
            window("notes", "Notas", WIDE),
            window("files", "Proyectos", WIDE),
            window("bar", "Uriel", Area(600.0, 960.0, 720.0, 56.0)),
            window("keys", "", Area(300.0, 700.0, 1320.0, 380.0)),
        ];
        windows[0].kind = Kind::Desktop;
        windows[3].program = "uriel-bar".into();
        windows[4].kind = Kind::Keyboard;
        windows[active].active = true;
        windows
    }

    fn front(desktop: &Desktop) -> Option<String> {
        let layout = desktop.layout().unwrap();
        layout.front.map(|index| layout.windows[index].id.clone())
    }

    #[test]
    fn only_the_kwin_with_the_script_is_heard() {
        let desktop = Desktop::default();
        let message = list(1, 1, &desk(1));
        assert_eq!(desktop.update(":1.7", &message), Err(Refusal::Stranger));
        assert_eq!(desktop.expect(":1.7"), 1);
        // The script is loaded, but it has not said anything yet.
        assert!(desktop.layout().is_none());
        assert_eq!(desktop.update(":1.8", &message), Err(Refusal::Stranger));
        assert_eq!(desktop.update(":1.7", &message), Ok(()));
        assert_eq!(desktop.layout().unwrap().windows.len(), 5);
        assert!(matches!(
            desktop.update(":1.7", "{}"),
            Err(Refusal::Unreadable(_))
        ));
        let long = " ".repeat(MAX_MESSAGE + 1);
        assert!(matches!(
            desktop.update(":1.7", &long),
            Err(Refusal::Unreadable(_))
        ));
        desktop.forget();
        assert!(desktop.layout().is_none());
        assert_eq!(desktop.update(":1.7", &message), Err(Refusal::Stranger));
    }

    #[test]
    fn late_lists_change_nothing() {
        let desktop = Desktop::default();
        desktop.expect(":1.7");
        desktop.update(":1.7", &list(1, 2, &desk(1))).unwrap();
        desktop.update(":1.7", &list(1, 1, &desk(2))).unwrap();
        assert_eq!(front(&desktop).as_deref(), Some("notes"));
        assert_eq!(desktop.layout().unwrap().news, 1);
        // The script was loaded again: the numbers start over, and the old one is not heard.
        assert_eq!(desktop.expect(":1.7"), 2);
        desktop.update(":1.7", &list(1, 9, &desk(1))).unwrap();
        assert!(desktop.layout().is_none());
        desktop.update(":1.7", &list(2, 1, &desk(2))).unwrap();
        assert_eq!(front(&desktop).as_deref(), Some("files"));
    }

    #[test]
    fn uriels_bar_does_not_hide_the_window_in_use() {
        let desktop = Desktop::default();
        desktop.expect(":1.7");
        let mut serial = 0;
        let mut show = |windows: &[OnScreen]| {
            serial += 1;
            desktop.update(":1.7", &list(1, serial, windows)).unwrap();
            front(&desktop)
        };
        // Nothing was active before the bar: the window on top.
        assert_eq!(show(&desk(3)).as_deref(), Some("files"));
        assert_eq!(show(&desk(1)).as_deref(), Some("notes"));
        assert_eq!(show(&desk(3)).as_deref(), Some("notes"));
        assert_eq!(show(&desk(4)).as_deref(), Some("notes"));
        // The one in use is minimized with the bar open, and then closed.
        let mut minimized = desk(3);
        minimized[1].visible = false;
        assert_eq!(show(&minimized).as_deref(), Some("files"));
        let mut closed = desk(3);
        closed.remove(1);
        assert_eq!(show(&closed).as_deref(), Some("files"));
        // Working on the desktop itself.
        assert_eq!(show(&desk(0)).as_deref(), Some("desktop"));
        assert_eq!(show(&desk(3)).as_deref(), Some("desktop"));
        // Nothing is active.
        let mut idle = desk(1);
        idle[1].active = false;
        assert_eq!(show(&idle), None);
        // Only the bar is left.
        assert_eq!(show(&desk(3)[3..4]), None);
    }

    #[tokio::test]
    async fn waiting_for_news() {
        let desktop = Arc::new(Desktop::default());
        desktop.expect(":1.7");
        desktop.update(":1.7", &list(1, 1, &desk(1))).unwrap();
        let news = desktop.layout().unwrap().news;
        assert!(!desktop.newer_than(news, Duration::from_millis(5)).await);
        let writer = desktop.clone();
        let (newer, _) = tokio::join!(desktop.newer_than(news, Duration::from_secs(5)), async {
            writer.update(":1.7", &list(1, 2, &desk(2))).unwrap();
        });
        assert!(newer);
        // A list that arrived before waiting counts too.
        assert!(desktop.newer_than(news, Duration::from_secs(5)).await);
    }

    #[test]
    fn the_script_fits_its_reader() {
        assert!(SCRIPT.contains(&format!("\"{WINDOWS_PATH}\"")));
        assert!(SCRIPT.contains("\"io.github.isaactrivi14.Uriel1.Windows\""));
        let script = script_for(":1.42", 7);
        assert!(script.contains("const TARGET = \":1.42\";"));
        assert!(script.contains("const VISIT = Number(\"7\");"));
        assert!(!script.contains("@TARGET@") && !script.contains("@VISIT@"));
    }

    fn said(pid: u32, title: &str, size: (i32, i32)) -> Said<'_> {
        Said {
            pid: Some(pid),
            title,
            size: Some(size),
            active: false,
        }
    }

    #[test]
    fn windows_find_their_pair() {
        let mut windows = desk(1);
        windows[0].pid = 7;
        windows.push(window("panel", "", Area(0.0, 0.0, 1920.0, 30.0)));
        windows[5].pid = 7;
        windows[5].kind = Kind::Panel;
        let pairs = pair(
            &[
                // The desktop and the panel are of the same program and have no title.
                said(7, "", (1920, 30)),
                said(7, "", (1920, 1080)),
                // A popup of Plasma that is closed.
                said(7, "", (300, 200)),
                said(100, "Proyectos — Dolphin", (800, 600)),
                // The title changed between the two answers.
                said(100, "Notas *", (800, 600)),
                // A program in Flatpak, with the number of its proxy.
                said(999, "Uriel", (720, 56)),
                said(999, "", (1320, 380)),
            ],
            &windows,
        );
        assert_eq!(
            pairs,
            [Some(5), Some(0), None, Some(2), Some(1), Some(3), None]
        );
    }

    #[test]
    fn twin_windows_are_told_apart_by_the_active_one() {
        let mut windows = vec![window("a", "bash", WIDE), window("b", "bash", WIDE)];
        windows[1].active = true;
        let mut first = said(100, "bash", (800, 600));
        first.active = true;
        let pairs = pair(&[first, said(100, "bash", (800, 600))], &windows);
        assert_eq!(pairs, [Some(1), Some(0)]);
    }

    #[test]
    fn titles() {
        assert_eq!(one_line(" uno\u{2028}\tdos  \u{7}"), "uno dos");
        assert!(begins("Notas — KWrite", "Notas"));
        assert!(begins("Notas <2>", "Notas"));
        assert!(!begins("Notas2", "Notas"));
        assert!(!begins("Notas", "Notas"));
    }

    fn rect(x: i32, y: i32, width: i32, height: i32) -> Rect {
        Rect {
            x,
            y,
            width,
            height,
        }
    }

    #[test]
    fn places_inside_a_window_go_to_the_screen() {
        let mut dolphin = window("files", "Proyectos", Area(680.0, 340.5, 760.0, 550.0));
        let place = Placement::of(&dolphin, (760, 550)).unwrap();
        assert_eq!(
            place.put(rect(0, 0, 760, 550)),
            Some(rect(680, 341, 760, 550))
        );
        assert_eq!(
            place.put(rect(10, 20, 30, 40)),
            Some(rect(690, 361, 30, 40))
        );
        // Half out of the window, and out of it.
        assert_eq!(
            place.put(rect(740, 0, 100, 20)),
            Some(rect(1420, 341, 20, 20))
        );
        assert_eq!(
            place.put(rect(-50, 0, 60, 20)),
            Some(rect(680, 341, 10, 20))
        );
        assert_eq!(place.put(rect(0, 700, 100, 20)), None);
        // GTK, with its own shadows around the window.
        dolphin.buffer = Area(654.0, 317.5, 812.0, 602.0);
        let place = Placement::of(&dolphin, (812, 602)).unwrap();
        assert_eq!(
            place.put(rect(26, 23, 100, 30)),
            Some(rect(680, 341, 100, 30))
        );
        assert_eq!(
            place.put(rect(0, 0, 812, 602)),
            Some(rect(680, 341, 760, 550))
        );
        // It counts the real pixels of a screen at 150 %.
        let place = Placement::of(&dolphin, (1140, 825)).unwrap();
        assert_eq!(
            place.put(rect(300, 150, 60, 30)),
            Some(rect(880, 441, 40, 20))
        );
        // It is changing its size: better no place than a wrong one.
        assert_eq!(Placement::of(&dolphin, (900, 550)), None);
        assert_eq!(Placement::of(&dolphin, (0, 0)), None);
    }
}
