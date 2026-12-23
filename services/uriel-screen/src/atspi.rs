// SPDX-License-Identifier: GPL-3.0-or-later
//! The AT-SPI side: the accessibility bus, the registry of applications and
//! the objects of each window, called directly with zbus.
//!
//! The interfaces are the ones at-spi2-core describes and every toolkit of
//! the desktop implements (GTK, Qt, Chromium, Firefox). Each object costs a
//! few calls, so the calls of one object go out together and the objects of a
//! level of the tree are read at the same time, a bounded number at once.
//!
//! An application says where an element is inside its window. With what KWin
//! says about the windows (`kwin.rs`), that becomes a place on the screen.

use std::collections::HashMap;
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

use serde::Serialize;
use tokio::sync::Semaphore;
use tokio::task::JoinSet;
use zbus::Connection;
use zbus::wire::DynamicDeserialize;
use zbus::{DynamicType, OwnedObjectPath, OwnedVariant, Variant};

use crate::kwin::{Desktop, Layout, OnScreen, Placement, Said, pair};
use crate::{Limits, Node, Rect, Snapshot, States, Window, role_name, state};

const A11Y_BUS: &str = "org.a11y.Bus";
const A11Y_PATH: &str = "/org/a11y/bus";
const STATUS: &str = "org.a11y.Status";
const PROPERTIES: &str = "org.freedesktop.DBus.Properties";
const REGISTRY: &str = "org.a11y.atspi.Registry";
const ROOT: &str = "/org/a11y/atspi/accessible/root";
const NULL_PATH: &str = "/org/a11y/atspi/null";
const ACCESSIBLE: &str = "org.a11y.atspi.Accessible";
const TEXT: &str = "org.a11y.atspi.Text";
const VALUE: &str = "org.a11y.atspi.Value";
const ACTION: &str = "org.a11y.atspi.Action";
const COMPONENT: &str = "org.a11y.atspi.Component";

/// Where the coordinates of `GetExtents` start (AtspiCoordType).
const FROM_SCREEN: u32 = 0;
const FROM_WINDOW: u32 = 1;

/// Roles of an element that Qt takes for the window of what is inside it, so the
/// places there start at its corner (`getWindow` in Qt's atspiadaptor.cpp).
const WINDOWS_WITHIN: [&str; 3] = ["dialog", "frame", "window"];

/// Where the person types.
const TYPED_IN: [&str; 5] = ["text", "entry", "password_text", "terminal", "spin_button"];
/// What the person presses.
const PRESSED: [&str; 5] = [
    "push_button",
    "push_button_menu",
    "toggle_button",
    "check_box",
    "radio_button",
];

/// Time to wait for KWin when an application already says that another window
/// is in front.
const CATCH_UP: Duration = Duration::from_millis(50);

/// Objects read at the same time.
const IN_FLIGHT: usize = 24;
/// An element with more children than this is not opened at all.
const HUGE: i32 = 5000;
/// Actions kept from one element.
const MAX_ACTIONS: i32 = 8;
/// Longer action names are descriptions that a toolkit gave as names.
const MAX_ACTION_NAME: usize = 32;
/// Objects remembered for their identifiers; past this, numbering starts over.
const MAX_IDS: usize = 100_000;
/// Characters read back from the end of a terminal, at most, to find its last
/// lines under the blank rows.
const TAIL_READ: i32 = 65_536;

/// Why the screen could not be read.
#[derive(Debug)]
pub enum Error {
    /// There is no accessibility bus: at-spi2-core is missing or not running.
    Unavailable(String),
    /// The accessibility bus failed.
    Bus(zbus::Error),
}

impl std::fmt::Display for Error {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Error::Unavailable(detail) => write!(
                f,
                "la accesibilidad del escritorio no está disponible ({detail}); hace falta at-spi2-core"
            ),
            Error::Bus(err) => write!(f, "falló el bus de accesibilidad: {err}"),
        }
    }
}

impl std::error::Error for Error {}

impl From<zbus::Error> for Error {
    fn from(err: zbus::Error) -> Self {
        Error::Bus(err)
    }
}

/// Turns on the accessibility of the session (`org.a11y.Status.IsEnabled`) if
/// it is off, as screen readers do: Qt applications only publish their tree
/// when it is on. Returns whether it had to turn it on.
pub async fn ensure_enabled(session: &Connection) -> Result<bool, Error> {
    let reply = session
        .call_method(
            Some(A11Y_BUS),
            A11Y_PATH,
            Some(PROPERTIES),
            "Get",
            &(STATUS, "IsEnabled"),
        )
        .await
        .map_err(|err| Error::Unavailable(err.to_string()))?;
    let value: OwnedVariant = reply.body().deserialize()?;
    if bool::try_from(value).unwrap_or(false) {
        return Ok(false);
    }
    session
        .call_method(
            Some(A11Y_BUS),
            A11Y_PATH,
            Some(PROPERTIES),
            "Set",
            &(STATUS, "IsEnabled", Variant::from(true)),
        )
        .await?;
    Ok(true)
}

