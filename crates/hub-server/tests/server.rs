//! Tests of the tablet server over real connections, with the SDK mock server as the game.
//!
//! The licence guard (Star Citizen Developer Terms, section 4) also holds here: one tap on a
//! tablet sends exactly one action, and pairing, connecting and watching send none.

use std::net::Ipv4Addr;
use std::path::PathBuf;
use std::sync::Arc;
use std::time::{Duration, Instant};

use glassorb_hub_core::{actions, demo, Link, Source};
use glassorb_hub_server::{Asset, Host, Tablets};
use sc_telemetry_mock::MockServer;
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::TcpStream;

const WAIT: Duration = Duration::from_secs(15);
/// Long enough for a wrongly repeated request to arrive (answers take a few milliseconds).
const SETTLE: Duration = Duration::from_millis(400);
const PASSPHRASE: &str = "test-passphrase";

struct TestHost(Link);

impl Host for TestHost {
    fn link(&self) -> &Link {
        &self.0
    }
    fn panel_settings(&self) -> serde_json::Value {
        serde_json::json!({ "theme": "auto" })
    }
    fn asset(&self, path: &str) -> Option<Asset> {
        (path == "index.html").then(|| Asset { bytes: b"<!doctype html>".to_vec(), mime: "text/html".to_owned() })
    }
}

/// The game, the app's side and a file for the paired tablets, for one test.
struct Setup {
    mock: MockServer,
    host: Arc<TestHost>,
    tablets: Tablets,
    port: u16,
    file: PathBuf,
}

impl Setup {
    async fn new(name: &str) -> Self {
        let frame = demo::flight().swap_remove((12.0 / demo::INTERVAL.as_secs_f32()) as usize);
        let mock = MockServer::builder()
            .frames(vec![frame; 50])
            .interval(Duration::from_millis(10))
            .passphrase(PASSPHRASE)
            .actions(actions::sendable_actions())
            .start()
            .await;
        let link = Link::new();
        link.set_sending(true);
        let port = mock.addr().port();
        link.start(Source::Game { port, passphrase: PASSPHRASE.to_owned() }).await.expect("connect starts");
        let deadline = Instant::now() + WAIT;
        while link.state().actions.tappable.is_empty() {
            assert!(Instant::now() < deadline, "never tappable");
            tokio::time::sleep(Duration::from_millis(10)).await;
        }
        let file = std::env::temp_dir().join(format!("glassorb-{name}-{}.json", std::process::id()));
        let _ = std::fs::remove_file(&file);
        let host = Arc::new(TestHost(link));
        let tablets = Tablets::new(host.clone(), &file, 0);
        tablets.set_on(true).await.unwrap();
        let port = tablets.port().expect("listening");
        Self { mock, host, tablets, port, file }
    }

    fn host_name(&self) -> String {
        format!("127.0.0.1:{}", self.port)
    }

    /// Sends one request as the panel's own page would and returns the whole answer.
    async fn ask(&self, method: &str, path: &str, cookie: &str, body: &str) -> String {
        let host = self.host_name();
        self.ask_as(method, path, &host, &format!("http://{host}"), cookie, body).await
    }

    async fn ask_as(&self, method: &str, path: &str, host: &str, origin: &str, cookie: &str, body: &str) -> String {
        let mut stream = TcpStream::connect((Ipv4Addr::LOCALHOST, self.port)).await.unwrap();
        stream.write_all(request(method, path, host, origin, cookie, body).as_bytes()).await.unwrap();
        let mut answer = String::new();
        stream.read_to_string(&mut answer).await.unwrap();
        answer
    }

