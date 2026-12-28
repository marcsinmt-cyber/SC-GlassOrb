//! The HTTP server for the tablets.
//!
//! | Request | Needs | Answer |
//! |---|---|---|
//! | `GET /`, `GET /assets/…` | nothing | the panel's own files, no data |
//! | `POST /api/pair` | the secret of the QR code or the six digits | the tablet's key as a cookie |
//! | `GET /api/me` | the cookie | whether this tablet is paired |
//! | `GET /api/stream` | the cookie | the state, whenever it changes (server-sent events) |
//! | `POST /api/tap` | the cookie and the permission | what became of the tap |
//!
//! Every request must come from the home network and name this PC by its IP address. A `POST` must
//! come from the panel's own page. So no other web page on the tablet can read or send anything.

use std::convert::Infallible;
use std::net::{Ipv4Addr, SocketAddr};
use std::path::Path;
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

use axum::body::Body;
use axum::extract::{ConnectInfo, DefaultBodyLimit, Request, State};
use axum::http::{header, HeaderMap, HeaderValue, Method, StatusCode};
use axum::middleware::{self, Next};
use axum::response::sse::{Event, Sse};
use axum::response::{IntoResponse, Response};
use axum::routing::{get, post};
use axum::serve::ListenerExt;
use axum::{Json, Router};
use glassorb_hub_core::{ControlId, Link, LinkState, Outcome, PlayerInput, TapResult};
use qrcode::{Color, EcLevel, QrCode};
use serde::{Deserialize, Serialize};
use tokio::net::TcpListener;
use tokio::sync::{mpsc, oneshot, watch};
use tokio::task::JoinHandle;
use tokio_stream::wrappers::ReceiverStream;

use crate::registry::{OfferView, Proof, Registry, TabletView};
use crate::{lock, net};

/// The port the tablets open.
pub const DEFAULT_PORT: u16 = 2950;
const COOKIE: &str = "glassorb";
/// The longest time browsers keep a cookie; every connection renews it.
const COOKIE_SECS: u32 = 400 * 24 * 60 * 60;
/// A sign of life while nothing changes, so that a tablet notices a lost connection.
const PING: Duration = Duration::from_secs(2);
/// How long switching off waits for open connections.
const CLOSE_WAIT: Duration = Duration::from_secs(2);
/// The panel loads nothing from elsewhere and is not shown inside another page.
const SECURITY_POLICY: &str = "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; \
     font-src 'self' data:; media-src 'self' data: blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'";

/// A file of the web UI.
pub struct Asset {
    pub bytes: Vec<u8>,
    pub mime: String,
}

/// What the server needs from the app around it.
pub trait Host: Send + Sync + 'static {
    fn link(&self) -> &Link;
    /// The part of the settings a tablet follows (theme and the like). Nothing private.
    fn panel_settings(&self) -> serde_json::Value;
    /// A file of the web UI, by its path without a leading slash.
    fn asset(&self, path: &str) -> Option<Asset>;
}

/// The tablet connection as the PC shows it.
#[derive(Clone, Debug, PartialEq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct TabletsView {
    pub on: bool,
    /// Address and port the tablets open; `None` while off or without a network.
    pub address: Option<String>,
    /// This PC has several addresses in home networks; the player can take the next one.
    pub more_addresses: bool,
    /// Why the connection does not run although it is on.
    pub error: Option<String>,
    pub offer: Option<QrOffer>,
    pub devices: Vec<TabletView>,
}

/// The open pairing with its QR code: an SVG path in a square of `size` modules.
#[derive(Clone, Debug, PartialEq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct QrOffer {
    pub path: String,
    pub size: usize,
    #[serde(flatten)]
    pub offer: OfferView,
}

struct Running {
    port: u16,
    stop: oneshot::Sender<()>,
    task: JoinHandle<()>,
}

struct Inner {
    host: Arc<dyn Host>,
    port: u16,
    registry: Mutex<Registry>,
    running: Mutex<Option<Running>>,
    error: Mutex<Option<String>>,
    /// The newest state, from [`Tablets::publish`].
    states: watch::Sender<Option<Arc<LinkState>>>,
    /// Counts changes of the tablets and of the settings, so open streams look again.
    changes: watch::Sender<u64>,
}

