//! SC GlassOrb core: everything that talks to the game, without any window code.
//!
//! - [`actions`]: the action gateway, the only way a game action leaves the app.
//! - [`link`]: the connection to the game or the simulator, on top of the official SDK crates.
//! - [`panel`]: turns a telemetry frame into the state the panel shows.
//! - [`situation`]: what the player is doing, for the automatic page change.
//! - [`alerts`] and [`own_rules`]: warnings and feedback. They judge and describe, they never send.
//! - [`demo`]: the invented flight of the built-in simulator.
//! - [`settings`]: the settings file.
//!
//! SC GlassOrb is an unofficial fan-made tool, neither endorsed nor supported by RSI or CIG.

pub mod actions;
pub mod alerts;
pub mod demo;
pub mod link;
pub mod own_rules;
pub mod panel;
pub mod settings;
pub mod situation;

pub use actions::{ActionsView, ControlId, Outcome, PlayerInput, TapResult};
pub use alerts::{Alert, AlertConfig, AlertWatch, Hit, Sound};
pub use link::{Conn, Link, LinkState, ReplayInfo, Source, DEFAULT_PORT};
pub use panel::{JumpMemory, PanelState};
pub use situation::{Situation, SituationWatch};