    /// Pairs a tablet with the six digits and returns its cookie.
    async fn pair(&self) -> String {
        self.tablets.open_offer();
        let code = self.offer_code();
        let answer = self.ask("POST", "/api/pair", "", &format!(r#"{{"code":"{code}","name":"iPad"}}"#)).await;
        assert!(answer.starts_with("HTTP/1.1 200"), "{answer}");
        cookie(&answer)
    }

    fn offer_code(&self) -> String {
        // The QR code needs a home network, which a build machine may not have; the registry's
        // own file and tests cover the secret. The code is read from the same offer.
        self.tablets.offer_code().expect("an offer is open")
    }

    /// Opens the stream and reads until `needle` arrives.
    async fn stream(&self, cookie: &str) -> TcpStream {
        let mut stream = TcpStream::connect((Ipv4Addr::LOCALHOST, self.port)).await.unwrap();
        let host = self.host_name();
        stream.write_all(request("GET", "/api/stream", &host, "", cookie, "").as_bytes()).await.unwrap();
        stream
    }

    async fn sent(&self) -> Vec<String> {
        tokio::time::sleep(SETTLE).await;
        self.mock.counters().trigger_calls
    }

    async fn end(self) {
        self.tablets.stop().await;
        self.host.link().stop().await;
        let _ = std::fs::remove_file(self.file);
    }
}

fn request(method: &str, path: &str, host: &str, origin: &str, cookie: &str, body: &str) -> String {
    let mut text = format!("{method} {path} HTTP/1.1\r\nHost: {host}\r\nConnection: close\r\n");
    for (name, value) in [("Origin", origin), ("Cookie", cookie)] {
        if !value.is_empty() {
            text += &format!("{name}: {value}\r\n");
        }
    }
    if !body.is_empty() {
        text += &format!("Content-Type: application/json\r\nContent-Length: {}\r\n", body.len());
    }
    text + "\r\n" + body
}

fn cookie(answer: &str) -> String {
    let line = answer.lines().find_map(|line| line.strip_prefix("set-cookie: ")).expect("a cookie");
    assert!(line.contains("HttpOnly") && line.contains("SameSite=Strict"), "{line}");
    line.split(';').next().unwrap().to_owned()
}

/// Reads from the stream until `needle` arrives, and returns everything read.
async fn read_until(stream: &mut TcpStream, needle: &str) -> String {
    let mut text = String::new();
    let mut part = [0; 16 * 1024];
    while !text.contains(needle) {
        let read = tokio::time::timeout(WAIT, stream.read(&mut part)).await.expect("in time").unwrap();
        assert!(read > 0, "the stream ended before {needle:?}: {text}");
        text.push_str(&String::from_utf8_lossy(&part[..read]));
    }
    text
}

async fn wait_until(what: &str, ready: impl Fn() -> bool) {
    let deadline = Instant::now() + WAIT;
    while !ready() {
        assert!(Instant::now() < deadline, "never: {what}");
        tokio::time::sleep(Duration::from_millis(10)).await;
    }
}

#[tokio::test]
async fn one_tap_on_a_paired_tablet_sends_exactly_one_action() {
    let setup = Setup::new("tap").await;
    let cookie = setup.pair().await;
    assert!(setup.ask("GET", "/api/me", &cookie, "").await.contains(r#""name":"iPad""#));
    let mut stream = setup.stream(&cookie).await;
    read_until(&mut stream, "event: state").await;
    assert!(setup.sent().await.is_empty(), "pairing and watching send nothing");

    let answer = setup.ask("POST", "/api/tap", &cookie, r#"{"control":"gear"}"#).await;
    assert!(answer.contains(r#""outcome":"sent""#), "{answer}");
    assert_eq!(setup.sent().await, ["v_toggle_landing_system"]);

    // An action that cannot be taken back needs the held tile, as on the panel.
    let answer = setup.ask("POST", "/api/tap", &cookie, r#"{"control":"jettison"}"#).await;
    assert!(answer.contains(r#""requested":false"#), "{answer}");
    assert_eq!(setup.sent().await.len(), 1);
    setup.end().await;
}

#[tokio::test]
async fn without_a_key_there_is_no_data_and_no_action() {
    let setup = Setup::new("nokey").await;
    assert!(setup.ask("GET", "/", "", "").await.starts_with("HTTP/1.1 200"), "the page itself is open");
    for cookie in ["", "glassorb=abc.def", "glassorb=nonsense"] {
        assert!(setup.ask("GET", "/api/me", cookie, "").await.starts_with("HTTP/1.1 401"), "{cookie}");
        assert!(setup.ask("GET", "/api/stream", cookie, "").await.starts_with("HTTP/1.1 401"), "{cookie}");
        assert!(setup.ask("POST", "/api/tap", cookie, r#"{"control":"gear"}"#).await.starts_with("HTTP/1.1 401"), "{cookie}");
        assert!(setup.ask("POST", "/api/dismiss", cookie, r#"{"id":"hull"}"#).await.starts_with("HTTP/1.1 401"), "{cookie}");
    }
    assert!(setup.ask("POST", "/api/pair", "", r#"{"code":"000000"}"#).await.contains("expired"), "no pairing is open");
    assert!(setup.sent().await.is_empty());
    setup.end().await;
}

#[tokio::test]
async fn another_web_page_cannot_send_or_read() {
    let setup = Setup::new("origin").await;
    let cookie = setup.pair().await;
    let (host, tap) = (setup.host_name(), r#"{"control":"gear"}"#);
    for (host, origin) in [
        (host.as_str(), "http://example.com"),
        (host.as_str(), ""),
        (host.as_str(), "null"),
        // A name that points at this PC (DNS rebinding).
        ("example.com:2950", "http://example.com:2950"),
        ("example.com", "http://example.com"),
    ] {
        let answer = setup.ask_as("POST", "/api/tap", host, origin, &cookie, tap).await;
        assert!(answer.starts_with("HTTP/1.1 403"), "{host} {origin}: {answer}");
    }
    let answer = setup.ask_as("GET", "/api/stream", "example.com:2950", "", &cookie, "").await;
    assert!(answer.starts_with("HTTP/1.1 403"), "{answer}");
    assert!(setup.sent().await.is_empty());
    setup.end().await;
}

#[tokio::test]
async fn a_tablet_for_display_only_cannot_tap() {
    let setup = Setup::new("display").await;
    let cookie = setup.pair().await;
    let mut stream = setup.stream(&cookie).await;
    let text = read_until(&mut stream, "event: state").await;
    assert!(text.contains(r#""controls":true"#), "{text}");

    let id = setup.tablets.view().devices[0].id.clone();
    setup.tablets.set_controls(&id, false).unwrap();
    // The open connection learns it at once, and nothing is offered to tap any more.
    let text = read_until(&mut stream, r#""tappable":[]"#).await;
    assert!(text.contains(r#""controls":false"#), "{text}");
    let answer = setup.ask("POST", "/api/tap", &cookie, r#"{"control":"gear"}"#).await;
    assert!(answer.contains(r#""outcome":"off""#), "{answer}");
    let answer = setup.ask("POST", "/api/dismiss", &cookie, r#"{"id":"hull"}"#).await;
    assert!(answer.starts_with("HTTP/1.1 204"), "closing an alert is no action: {answer}");
    assert!(setup.sent().await.is_empty());
    setup.end().await;
}

#[tokio::test]
async fn a_removed_tablet_is_disconnected_at_once() {
    let setup = Setup::new("remove").await;
    let cookie = setup.pair().await;
    let mut stream = setup.stream(&cookie).await;
    read_until(&mut stream, "event: state").await;
    assert!(setup.tablets.view().devices[0].connected);

    let id = setup.tablets.view().devices[0].id.clone();
    setup.tablets.remove(&id).unwrap();
    read_until(&mut stream, "event: removed\ndata: ").await;
    assert!(setup.ask("GET", "/api/stream", &cookie, "").await.starts_with("HTTP/1.1 401"));
    assert!(setup.ask("POST", "/api/tap", &cookie, r#"{"control":"gear"}"#).await.starts_with("HTTP/1.1 401"));
    setup.end().await;
}

#[tokio::test]
async fn the_state_follows_and_switching_off_ends_everything() {
    let setup = Setup::new("off").await;
    let cookie = setup.pair().await;
    let mut stream = setup.stream(&cookie).await;
    read_until(&mut stream, "event: state").await;
    // Without any news the tablet still hears from the PC. Browsers drop events without data.
    read_until(&mut stream, "event: ping\ndata: ").await;
    let mut state = setup.host.link().state();
    state.conn.detail = "a new state".to_owned();
    setup.tablets.publish(&state);
    read_until(&mut stream, "a new state").await;

    let started = Instant::now();
    setup.tablets.set_on(false).await.unwrap();
    assert!(started.elapsed() < Duration::from_secs(1), "an open stream does not hold it up");
    assert!(TcpStream::connect((Ipv4Addr::LOCALHOST, setup.port)).await.is_err(), "nothing listens");
    wait_until("the tablet counts as not connected", || !setup.tablets.view().devices[0].connected).await;

    // On again: the tablet is still paired and gets a longer life for its cookie.
    setup.tablets.set_on(true).await.unwrap();
    let setup = Setup { port: setup.tablets.port().unwrap(), ..setup };
    let mut stream = setup.stream(&cookie).await;
    let text = read_until(&mut stream, "event: state").await;
    assert!(text.contains("set-cookie: glassorb="), "{text}");
    setup.end().await;
}
