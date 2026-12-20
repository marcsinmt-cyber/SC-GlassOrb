//! SC GlassOrb core: everything that talks to the game, without any window code.
//!
//! - [`link`]: the connection to the game or the simulator, on top of the official SDK crates.
//! - [`panel`]: turns a telemetry frame into the state the panel shows.
//! - [`demo`]: the invented flight of the built-in simulator.
//! - [`settings`]: the settings file.
//!
//! SC GlassOrb is an unofficial fan-made tool, neither endorsed nor supported by RSI or CIG.

pub mod demo;
pub mod link;
pub mod panel;
pub mod settings;

pub use link::{Conn, Link, LinkState, ReplayInfo, Source, DEFAULT_PORT};
pub use panel::PanelState;