/// A connection to the accessibility bus of the session.
#[derive(Clone)]
pub struct Reader {
    bus: Connection,
    ids: Arc<Mutex<Ids>>,
    /// The process behind each name of the bus, which never changes.
    pids: Arc<Mutex<HashMap<String, u32>>>,
}

/// Small numbers for the objects seen, so the same element keeps its number
/// from one reading to the next while urield runs (the changes of phase A2.4
/// refer to them). An application that restarts gets new numbers.
#[derive(Default)]
struct Ids {
    known: HashMap<(String, String), u32>,
    next: u32,
}

impl Ids {
    fn of(&mut self, object: &Object) -> u32 {
        self.of_key((object.name.clone(), object.path.as_str().to_string()))
    }

    fn of_key(&mut self, key: (String, String)) -> u32 {
        if self.known.len() >= MAX_IDS {
            self.known.clear();
        }
        if let Some(id) = self.known.get(&key) {
            return *id;
        }
        self.next = self.next.checked_add(1).unwrap_or(1);
        self.known.insert(key, self.next);
        self.next
    }
}

#[derive(Clone, Debug)]
struct Object {
    name: String,
    path: OwnedObjectPath,
}

impl Object {
    fn from_ref((name, path): (String, OwnedObjectPath)) -> Option<Self> {
        (!name.is_empty() && path.as_str() != NULL_PATH).then_some(Self { name, path })
    }
}

/// A window as its application describes it.
struct Seen {
    object: Object,
    window: Window,
    pid: Option<u32>,
    /// Its size, as the application counts it.
    size: Option<(i32, i32)>,
}

/// What one call to `read` learns about an object.
struct Read {
    /// With its place inside the window, not on the screen.
    node: Node,
    showing: bool,
    children: Vec<Object>,
    /// Where the places of what is inside it start, when it is not where the
    /// ones of its parent do.
    corner: Option<(i32, i32)>,
}

impl Reader {
    /// Connects to the accessibility bus, whose address the session bus gives.
    pub async fn connect(session: &Connection, limits: &Limits) -> Result<Self, Error> {
        let reply = session
            .call_method(Some(A11Y_BUS), A11Y_PATH, Some(A11Y_BUS), "GetAddress", &())
            .await
            .map_err(|err| Error::Unavailable(err.to_string()))?;
        let address: String = reply.body().deserialize()?;
        let bus = zbus::connection::Builder::address(address.as_str())
            .method_timeout(limits.call_timeout)
            .build()
            .await?;
        Ok(Self {
            bus,
            ids: Arc::default(),
            pids: Arc::default(),
        })
    }

    fn id(&self, object: &Object) -> u32 {
        self.ids.lock().map_or(0, |mut ids| ids.of(object))
    }

    /// The open windows, and the tree of the one in use. With a KWin that tells
    /// its windows to `desktop`, also where everything is on the screen.
    pub async fn snapshot(&self, limits: &Limits, desktop: &Desktop) -> Result<Snapshot, Error> {
        let started = Instant::now();
        let (seen, unresponsive) = self.windows().await?;
        let mut layout = desktop.layout();
        let mut pairs = pairs_of(&seen, layout.as_ref());
        if let Some(late) = &layout
            && disagree(&seen, late, &pairs)
            && desktop.newer_than(late.news, CATCH_UP).await
        {
            layout = desktop.layout();
            pairs = pairs_of(&seen, layout.as_ref());
        }

        let (mut windows, in_use) = put_together(&seen, layout.as_ref(), &pairs);
        // Numbers are given in a fixed order, not in the order replies come.
        for (window, origin) in &mut windows {
            window.id = match origin {
                Origin::Application(index) => self.id(&seen[*index].object),
                Origin::KWin(id) => self.ids.lock().map_or(0, |mut ids| {
                    ids.of_key((String::from("org.kde.KWin"), id.clone()))
                }),
            };
        }
        let mut snapshot = Snapshot {
            windows: windows.into_iter().map(|(window, _)| window).collect(),
            unresponsive,
            ..Snapshot::default()
        };
        if let Some(index) = in_use {
            let (root, nodes, truncated) = self.tree(&seen[index].object, limits, started).await;
            snapshot.active = root;
            snapshot.nodes = nodes;
            snapshot.truncated = truncated;
        }
        if let Some(root) = &mut snapshot.active {
            settle_focus(root);
            // The window may have moved while it was being read, so this asks again.
            let before = in_use
                .and_then(|index| pairs[index])
                .and_then(|index| layout.as_ref()?.windows.get(index));
            let now = desktop.layout();
            let window = before.and_then(|before| {
                now.as_ref()?
                    .windows
                    .iter()
                    .find(|window| window.id == before.id)
            });
            let size = root.rect.map(|rect| (rect.width, rect.height));
            let placement = window
                .zip(size)
                .and_then(|(window, size)| Placement::of(window, size));
            place(root, placement.as_ref());
        }
        snapshot.elapsed_ms = u64::try_from(started.elapsed().as_millis()).unwrap_or(u64::MAX);
        Ok(snapshot)
    }

