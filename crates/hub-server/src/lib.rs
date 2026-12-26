//! SC GlassOrb on tablets: serves the panel to paired iPads and Android tablets in the home network.
//!
//! - [`registry`]: the paired tablets, their permissions and the pairing that is open now.
//! - [`server`]: the HTTP server. The state goes to a tablet as one long response (server-sent
//!   events), a tap comes back as one request and goes through the action gateway of the hub core.
//! - [`net`]: the addresses of this PC in the home network.
//!
//! Off until the player switches it on. The game stays on "Local Only" and its passphrase never
//! leaves the PC. Concept: `docs/concept/tablet.md`.
//!
//! SC GlassOrb is an unofficial fan-made tool, neither endorsed nor supported by RSI or CIG.

pub mod net;
pub mod registry;
pub mod server;

pub use registry::{OfferView, PairError, Registry, TabletView};
pub use server::{Asset, Host, Tablets, TabletsView, DEFAULT_PORT};

use std::sync::{Mutex, MutexGuard, PoisonError};

pub(crate) fn lock<T>(mutex: &Mutex<T>) -> MutexGuard<'_, T> {
    // A panic while the lock was held must not take the whole app down with it.
    mutex.lock().unwrap_or_else(PoisonError::into_inner)
}