/// The tablet connection. Cloning gives another handle to the same one.
#[derive(Clone)]
pub struct Tablets(Arc<Inner>);

impl Tablets {
    /// Reads the paired tablets from `file`. Nothing listens until [`start`](Self::start).
    /// `port` 0 takes any free port (tests).
    pub fn new(host: Arc<dyn Host>, file: &Path, port: u16) -> Self {
        Self(Arc::new(Inner {
            host,
            port,
            registry: Mutex::new(Registry::load(file)),
            running: Mutex::new(None),
            error: Mutex::new(None),
            states: watch::Sender::new(None),
            changes: watch::Sender::new(0),
        }))
    }

    /// Starts listening if the connection is switched on. Call it once at the start of the app.
    pub async fn start(&self) {
        if lock(&self.0.registry).is_on() {
            self.listen().await;
        }
    }

    /// Switches the connection on or off and remembers it. Off ends every open connection; the
    /// tablets stay paired.
    pub async fn set_on(&self, on: bool) -> Result<(), String> {
        lock(&self.0.registry).set_on(on)?;
        self.changed();
        if on {
            self.listen().await;
        } else {
            self.stop().await;
        }
        Ok(())
    }

    async fn listen(&self) {
        self.stop().await;
        // All network cards: the player's PC may get another address while the app runs.
        let bound = TcpListener::bind((Ipv4Addr::UNSPECIFIED, self.0.port)).await;
        let started = bound.and_then(|listener| {
            let port = listener.local_addr()?.port();
            let (stop, stopped) = oneshot::channel();
            let service = router(self.clone()).into_make_service_with_connect_info::<SocketAddr>();
            // Every state goes out at once instead of waiting to fill a packet.
            let listener = listener.tap_io(|stream| {
                let _ = stream.set_nodelay(true);
            });
            let serving = axum::serve(listener, service).with_graceful_shutdown(async {
                let _ = stopped.await;
            });
            let task = tokio::spawn(async move {
                let _ = serving.await;
            });
            Ok(Running { port, stop, task })
        });
        let (running, error) = match started {
            Ok(running) => (Some(running), None),
            Err(error) if error.kind() == std::io::ErrorKind::AddrInUse => {
                (None, Some(format!("Port {} is used by another program.", self.0.port)))
            }
            Err(error) => (None, Some(format!("Tablets cannot connect: {error}."))),
        };
        *lock(&self.0.running) = running;
        *lock(&self.0.error) = error;
    }

    /// Stops listening without changing the setting.
    pub async fn stop(&self) {
        *lock(&self.0.error) = None;
        let Some(mut running) = lock(&self.0.running).take() else {
            return;
        };
        let _ = running.stop.send(());
        self.changed();
        if tokio::time::timeout(CLOSE_WAIT, &mut running.task).await.is_err() {
            running.task.abort();
        }
    }

    /// The port in use, while listening.
    pub fn port(&self) -> Option<u16> {
        lock(&self.0.running).as_ref().map(|running| running.port)
    }

    /// Hands a new state to the connected tablets.
    pub fn publish(&self, state: &LinkState) {
        if self.0.states.receiver_count() > 0 {
            self.0.states.send_replace(Some(Arc::new(state.clone())));
        }
    }

    /// Call this after the settings changed: the tablets follow them.
    pub fn settings_changed(&self) {
        self.changed();
    }

    fn changed(&self) {
        self.0.changes.send_modify(|count| *count = count.wrapping_add(1));
    }

    // ------------------------------------------------------------ for the PC's screen

    pub fn view(&self) -> TabletsView {
        let registry = lock(&self.0.registry);
        let addresses = net::addresses();
        let address = self.port().and_then(|port| Some((chosen(registry.address(), &addresses)?, port)));
        let offer = address.zip(registry.offer(Instant::now())).and_then(|((ip, port), offer)| {
            let (path, size) = qr_path(&format!("http://{ip}:{port}/#{}", offer.secret))?;
            Some(QrOffer { path, size, offer })
        });
        TabletsView {
            on: registry.is_on(),
            address: address.map(|(ip, port)| format!("{ip}:{port}")),
            more_addresses: addresses.len() > 1,
            error: lock(&self.0.error).clone(),
            offer,
            devices: registry.tablets(),
        }
    }