    /// The top-level windows of every application, and how many applications did
    /// not answer.
    async fn windows(&self) -> Result<(Vec<Seen>, u32), Error> {
        let registry = Object {
            name: REGISTRY.to_string(),
            path: OwnedObjectPath::try_from(ROOT).expect("a valid path"),
        };
        let apps: Vec<(String, OwnedObjectPath)> =
            self.call(&registry, ACCESSIBLE, "GetChildren", &()).await?;
        let mut tasks = JoinSet::new();
        for (index, app) in apps.into_iter().filter_map(Object::from_ref).enumerate() {
            let reader = self.clone();
            tasks.spawn(async move { (index, reader.app_windows(app).await) });
        }
        let mut found = Vec::new();
        let mut unresponsive = 0;
        while let Some(joined) = tasks.join_next().await {
            match joined {
                Ok((index, Some(windows))) => found.push((index, windows)),
                Ok((_, None)) => unresponsive += 1,
                Err(err) => tracing::warn!("reading an application failed: {err}"),
            }
        }
        found.sort_by_key(|(index, _)| *index);
        let windows = found.into_iter().flat_map(|(_, windows)| windows).collect();
        Ok((windows, unresponsive))
    }

    async fn app_windows(&self, app: Object) -> Option<Vec<Seen>> {
        let (name, children, pid) = tokio::join!(
            self.property::<String>(&app, ACCESSIBLE, "Name"),
            self.call::<Vec<(String, OwnedObjectPath)>>(&app, ACCESSIBLE, "GetChildren", &()),
            self.pid(&app.name),
        );
        let children = children.ok()?;
        let app_name = name.unwrap_or_default();
        let mut windows = Vec::new();
        for object in children.into_iter().filter_map(Object::from_ref) {
            let (role, title, states, rect) = tokio::join!(
                self.call::<u32>(&object, ACCESSIBLE, "GetRole", &()),
                self.property::<String>(&object, ACCESSIBLE, "Name"),
                self.call::<Vec<u32>>(&object, ACCESSIBLE, "GetState", &()),
                self.extents(&object, FROM_WINDOW),
            );
            let Ok(role) = role else { continue };
            let states = States::from_words(&states.unwrap_or_default());
            windows.push(Seen {
                object,
                window: Window {
                    app: app_name.clone(),
                    title: title.unwrap_or_default(),
                    role: role_name(role),
                    active: states.has(state::ACTIVE),
                    ..Window::default()
                },
                pid,
                size: rect.map(|rect| (rect.width, rect.height)),
            });
        }
        Some(windows)
    }

    /// The process that owns a name of the bus. A program in Flatpak talks to
    /// the bus through a proxy, and then it is the process of the proxy.
    async fn pid(&self, name: &str) -> Option<u32> {
        if let Some(pid) = self.pids.lock().ok()?.get(name) {
            return Some(*pid);
        }
        let reply = self
            .bus
            .call_method(
                Some("org.freedesktop.DBus"),
                "/org/freedesktop/DBus",
                Some("org.freedesktop.DBus"),
                "GetConnectionUnixProcessID",
                &name,
            )
            .await
            .ok()?;
        let pid = reply.body().deserialize::<u32>().ok()?;
        let mut pids = self.pids.lock().ok()?;
        if pids.len() >= MAX_IDS {
            pids.clear();
        }
        pids.insert(name.to_string(), pid);
        Some(pid)
    }

    /// The rectangle of an object, or nothing if it has none.
    async fn extents(&self, object: &Object, from: u32) -> Option<Rect> {
        let (x, y, width, height): (i32, i32, i32, i32) = self
            .call(object, COMPONENT, "GetExtents", &(from,))
            .await
            .ok()?;
        (width > 0 && height > 0).then_some(Rect {
            x,
            y,
            width,
            height,
        })
    }

    /// Where the inside of `object` starts, for the applications that count the
    /// places there from its corner: the way from the window to it, which only
    /// the places on the screen tell.
    async fn corner(&self, object: &Object, root: &Object) -> Option<(i32, i32)> {
        let (inner, window) = tokio::join!(
            self.extents(object, FROM_SCREEN),
            self.extents(root, FROM_SCREEN),
        );
        let (inner, window) = (inner?, window?);
        Some((inner.x - window.x, inner.y - window.y))
    }

