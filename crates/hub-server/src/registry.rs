//! The paired tablets and the pairing that is open now.
//!
//! A tablet proves itself with a long random key. The PC stores only the key's hash, so the file
//! on disk opens nothing. Pairing needs the secret of the QR code or, without a camera, a code of
//! six digits; both belong to one offer that ends after two minutes, five wrong tries or its use.

use std::fmt::Write as _;
use std::net::Ipv4Addr;
use std::path::{Path, PathBuf};
use std::time::{Duration, Instant};

use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};

/// How long a QR code and its code stay valid.
pub const OFFER_TIME: Duration = Duration::from_secs(120);
/// Wrong tries after which an offer ends. A six-digit code is guessed with 5 : 1,000,000.
const OFFER_TRIES: u32 = 5;
/// The longest name of a tablet, in characters.
const NAME_CHARS: usize = 24;
/// Letters and digits of the QR code's secret; without the ones that look alike.
const SECRET_ALPHABET: &[u8; 32] = b"23456789ABCDEFGHJKLMNPQRSTUVWXYZ";
const SECRET_CHARS: usize = 16;

/// A paired tablet as it is stored.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct Stored {
    id: String,
    name: String,
    key_hash: String,
    /// May send actions; otherwise it only displays.
    controls: bool,
}

/// The file `tablets.json`. It holds no key and no passphrase.
#[derive(Clone, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", default)]
struct File {
    on: bool,
    /// The address the player chose for the QR code; `None`: the one of the usual route.
    address: Option<Ipv4Addr>,
    tablets: Vec<Stored>,
}

struct Offer {
    secret: String,
    code: String,
    opened: Instant,
    tries: u32,
}