    /// Opens a pairing for one tablet: a new QR code and a new code.
    pub fn open_offer(&self) {
        lock(&self.0.registry).open_offer(Instant::now());
    }

    /// The six digits of the open pairing.
    pub fn offer_code(&self) -> Option<String> {
        lock(&self.0.registry).offer(Instant::now()).map(|offer| offer.code)
    }

    pub fn close_offer(&self) {
        lock(&self.0.registry).close_offer();
    }

    /// Takes the next address of this PC for the QR code.
    pub fn next_address(&self) -> Result<(), String> {
        let addresses = net::addresses();
        let mut registry = lock(&self.0.registry);
        let Some(current) = chosen(registry.address(), &addresses) else {
            return Err("This PC is not in a home network.".to_owned());
        };
        let index = addresses.iter().position(|ip| *ip == current).unwrap_or(0);
        registry.set_address(addresses[(index + 1) % addresses.len()])
    }

    pub fn set_controls(&self, id: &str, controls: bool) -> Result<(), String> {
        lock(&self.0.registry).set_controls(id, controls)?;
        self.changed();
        Ok(())
    }

    /// Ends the pairing of a tablet and its open connection.
    pub fn remove(&self, id: &str) -> Result<(), String> {
        lock(&self.0.registry).remove(id)?;
        self.changed();
        Ok(())
    }

    // ------------------------------------------------------------ for the requests

    /// The tablet that sent a request, by its cookie.
    fn tablet(&self, headers: &HeaderMap) -> Option<TabletView> {
        let (id, key) = cookie(headers)?;
        lock(&self.0.registry).check(id, key)
    }

    /// Sends the state to one tablet until it leaves, is removed or the connection is switched off.
    async fn feed(self, id: String, out: mpsc::Sender<Result<Event, Infallible>>) {
        let _open = OpenStream::new(&self, &id);
        let mut states = self.0.states.subscribe();
        let mut changes = self.0.changes.subscribe();
        let mut ping = tokio::time::interval(PING);
        let mut state = Some(Arc::new(self.0.host.link().state()));
        let mut settings = String::new();
        loop {
            // Looked up again before everything that is sent: a removed tablet gets nothing more.
            let tablet = {
                let registry = lock(&self.0.registry);
                if !registry.is_on() || self.port().is_none() {
                    return;
                }
                registry.tablet(&id)
            };
            let Some(tablet) = tablet else {
                let _ = out.send(Ok(signal("removed"))).await;
                return;
            };
            let now = serde_json::json!({
                "name": tablet.name,
                "controls": tablet.controls,
                "panel": self.0.host.panel_settings(),
            })
            .to_string();
            if now != settings {
                settings = now;
                // A changed permission also changes which tiles can be tapped.
                state.get_or_insert_with(|| Arc::new(self.0.host.link().state()));
                if out.send(Ok(Event::default().event("settings").data(&settings))).await.is_err() {
                    return;
                }
            }
            if let Some(state) = state.take() {
                if out.send(Ok(Event::default().event("state").data(state_for(&tablet, &state)))).await.is_err() {
                    return;
                }
            }
            tokio::select! {
                () = out.closed() => return,
                // Only the newest state counts: a slow tablet skips the ones between.
                Ok(()) = states.changed() => state = states.borrow_and_update().clone(),
                Ok(()) = changes.changed() => {}
                _ = ping.tick() => {
                    if out.send(Ok(signal("ping"))).await.is_err() {
                        return;
                    }
                }
            }
        }
    }
}

/// An event that only says something by its name. Browsers drop events without any data.
fn signal(name: &str) -> Event {
    Event::default().event(name).data("-")
}

/// Counts the open stream of a tablet as long as it exists.
struct OpenStream<'a> {
    tablets: &'a Tablets,
    id: &'a str,
}

impl<'a> OpenStream<'a> {
    fn new(tablets: &'a Tablets, id: &'a str) -> Self {
        lock(&tablets.0.registry).stream_opened(id);
        Self { tablets, id }
    }
}