    /// Reads the tree under `root` level by level, within the limits. Returns
    /// the tree, the elements read and whether a limit cut it short.
    async fn tree(
        &self,
        root: &Object,
        limits: &Limits,
        started: Instant,
    ) -> (Option<Node>, u32, bool) {
        // Every element read, with the index of its parent among them, and the
        // object it came from.
        let mut arena: Vec<(Node, Option<usize>)> = Vec::new();
        let mut objects: Vec<Object> = Vec::new();
        // Where the places of what is inside each element start.
        let mut corners: Vec<(i32, i32)> = Vec::new();
        let mut level: Vec<(Object, Option<usize>)> = vec![(root.clone(), None)];
        let mut truncated = false;
        let mut depth = 0;
        let gate = Arc::new(Semaphore::new(IN_FLIGHT));
        while !level.is_empty() {
            if started.elapsed() >= limits.budget {
                truncated = true;
                count_unread(&mut arena, &level);
                break;
            }
            let mut tasks = JoinSet::new();
            for (order, (object, parent)) in level.drain(..).enumerate() {
                let reader = self.clone();
                let limits = limits.clone();
                let gate = gate.clone();
                let root = parent.is_some().then(|| root.clone());
                tasks.spawn(async move {
                    let _permit = gate.acquire_owned().await;
                    let read = reader.read(&object, &limits, root.as_ref()).await;
                    (order, parent, object, read)
                });
            }
            let mut results = Vec::new();
            while let Some(joined) = tasks.join_next().await {
                if let Ok(result) = joined {
                    results.push(result);
                }
            }
            results.sort_by_key(|(order, _, _, _)| *order);
            let mut next = Vec::new();
            for (_, parent, object, read) in results {
                let Some(mut read) = read else { continue };
                // Hidden elements are left out with everything under them.
                if !read.showing && parent.is_some() {
                    continue;
                }
                let index = arena.len();
                let corner = read
                    .corner
                    .unwrap_or_else(|| parent.map_or((0, 0), |parent| corners[parent]));
                if let Some(rect) = &mut read.node.rect {
                    rect.x = rect.x.saturating_add(corner.0);
                    rect.y = rect.y.saturating_add(corner.1);
                }
                corners.push(corner);
                arena.push((read.node, parent));
                objects.push(object);
                let room = limits
                    .max_nodes
                    .saturating_sub(arena.len() as u32 + next.len() as u32);
                let mut unread = 0;
                for (taken, child) in read.children.into_iter().enumerate() {
                    if depth + 1 > limits.max_depth || taken as u32 >= room {
                        unread += 1;
                    } else {
                        next.push((child, Some(index)));
                    }
                }
                if unread > 0 {
                    truncated = true;
                    arena[index].0.unread += unread;
                }
            }
            level = next;
            depth += 1;
        }
        // Numbers in reading order, the same every time for the same screen.
        for ((node, _), object) in arena.iter_mut().zip(&objects) {
            node.id = self.id(object);
        }
        let nodes = arena.len() as u32;
        (assemble(arena), nodes, truncated)
    }

    /// Reads one object of the window `root`, or the window itself when there is
    /// none. `None` if it is gone or does not answer.
    async fn read(&self, object: &Object, limits: &Limits, root: Option<&Object>) -> Option<Read> {
        let (role, name, states, interfaces, count) = tokio::join!(
            self.call::<u32>(object, ACCESSIBLE, "GetRole", &()),
            self.property::<String>(object, ACCESSIBLE, "Name"),
            self.call::<Vec<u32>>(object, ACCESSIBLE, "GetState", &()),
            self.call::<Vec<String>>(object, ACCESSIBLE, "GetInterfaces", &()),
            self.property::<i32>(object, ACCESSIBLE, "ChildCount"),
        );
        let role = role_name(role.ok()?);
        let states = States::from_words(&states.unwrap_or_default());
        let showing = states.has(state::SHOWING);
        let mut node = Node {
            name: name.unwrap_or_default(),
            ..Node::default()
        };
        if !showing && root.is_some() {
            node.role = role;
            return Some(Read {
                node,
                showing,
                children: Vec::new(),
                corner: None,
            });
        }
        let interfaces = interfaces.unwrap_or_default();
        let has = |name: &str| interfaces.iter().any(|i| i == name);
        let password = role == "password_text";
        // What matters in a terminal is its last lines.
        let tail = role == "terminal";
        let count = count.unwrap_or(0);
        let (children, rect, text, value, actions) = tokio::join!(
            self.children(object, count, limits),
            async {
                if has(COMPONENT) {
                    self.extents(object, FROM_WINDOW).await
                } else {
                    None
                }
            },
            async {
                if has(TEXT) && !password {
                    self.text(object, limits.max_text, tail).await
                } else {
                    None
                }
            },
            async {
                if has(VALUE) {
                    self.property::<f64>(object, VALUE, "CurrentValue")
                        .await
                        .ok()
                } else {
                    None
                }
            },
            async {
                if has(ACTION) {
                    self.actions(object).await
                } else {
                    Vec::new()
                }
            },
        );
        let (children, unread) = children;
        node.rect = rect;
        let corner = match (root, rect) {
            (Some(root), Some(rect))
                if WINDOWS_WITHIN.contains(&role.as_str()) && (rect.x, rect.y) == (0, 0) =>
            {
                self.corner(object, root).await
            }
            _ => None,
        };
        // The text of a spin button is its value again: it is said only once.
        let repeats_value =
            |text: &str| value.is_some() && text.trim().parse::<f64>().ok() == value;
        node.text = text.filter(|text| {
            let text = text.trim();
            !text.is_empty() && text != node.name.trim() && !repeats_value(text)
        });
        node.value = value;
        node.actions = actions;
        let interactive = !node.actions.is_empty() || states.has(state::EDITABLE);
        node.states = states.notable(interactive);
        node.role = role;
        node.unread = unread;
        Some(Read {
            node,
            showing,
            children,
            corner,
        })
    }