/// What a tablet sends to pair.
#[derive(Clone, Copy, Debug)]
pub enum Proof<'a> {
    /// The secret of the QR code.
    Secret(&'a str),
    /// The six digits, typed by the player.
    Code(&'a str),
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub enum PairError {
    /// No pairing is open: the time is up, the code was used, or there were too many wrong tries.
    Expired,
    /// The code is wrong; another try is possible.
    Wrong,
    /// The PC could not store the tablet.
    Failed,
}

/// The open pairing, for the PC's screen.
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct OfferView {
    #[serde(skip)]
    pub secret: String,
    pub code: String,
    pub seconds_left: u64,
}

/// A paired tablet, for the PC's screen and for the tablet itself.
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct TabletView {
    pub id: String,
    pub name: String,
    pub connected: bool,
    pub controls: bool,
}

pub struct Registry {
    path: PathBuf,
    file: File,
    offer: Option<Offer>,
    /// The id of the tablet of every open stream.
    streams: Vec<String>,
}

impl Registry {
    /// Reads the file. A missing or unreadable file means: off, and no tablet is paired.
    pub fn load(path: &Path) -> Self {
        let file = std::fs::read_to_string(path)
            .ok()
            .and_then(|text| serde_json::from_str(&text).ok())
            .unwrap_or_default();
        Self { path: path.to_owned(), file, offer: None, streams: Vec::new() }
    }

    /// Stores `file` and uses it from then on. If it cannot be stored, nothing changes.
    fn replace(&mut self, file: File) -> Result<(), String> {
        if let Some(dir) = self.path.parent() {
            std::fs::create_dir_all(dir).map_err(|e| format!("{} cannot be created: {e}", dir.display()))?;
        }
        let text = serde_json::to_string_pretty(&file).map_err(|e| e.to_string())?;
        std::fs::write(&self.path, text).map_err(|e| format!("{} cannot be written: {e}", self.path.display()))?;
        self.file = file;
        Ok(())
    }

    pub fn is_on(&self) -> bool {
        self.file.on
    }

    pub fn set_on(&mut self, on: bool) -> Result<(), String> {
        self.offer = None;
        self.replace(File { on, ..self.file.clone() })
    }

    pub fn address(&self) -> Option<Ipv4Addr> {
        self.file.address
    }

    pub fn set_address(&mut self, address: Ipv4Addr) -> Result<(), String> {
        self.replace(File { address: Some(address), ..self.file.clone() })
    }

    // ------------------------------------------------------------ pairing

    /// Opens a new pairing; an older one ends.
    pub fn open_offer(&mut self, now: Instant) {
        let secret = random_bytes::<SECRET_CHARS>()
            .map(|byte| char::from(SECRET_ALPHABET[usize::from(byte) % SECRET_ALPHABET.len()]))
            .iter()
            .collect();
        let code = format!("{:06}", u64::from_le_bytes(random_bytes()) % 1_000_000);
        self.offer = Some(Offer { secret, code, opened: now, tries: 0 });
    }

    pub fn close_offer(&mut self) {
        self.offer = None;
    }

    pub fn offer(&self, now: Instant) -> Option<OfferView> {
        let offer = self.offer.as_ref()?;
        let left = OFFER_TIME.checked_sub(now.saturating_duration_since(offer.opened))?;
        Some(OfferView { secret: offer.secret.clone(), code: offer.code.clone(), seconds_left: left.as_secs() })
    }

    /// Pairs a tablet and returns its id and its key, which exists only in this answer. `known` is
    /// the tablet that asks, if it is already paired: it gets a new key instead of a second entry.
    pub fn redeem(
        &mut self,
        proof: Proof<'_>,
        name: &str,
        known: Option<&str>,
        now: Instant,
    ) -> Result<(TabletView, String), PairError> {
        if self.offer(now).is_none() {
            self.offer = None;
            return Err(PairError::Expired);
        }
        let offer = self.offer.as_mut().ok_or(PairError::Expired)?;
        let right = match proof {
            Proof::Secret(secret) => same(secret, &offer.secret),
            Proof::Code(code) => same(code, &offer.code),
        };
        if !right {
            offer.tries += 1;
            if offer.tries >= OFFER_TRIES {
                self.offer = None;
                return Err(PairError::Expired);
            }
            return Err(PairError::Wrong);
        }

        let key = hex(&random_bytes::<32>());
        let mut file = self.file.clone();
        let index = match file.tablets.iter().position(|tablet| Some(tablet.id.as_str()) == known) {
            Some(index) => {
                file.tablets[index].key_hash = hash(&key);
                index
            }
            None => {
                file.tablets.push(Stored {
                    id: hex(&random_bytes::<8>()),
                    name: free_name(name, &file.tablets),
                    key_hash: hash(&key),
                    controls: true,
                });
                file.tablets.len() - 1
            }
        };
        let id = file.tablets[index].id.clone();
        self.replace(file).map_err(|_| PairError::Failed)?;
        self.offer = None;
        let tablet = self.tablet(&id).ok_or(PairError::Failed)?;
        Ok((tablet, key))
    }

    // ------------------------------------------------------------ paired tablets

    /// The tablet with this id, if `key` is its key.
    pub fn check(&self, id: &str, key: &str) -> Option<TabletView> {
        let stored = self.file.tablets.iter().find(|tablet| tablet.id == id)?;
        same(&hash(key), &stored.key_hash).then(|| self.view(stored))
    }

    pub fn tablet(&self, id: &str) -> Option<TabletView> {
        self.file.tablets.iter().find(|tablet| tablet.id == id).map(|stored| self.view(stored))
    }

    pub fn tablets(&self) -> Vec<TabletView> {
        self.file.tablets.iter().map(|stored| self.view(stored)).collect()
    }

    fn view(&self, stored: &Stored) -> TabletView {
        TabletView {
            id: stored.id.clone(),
            name: stored.name.clone(),
            connected: self.streams.contains(&stored.id),
            controls: stored.controls,
        }
    }

    pub fn set_controls(&mut self, id: &str, controls: bool) -> Result<(), String> {
        let mut file = self.file.clone();
        let Some(tablet) = file.tablets.iter_mut().find(|tablet| tablet.id == id) else {
            return Err("This tablet is not paired any more.".to_owned());
        };
        tablet.controls = controls;
        self.replace(file)
    }

    /// Ends the pairing of a tablet. Its key is worthless from then on.
    pub fn remove(&mut self, id: &str) -> Result<(), String> {
        let mut file = self.file.clone();
        file.tablets.retain(|tablet| tablet.id != id);
        self.replace(file)
    }

    pub(crate) fn stream_opened(&mut self, id: &str) {
        self.streams.push(id.to_owned());
    }

    pub(crate) fn stream_closed(&mut self, id: &str) {
        if let Some(index) = self.streams.iter().position(|open| open == id) {
            self.streams.swap_remove(index);
        }
    }
}

/// The name for a new tablet: what it calls itself, with a number if that name is taken.
fn free_name(wanted: &str, tablets: &[Stored]) -> String {
    let clean: String = wanted.chars().filter(|c| !c.is_control()).take(NAME_CHARS).collect();
    let base = if clean.trim().is_empty() { "Tablet" } else { clean.trim() };
    let taken = |name: &str| tablets.iter().any(|tablet| tablet.name == name);
    if !taken(base) {
        return base.to_owned();
    }
    (2..).map(|number| format!("{base} {number}")).find(|name| !taken(name)).unwrap_or_default()
}

/// Random bytes from the operating system. Without them nothing here would be safe, so a system
/// that cannot give any ends the request.
fn random_bytes<const N: usize>() -> [u8; N] {
    let mut bytes = [0; N];
    getrandom::fill(&mut bytes).expect("the operating system gives random numbers");
    bytes
}

fn hex(bytes: &[u8]) -> String {
    bytes.iter().fold(String::with_capacity(bytes.len() * 2), |mut text, byte| {
        let _ = write!(text, "{byte:02x}");
        text
    })
}

fn hash(key: &str) -> String {
    hex(&Sha256::digest(key.as_bytes()))
}

/// Compares two texts in a time that does not tell how much of them is equal.
fn same(a: &str, b: &str) -> bool {
    a.len() == b.len() && a.bytes().zip(b.bytes()).fold(0, |diff, (x, y)| diff | (x ^ y)) == 0
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A registry with a file of its own, removed at the end of the test.
    struct Temp(Registry);
    impl Temp {
        fn new() -> Self {
            let name = format!("glassorb-registry-{}.json", hex(&random_bytes::<8>()));
            Self(Registry::load(&std::env::temp_dir().join(name)))
        }
    }
    impl Drop for Temp {
        fn drop(&mut self) {
            let _ = std::fs::remove_file(&self.0.path);
        }
    }

    fn secret(registry: &Registry, now: Instant) -> String {
        registry.offer(now).expect("an offer is open").secret
    }

    #[test]
    fn the_secret_of_the_qr_code_pairs_one_tablet_once() {
        let mut temp = Temp::new();
        let (registry, now) = (&mut temp.0, Instant::now());
        registry.open_offer(now);
        let secret = secret(registry, now);
        let (tablet, key) = registry.redeem(Proof::Secret(&secret), "iPad", None, now).unwrap();
        assert_eq!(tablet.name, "iPad");
        assert!(registry.check(&tablet.id, &key).is_some());
        assert!(registry.check(&tablet.id, "another key").is_none());
        assert_eq!(registry.redeem(Proof::Secret(&secret), "iPad", None, now), Err(PairError::Expired));
    }

    #[test]
    fn an_offer_ends_after_its_time() {
        let mut temp = Temp::new();
        let (registry, now) = (&mut temp.0, Instant::now());
        registry.open_offer(now);
        let secret = secret(registry, now);
        let late = now + OFFER_TIME + Duration::from_secs(1);
        assert!(registry.offer(late).is_none());
        assert_eq!(registry.redeem(Proof::Secret(&secret), "iPad", None, late), Err(PairError::Expired));
    }

    #[test]
    fn five_wrong_codes_end_the_offer() {
        let mut temp = Temp::new();
        let (registry, now) = (&mut temp.0, Instant::now());
        registry.open_offer(now);
        let code = registry.offer(now).unwrap().code;
        for _ in 1..OFFER_TRIES {
            assert_eq!(registry.redeem(Proof::Code("not it"), "iPad", None, now), Err(PairError::Wrong));
        }
        assert_eq!(registry.redeem(Proof::Code("not it"), "iPad", None, now), Err(PairError::Expired));
        assert_eq!(registry.redeem(Proof::Code(&code), "iPad", None, now), Err(PairError::Expired));
    }

    #[test]
    fn a_known_tablet_gets_a_new_key_and_no_second_entry() {
        let mut temp = Temp::new();
        let (registry, now) = (&mut temp.0, Instant::now());
        registry.open_offer(now);
        let code = registry.offer(now).unwrap().code;
        let (first, old_key) = registry.redeem(Proof::Code(&code), "iPad", None, now).unwrap();
        registry.set_controls(&first.id, false).unwrap();
        registry.open_offer(now);
        let code = registry.offer(now).unwrap().code;
        let (again, new_key) = registry.redeem(Proof::Code(&code), "iPad", Some(&first.id), now).unwrap();
        assert_eq!(registry.tablets().len(), 1);
        assert!(!again.controls, "pairing again does not give back a permission");
        assert!(registry.check(&first.id, &old_key).is_none());
        assert!(registry.check(&first.id, &new_key).is_some());
    }

    #[test]
    fn the_file_holds_no_key_and_survives_a_restart() {
        let mut temp = Temp::new();
        let (registry, now) = (&mut temp.0, Instant::now());
        registry.set_on(true).unwrap();
        registry.open_offer(now);
        let code = registry.offer(now).unwrap().code;
        let (tablet, key) = registry.redeem(Proof::Code(&code), " \u{7}iPad ", None, now).unwrap();
        assert_eq!(tablet.name, "iPad");
        assert!(!std::fs::read_to_string(&registry.path).unwrap().contains(&key));
        let again = Registry::load(&registry.path);
        assert!(again.is_on());
        assert!(again.check(&tablet.id, &key).is_some());
    }

    #[test]
    fn a_removed_tablet_is_out_and_names_are_numbered() {
        let mut temp = Temp::new();
        let (registry, now) = (&mut temp.0, Instant::now());
        let pair = |registry: &mut Registry| {
            registry.open_offer(now);
            let code = registry.offer(now).unwrap().code;
            registry.redeem(Proof::Code(&code), "iPad", None, now).unwrap()
        };
        let (first, key) = pair(registry);
        let (second, _) = pair(registry);
        assert_eq!(second.name, "iPad 2");
        registry.remove(&first.id).unwrap();
        assert!(registry.check(&first.id, &key).is_none());
        assert_eq!(registry.tablets().len(), 1);
    }
}