impl Drop for OpenStream<'_> {
    fn drop(&mut self) {
        lock(&self.tablets.0.registry).stream_closed(self.id);
    }
}

/// The state as this tablet may use it: one that only displays has nothing to tap.
fn state_for(tablet: &TabletView, state: &LinkState) -> String {
    let text = if tablet.controls {
        serde_json::to_string(state)
    } else {
        let mut state = state.clone();
        state.actions.status = "off";
        state.actions.tappable.clear();
        serde_json::to_string(&state)
    };
    text.unwrap_or_default()
}

fn chosen(wanted: Option<Ipv4Addr>, addresses: &[Ipv4Addr]) -> Option<Ipv4Addr> {
    wanted.filter(|ip| addresses.contains(ip)).or_else(|| addresses.first().copied())
}

/// The QR code as an SVG path, one flat rectangle per run of dark modules.
fn qr_path(text: &str) -> Option<(String, usize)> {
    let code = QrCode::with_error_correction_level(text, EcLevel::M).ok()?;
    let size = code.width();
    let mut path = String::new();
    for (y, row) in code.to_colors().chunks(size).enumerate() {
        let mut x = 0;
        for run in row.chunk_by(|a, b| a == b) {
            if run[0] == Color::Dark {
                path.push_str(&format!("M{x} {y}h{}v1h-{}z", run.len(), run.len()));
            }
            x += run.len();
        }
    }
    Some((path, size))
}

// ---------------------------------------------------------------- requests

fn router(tablets: Tablets) -> Router {
    Router::new()
        .route("/", get(|state: State<Tablets>| async move { asset(&state, "index.html") }))
        .route(
            "/assets/{*path}",
            get(|state: State<Tablets>, axum::extract::Path(path): axum::extract::Path<String>| async move {
                asset(&state, &format!("assets/{path}"))
            }),
        )
        .route("/api/pair", post(pair))
        .route("/api/me", get(me))
        .route("/api/stream", get(stream))
        .route("/api/tap", post(tap))
        .route("/api/dismiss", post(dismiss))
        .layer(DefaultBodyLimit::max(1024))
        .layer(middleware::from_fn(guard))
        .with_state(tablets)
}

/// Lets in only requests from the home network, addressed to this PC by its IP address (another
/// web page cannot point its own name at the PC), and a `POST` only from the panel's own page.
async fn guard(ConnectInfo(peer): ConnectInfo<SocketAddr>, request: Request, next: Next) -> Response {
    let headers = request.headers();
    let text = |name| headers.get(name).and_then(|value: &HeaderValue| value.to_str().ok());
    let host = text(header::HOST).filter(|host| host.parse::<SocketAddr>().is_ok());
    let same_page = || {
        text(header::ORIGIN).and_then(|origin| origin.strip_prefix("http://")).is_some_and(|from| Some(from) == host)
    };
    if !net::is_home(peer.ip()) || host.is_none() || (request.method() == Method::POST && !same_page()) {
        return StatusCode::FORBIDDEN.into_response();
    }
    let mut response = next.run(request).await;
    let headers = response.headers_mut();
    headers.insert(header::CONTENT_SECURITY_POLICY, HeaderValue::from_static(SECURITY_POLICY));
    headers.insert(header::REFERRER_POLICY, HeaderValue::from_static("no-referrer"));
    headers.insert(header::X_CONTENT_TYPE_OPTIONS, HeaderValue::from_static("nosniff"));
    headers.entry(header::CACHE_CONTROL).or_insert(HeaderValue::from_static("no-store"));
    response
}

fn asset(tablets: &Tablets, path: &str) -> Response {
    let Some(asset) = tablets.0.host.asset(path) else {
        return StatusCode::NOT_FOUND.into_response();
    };
    let mut response = Response::new(Body::from(asset.bytes));
    if let Ok(mime) = HeaderValue::from_str(&asset.mime) {
        response.headers_mut().insert(header::CONTENT_TYPE, mime);
    }
    if path.starts_with("assets/") {
        // The build puts a hash into these names, so a new version has new names.
        let forever = HeaderValue::from_static("public, max-age=31536000, immutable");
        response.headers_mut().insert(header::CACHE_CONTROL, forever);
    }
    response
}