    /// The children of an object, at most `max_children`, and how many more.
    async fn children(&self, object: &Object, count: i32, limits: &Limits) -> (Vec<Object>, u32) {
        if count <= 0 {
            return (Vec::new(), 0);
        }
        if count > HUGE {
            return (Vec::new(), count as u32);
        }
        let Ok(list) = self
            .call::<Vec<(String, OwnedObjectPath)>>(object, ACCESSIBLE, "GetChildren", &())
            .await
        else {
            return (Vec::new(), 0);
        };
        let mut children: Vec<Object> = list.into_iter().filter_map(Object::from_ref).collect();
        let unread = children.len().saturating_sub(limits.max_children as usize) as u32;
        children.truncate(limits.max_children as usize);
        (children, unread)
    }

    /// The names of the actions of an object. `GetName` gives the names the
    /// toolkit uses inside (`click`, `press`), which do not change with the
    /// language of the desktop; `GetActions` would give translated ones.
    async fn actions(&self, object: &Object) -> Vec<String> {
        let count = self
            .property::<i32>(object, ACTION, "NActions")
            .await
            .unwrap_or(0)
            .clamp(0, MAX_ACTIONS);
        let mut names = Vec::new();
        for index in 0..count {
            if let Ok(name) = self
                .call::<String>(object, ACTION, "GetName", &(index,))
                .await
                && !name.is_empty()
                && name.len() <= MAX_ACTION_NAME
            {
                names.push(name);
            }
        }
        names
    }

    /// The text of an object, cut to `max` characters with an ellipsis: its
    /// beginning, or its end when `tail` is set.
    async fn text(&self, object: &Object, max: u32, tail: bool) -> Option<String> {
        let count = self
            .property::<i32>(object, TEXT, "CharacterCount")
            .await
            .ok()?;
        if count <= 0 {
            return None;
        }
        if tail {
            return self.last_lines(object, count, max).await;
        }
        let end = count.min(i32::try_from(max).unwrap_or(i32::MAX));
        let text: String = self.call(object, TEXT, "GetText", &(0, end)).await.ok()?;
        Some(if end < count {
            format!("{text}…")
        } else {
            text
        })
    }

    /// The last `max` characters of a terminal. It pads its rows with spaces
    /// and keeps blank rows under the prompt, so those go first: what is left
    /// is the end of what it shows. It reads further back while that is not
    /// enough, up to `TAIL_READ` characters.
    async fn last_lines(&self, object: &Object, count: i32, max: u32) -> Option<String> {
        let mut span = i32::try_from(max)
            .unwrap_or(i32::MAX)
            .saturating_mul(16)
            .clamp(1, TAIL_READ);
        loop {
            let start = (count - span).max(0);
            let text: String = self
                .call(object, TEXT, "GetText", &(start, count))
                .await
                .ok()?;
            let rows = trim_rows(&text);
            let wanted = rows.chars().count() >= max as usize;
            if wanted || start == 0 || span >= TAIL_READ {
                return tail_of(&rows, max, start > 0);
            }
            span = span.saturating_mul(4).min(TAIL_READ);
        }
    }

    async fn call<R>(
        &self,
        object: &Object,
        interface: &str,
        method: &str,
        body: &(impl Serialize + DynamicType),
    ) -> zbus::Result<R>
    where
        R: for<'d> DynamicDeserialize<'d>,
    {
        let reply = self
            .bus
            .call_method(
                Some(object.name.as_str()),
                object.path.as_str(),
                Some(interface),
                method,
                body,
            )
            .await?;
        reply.body().deserialize()
    }

    async fn property<T>(&self, object: &Object, interface: &str, name: &str) -> zbus::Result<T>
    where
        T: TryFrom<OwnedVariant, Error = zbus::Error>,
    {
        let value: OwnedVariant = self
            .call(object, PROPERTIES, "Get", &(interface, name))
            .await?;
        T::try_from(value)
    }
}

/// Where a window of the list comes from.
#[derive(Debug, PartialEq)]
enum Origin {
    /// An application told it: its index among the windows seen.
    Application(usize),
    /// Only KWin knows it, by this identifier: its program has no tree.
    KWin(String),
}

/// Which window of KWin each window seen is.
fn pairs_of(seen: &[Seen], layout: Option<&Layout>) -> Vec<Option<usize>> {
    let Some(layout) = layout else {
        return vec![None; seen.len()];
    };
    let said: Vec<Said<'_>> = seen
        .iter()
        .map(|seen| Said {
            pid: seen.pid,
            title: &seen.window.title,
            size: seen.size,
            active: seen.window.active,
        })
        .collect();
    pair(&said, &layout.windows)
}

/// Whether an application says that somebody works in a window that is not the
/// one KWin says: KWin's list may be a few milliseconds late.
fn disagree(seen: &[Seen], layout: &Layout, pairs: &[Option<usize>]) -> bool {
    seen.iter().zip(pairs).any(|(seen, pair)| {
        seen.window.active
            && seen.window.is_for_people()
            && (pair.is_none() || *pair != layout.front)
    })
}

