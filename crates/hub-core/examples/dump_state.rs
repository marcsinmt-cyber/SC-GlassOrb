//! Development tool: prints the panel state for moments of a flight as JSON, in the shape the UI
//! reads. Used to make the UI fixtures (`ui/fixtures`) and to look into a recording.
//!
//! ```text
//! cargo run -p glassorb-hub-core --example dump_state -- demo 12 40
//! cargo run -p glassorb-hub-core --example dump_state -- path/to/flight.sctcap 60
//! ```
//!
//! Recordings are private: do not commit states made from them.

use std::time::{Duration, Instant};

use glassorb_hub_core::link::read_recording;
use glassorb_hub_core::{actions, demo, Conn, JumpMemory, LinkState, PanelState, SituationWatch};

fn main() {
    let mut args = std::env::args().skip(1);
    let source = args.next().expect("first argument: `demo` or the path of a recording");
    let (frames, kind) = if source == "demo" {
        (demo::flight(), "demo")
    } else {
        (read_recording(std::path::Path::new(&source)).expect("a readable recording"), "replay")
    };
    let time = |index: usize| frames[index].header.as_ref().map_or(0, |h| h.game_time_unix_ms);
    let start = time(0);
    let states: Vec<LinkState> = args
        .map(|seconds| {
            let seconds: f64 = seconds.parse().expect("seconds from the start");
            let index = (0..frames.len())
                .find(|&i| (time(i) - start) as f64 / 1000.0 >= seconds)
                .unwrap_or(frames.len() - 1);
            // The progress of a jump and the situation need the frames before this one, as in the app.
            let mut jump = JumpMemory::default();
            let mut situation = SituationWatch::default();
            let begin = Instant::now();
            for (i, frame) in frames[..=index].iter().enumerate() {
                jump.observe(frame);
                situation.observe(frame, begin + Duration::from_millis((time(i) - start).max(0) as u64));
            }
            LinkState {
                conn: Conn {
                    state: "live",
                    source: Some(kind),
                    rate_hz: Some(19.2),
                    silent_secs: None,
                    detail: String::new(),
                },
                actions: actions::preview(&PanelState::from_frame(&frames[index])),
                panel: PanelState::from_frame(&frames[index]).with_jump(&jump),
                situations: situation.current(),
                alerts: Vec::new(),
                sound: None,
                hit: None,
            }
        })
        .collect();
    println!("{}", serde_json::to_string_pretty(&states).expect("the state serialises"));
}