#[derive(Deserialize)]
struct PairRequest {
    secret: Option<String>,
    code: Option<String>,
    #[serde(default)]
    name: String,
}

async fn pair(State(tablets): State<Tablets>, headers: HeaderMap, Json(asked): Json<PairRequest>) -> Response {
    let proof = match (&asked.secret, &asked.code) {
        (Some(secret), None) => Proof::Secret(secret),
        (None, Some(code)) => Proof::Code(code),
        _ => return StatusCode::BAD_REQUEST.into_response(),
    };
    let known = tablets.tablet(&headers).map(|tablet| tablet.id);
    let paired = lock(&tablets.0.registry).redeem(proof, &asked.name, known.as_deref(), Instant::now());
    match paired {
        Ok((tablet, key)) => {
            tablets.changed();
            ([(header::SET_COOKIE, set_cookie(&tablet.id, &key))], Json(tablet)).into_response()
        }
        Err(error) => (StatusCode::FORBIDDEN, Json(serde_json::json!({ "error": error }))).into_response(),
    }
}

/// A page cannot see why its stream was refused, so it asks here.
async fn me(State(tablets): State<Tablets>, headers: HeaderMap) -> Response {
    tablets.tablet(&headers).map_or_else(|| StatusCode::UNAUTHORIZED.into_response(), |tablet| Json(tablet).into_response())
}

async fn stream(State(tablets): State<Tablets>, headers: HeaderMap) -> Response {
    let (Some(tablet), Some((id, key))) = (tablets.tablet(&headers), cookie(&headers)) else {
        return StatusCode::UNAUTHORIZED.into_response();
    };
    let renewed = set_cookie(id, key);
    let (out, events) = mpsc::channel(1);
    tokio::spawn(tablets.feed(tablet.id, out));
    ([(header::SET_COOKIE, renewed)], Sse::new(ReceiverStream::new(events))).into_response()
}

#[derive(Deserialize)]
struct TapRequest {
    control: ControlId,
    #[serde(default)]
    confirmed: bool,
}

/// One tap on a tablet: the same way as a tap on the panel, at most one action.
async fn tap(State(tablets): State<Tablets>, headers: HeaderMap, Json(tap): Json<TapRequest>) -> Response {
    let Some(tablet) = tablets.tablet(&headers) else {
        return StatusCode::UNAUTHORIZED.into_response();
    };
    if !tablet.controls {
        let message = "this tablet only displays".to_owned();
        return Json(TapResult { control: tap.control, outcome: Outcome::Off, requested: false, message }).into_response();
    }
    let input = if tap.confirmed { PlayerInput::ConfirmedHold } else { PlayerInput::Tap };
    Json(tablets.0.host.link().tap(tap.control, input).await).into_response()
}

#[derive(Deserialize)]
struct DismissRequest {
    id: String,
}

/// Closes an alert on every panel. Sends nothing to the game, so a tablet for display only may too.
async fn dismiss(State(tablets): State<Tablets>, headers: HeaderMap, Json(alert): Json<DismissRequest>) -> StatusCode {
    if tablets.tablet(&headers).is_none() {
        return StatusCode::UNAUTHORIZED;
    }
    tablets.0.host.link().dismiss_alert(&alert.id);
    StatusCode::NO_CONTENT
}

/// Id and key of the tablet. A cookie, because iPadOS copies cookies to a page that is added to
/// the home screen, but not the page's other storage.
fn cookie(headers: &HeaderMap) -> Option<(&str, &str)> {
    headers
        .get_all(header::COOKIE)
        .iter()
        .filter_map(|value| value.to_str().ok())
        .flat_map(|value| value.split(';'))
        .find_map(|pair| pair.trim().strip_prefix(COOKIE)?.strip_prefix('=')?.split_once('.'))
}

fn set_cookie(id: &str, key: &str) -> String {
    format!("{COOKIE}={id}.{key}; Path=/; Max-Age={COOKIE_SECS}; HttpOnly; SameSite=Strict")
}