/// The windows to tell, and which of the ones seen is in use. Without KWin, the
/// applications say which one is active. With it, KWin does, and the list is
/// what is on the screen: without the windows that a program keeps hidden, and
/// with the ones of the programs that have no tree.
fn put_together(
    seen: &[Seen],
    layout: Option<&Layout>,
    pairs: &[Option<usize>],
) -> (Vec<(Window, Origin)>, Option<usize>) {
    let front = layout.and_then(|layout| layout.front);
    let in_use = match layout {
        None => seen
            .iter()
            .position(|seen| seen.window.active && seen.window.is_for_people()),
        Some(_) => front.and_then(|front| pairs.iter().position(|pair| *pair == Some(front))),
    };
    let mut windows = Vec::new();
    for (index, seen) in seen.iter().enumerate() {
        let on_screen = pairs[index].and_then(|pair| layout?.windows.get(pair));
        let window = Window {
            active: in_use == Some(index),
            rect: on_screen.and_then(OnScreen::place),
            ..seen.window.clone()
        };
        let known = layout.is_none() || on_screen.is_some_and(OnScreen::is_worth_telling);
        if window.is_for_people() && (window.active || known) {
            windows.push((window, Origin::Application(index)));
        }
    }
    let on_screen = layout.map_or(&[][..], |layout| &layout.windows);
    for (index, window) in on_screen.iter().enumerate() {
        if window.is_for_people() && !pairs.contains(&Some(index)) {
            let told = Window {
                id: 0,
                app: window.app.clone(),
                title: window.title.clone(),
                role: "frame".into(),
                active: front == Some(index),
                rect: window.place(),
            };
            windows.push((told, Origin::KWin(window.id.clone())));
        }
    }
    (windows, in_use)
}

/// Turns the places inside the window into places on the screen, for an element
/// and everything under it.
fn place(node: &mut Node, placement: Option<&Placement>) {
    node.rect = node
        .rect
        .and_then(|rect| placement.and_then(|placement| placement.put(rect)));
    for child in &mut node.children {
        place(child, placement);
    }
}

/// Leaves the focus to the text in use. A button that hands its focus over to a
/// text says it has it too: in Qt, all the ones of KWrite's status bar do.
fn settle_focus(root: &mut Node) {
    fn has(node: &Node, roles: &[&str]) -> bool {
        roles.contains(&node.role.as_str()) && node.states.iter().any(|state| state == "focused")
            || node.children.iter().any(|child| has(child, roles))
    }
    fn take(node: &mut Node, roles: &[&str]) {
        if roles.contains(&node.role.as_str()) {
            node.states.retain(|state| state != "focused");
        }
        for child in &mut node.children {
            take(child, roles);
        }
    }
    if has(root, &TYPED_IN) {
        take(root, &PRESSED);
    }
}

/// Counts the objects left in `level` as unread children of their parents.
fn count_unread(arena: &mut [(Node, Option<usize>)], level: &[(Object, Option<usize>)]) {
    for (_, parent) in level {
        if let Some(parent) = parent {
            arena[*parent].0.unread += 1;
        }
    }
}

/// Builds the tree from the elements read, which come parents first.
fn assemble(arena: Vec<(Node, Option<usize>)>) -> Option<Node> {
    let mut slots: Vec<Option<Node>> = Vec::with_capacity(arena.len());
    let mut parents = Vec::with_capacity(arena.len());
    for (node, parent) in arena {
        slots.push(Some(node));
        parents.push(parent);
    }
    // Children always come after their parent, so folding from the end hands
    // each finished subtree to its parent.
    for index in (1..slots.len()).rev() {
        if let (Some(parent), Some(node)) = (parents[index], slots[index].take())
            && let Some(parent_node) = slots[parent].as_mut()
        {
            parent_node.children.push(node);
        }
    }
    let mut root = slots.into_iter().next().flatten()?;
    reverse_children(&mut root);
    Some(root)
}

/// Text without what a terminal pads it with: spaces at the end of its rows
/// and blank rows at the end.
fn trim_rows(text: &str) -> String {
    let text = text.replace(['\u{2028}', '\u{2029}'], "\n");
    let rows: Vec<&str> = text.lines().map(str::trim_end).collect();
    let used = rows
        .iter()
        .rposition(|row| !row.is_empty())
        .map_or(0, |last| last + 1);
    rows[..used].join("\n")
}

/// The last `max` characters of `rows`, after an ellipsis when something
/// before them is left out; nothing when there is nothing to read.
fn tail_of(rows: &str, max: u32, earlier: bool) -> Option<String> {
    let skip = rows.chars().count().saturating_sub(max as usize);
    let kept: String = rows.chars().skip(skip).collect();
    if kept.trim().is_empty() {
        return None;
    }
    Some(if earlier || skip > 0 {
        format!("…{kept}")
    } else {
        kept
    })
}

/// The fold of `assemble` pushes children last first; this puts them back in order.
fn reverse_children(node: &mut Node) {
    node.children.reverse();
    for child in &mut node.children {
        reverse_children(child);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::kwin::{Area, Kind};

    fn node(role: &str) -> Node {
        Node {
            role: role.into(),
            ..Node::default()
        }
    }

    #[test]
    fn the_tree_keeps_its_order() {
        let arena = vec![
            (node("frame"), None),
            (node("panel"), Some(0)),
            (node("push_button"), Some(0)),
            (node("label"), Some(1)),
            (node("text"), Some(1)),
        ];
        let root = assemble(arena).unwrap();
        let roles: Vec<_> = root.children.iter().map(|n| n.role.as_str()).collect();
        assert_eq!(roles, ["panel", "push_button"]);
        let inner: Vec<_> = root.children[0]
            .children
            .iter()
            .map(|n| n.role.as_str())
            .collect();
        assert_eq!(inner, ["label", "text"]);
        assert!(assemble(Vec::new()).is_none());
    }

    #[test]
    fn the_text_in_use_keeps_the_focus() {
        // KWrite: the buttons of its status bar hand their focus to the text.
        let focused = |role: &str| Node {
            states: vec!["focused".into(), "expanded".into()],
            ..node(role)
        };
        let said = |root: &Node| -> Vec<bool> {
            root.children
                .iter()
                .map(|child| child.states.iter().any(|state| state == "focused"))
                .collect()
        };
        let mut window = node("frame");
        window.children = vec![focused("push_button"), focused("text"), focused("panel")];
        settle_focus(&mut window);
        assert_eq!(said(&window), [false, true, true]);
        assert_eq!(window.children[0].states, ["expanded"]);
        // Without a text in use, a button can have it.
        window.children = vec![focused("push_button"), node("text")];
        settle_focus(&mut window);
        assert_eq!(said(&window), [true, false]);
    }

    #[test]
    fn null_references_are_skipped() {
        let path = |p: &str| OwnedObjectPath::try_from(p).unwrap();
        assert!(Object::from_ref((":1.2".into(), path("/org/a11y/atspi/accessible/3"))).is_some());
        assert!(Object::from_ref((":1.2".into(), path(NULL_PATH))).is_none());
        assert!(Object::from_ref((String::new(), path("/x"))).is_none());
    }

    fn seen(app: &str, title: &str, pid: u32, size: (i32, i32), active: bool) -> Seen {
        Seen {
            object: Object {
                name: format!(":1.{pid}"),
                path: OwnedObjectPath::try_from("/a").unwrap(),
            },
            window: Window {
                app: app.into(),
                title: title.into(),
                role: "frame".into(),
                active,
                ..Window::default()
            },
            pid: Some(pid),
            size: Some(size),
        }
    }

    /// What Plasma has open: its desktop, a panel, Dolphin, a game without a
    /// tree and Uriel's bar on top.
    fn plasma(active: usize) -> Layout {
        let window =
            |id: &str, pid: i64, title: &str, program: &str, kind: Kind, size: (f64, f64)| {
                let area = Area(10.0, 50.0, size.0, size.1);
                OnScreen {
                    id: id.into(),
                    pid,
                    title: title.into(),
                    app: program.into(),
                    program: program.into(),
                    kind,
                    frame: Area(10.0, 14.0, size.0, size.1 + 36.0),
                    client: area,
                    buffer: area,
                    active: false,
                    visible: true,
                }
            };
        let mut windows = vec![
            window("d", 7, "", "plasmashell", Kind::Desktop, (1920.0, 1080.0)),
            window("p", 7, "", "plasmashell", Kind::Panel, (1920.0, 30.0)),
            window(
                "f",
                8,
                "usr — Dolphin",
                "org.kde.dolphin",
                Kind::Window,
                (760.0, 550.0),
            ),
            window("g", 9, "Juego", "juego", Kind::Window, (1280.0, 720.0)),
            window("b", 6, "Uriel", "uriel-bar", Kind::Window, (720.0, 56.0)),
        ];
        windows[active].active = true;
        Layout {
            windows,
            front: Some(if active == 4 { 2 } else { active }),
            news: 1,
        }
    }

    fn plasma_seen() -> Vec<Seen> {
        vec![
            seen("plasmashell", "Escritorio @ QRect", 7, (1920, 1080), false),
            seen("plasmashell", "", 7, (1920, 30), false),
            // The clipboard's window, which is not on the screen.
            seen("plasmashell", "Portapapeles", 7, (300, 400), false),
            seen("dolphin", "usr — Dolphin", 8, (760, 550), false),
            seen("uriel-bar", "Uriel", 6, (720, 56), true),
        ]
    }

    fn told(seen: &[Seen], layout: Option<&Layout>) -> (Vec<String>, Option<usize>) {
        let (windows, in_use) = put_together(seen, layout, &pairs_of(seen, layout));
        let lines = windows
            .iter()
            .map(|(window, _)| {
                let mark = if window.active { "*" } else { "" };
                let rect = window.rect.map(<[i32; 4]>::from);
                format!("{mark}{} {rect:?}", window.title)
            })
            .collect();
        (lines, in_use)
    }

    #[test]
    fn with_kwin_the_list_is_what_is_on_the_screen() {
        let seen = plasma_seen();
        // Uriel's bar is active, but somebody was working in Dolphin.
        let (lines, in_use) = told(&seen, Some(&plasma(4)));
        assert_eq!(
            lines,
            [
                "*usr — Dolphin Some([10, 14, 760, 586])",
                "Juego Some([10, 14, 1280, 756])",
            ]
        );
        assert_eq!(in_use, Some(3));
        // A program without a tree is in use: the list says so, and there is nothing to read.
        let (lines, in_use) = told(&seen, Some(&plasma(3)));
        assert_eq!(lines[1], "*Juego Some([10, 14, 1280, 756])");
        assert_eq!(in_use, None);
        // The desktop only counts when somebody is working in it.
        let (lines, in_use) = told(&seen, Some(&plasma(0)));
        assert_eq!(lines[0], "*Escritorio @ QRect Some([10, 14, 1920, 1116])");
        assert_eq!((lines.len(), in_use), (3, Some(0)));
        // A minimized window is still open, but it has no place.
        let mut layout = plasma(3);
        layout.windows[2].visible = false;
        assert_eq!(told(&seen, Some(&layout)).0[0], "usr — Dolphin None");
    }

    #[test]
    fn without_kwin_the_applications_say_it() {
        let mut seen = plasma_seen();
        seen[3].window.active = true;
        let (lines, in_use) = told(&seen, None);
        assert_eq!(
            lines,
            [
                "Escritorio @ QRect None",
                "Portapapeles None",
                "*usr — Dolphin None"
            ]
        );
        assert_eq!(in_use, Some(3));
    }

    #[test]
    fn a_late_list_is_noticed() {
        let mut seen = plasma_seen();
        let layout = plasma(3);
        let pairs = pairs_of(&seen, Some(&layout));
        // The bar says it is active, as it does while it is open: nothing to wait for.
        assert!(!disagree(&seen, &layout, &pairs));
        seen[3].window.active = true;
        assert!(disagree(&seen, &layout, &pairs));
        let layout = plasma(2);
        assert!(!disagree(&seen, &layout, &pairs_of(&seen, Some(&layout))));
    }

    #[test]
    fn places_go_to_the_screen_all_the_way_down() {
        let mut root = Node {
            rect: Some([0, 0, 760, 550].into()),
            children: vec![Node {
                rect: Some([700, 500, 100, 20].into()),
                children: vec![node("label")],
                ..Node::default()
            }],
            ..Node::default()
        };
        let placement = Placement::of(&plasma(2).windows[2], (760, 550));
        place(&mut root, placement.as_ref());
        assert_eq!(root.rect, Some([10, 50, 760, 550].into()));
        assert_eq!(root.children[0].rect, Some([710, 550, 60, 20].into()));
        assert_eq!(root.children[0].children[0].rect, None);
        place(&mut root, None);
        assert_eq!((root.rect, root.children[0].rect), (None, None));
    }

    #[test]
    fn an_object_keeps_its_number() {
        let object = |name: &str, path: &str| Object {
            name: name.into(),
            path: OwnedObjectPath::try_from(path).unwrap(),
        };
        let mut ids = Ids::default();
        let button = object(":1.2", "/org/a11y/atspi/accessible/7");
        assert_eq!(ids.of(&button), 1);
        assert_eq!(ids.of(&object(":1.2", "/org/a11y/atspi/accessible/8")), 2);
        assert_eq!(ids.of(&button), 1);
        // The same path in another application is another object.
        assert_eq!(ids.of(&object(":1.3", "/org/a11y/atspi/accessible/7")), 3);
    }

    #[test]
    fn terminal_padding_goes_before_the_cut() {
        // Konsole in the CI's VM: 110 columns, the prompt on the second row
        // and blank rows under it.
        let screen = format!(
            "{:<110}\n{:<110}\n{}",
            "$ ls",
            "tester@lucius:~$",
            format!("{:110}\n", "").repeat(24)
        );
        let rows = trim_rows(&screen);
        assert_eq!(rows, "$ ls\ntester@lucius:~$");
        assert_eq!(tail_of(&rows, 400, false).as_deref(), Some(rows.as_str()));
        assert_eq!(
            tail_of(&rows, 16, false).as_deref(),
            Some("…tester@lucius:~$")
        );
        assert_eq!(
            tail_of(&rows, 400, true).as_deref(),
            Some("…$ ls\ntester@lucius:~$")
        );
        assert_eq!(tail_of(&trim_rows(&" \n".repeat(300)), 400, true), None);
        assert_eq!(trim_rows("uno\u{2028}dos  \r\n\n"), "uno\ndos");
    }

    #[test]
    fn unread_objects_are_counted_on_their_parents() {
        let mut arena = vec![(node("frame"), None), (node("list"), Some(0))];
        let object = Object {
            name: ":1.2".into(),
            path: OwnedObjectPath::try_from("/a").unwrap(),
        };
        count_unread(
            &mut arena,
            &[
                (object.clone(), Some(1)),
                (object.clone(), Some(1)),
                (object, Some(0)),
            ],
        );
        assert_eq!(arena[1].0.unread, 2);
        assert_eq!(arena[0].0.unread, 1);
    }
}
