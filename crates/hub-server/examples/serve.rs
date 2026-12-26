//! Development: serves the built web UI (`ui/dist`) with the demo flight to tablets, without the
//! Windows app. Keeps a pairing open and prints it. `display`, `controls` and `remove` as input
//! change all paired tablets.
//!
//! `npm run build` in `ui/`, then `cargo run -p glassorb-hub-server --example serve [port]`

use std::path::Path;
use std::sync::Arc;
use std::time::Duration;

use glassorb_hub_core::{Link, Source};
use glassorb_hub_server::{Asset, Host, Tablets, DEFAULT_PORT};
use tokio::io::{AsyncBufReadExt, BufReader};

struct DemoHost(Link);

impl Host for DemoHost {
    fn link(&self) -> &Link {
        &self.0
    }
    fn panel_settings(&self) -> serde_json::Value {
        serde_json::json!({ "theme": "auto", "topBar": [], "hyperspace": true, "autoPage": true, "autoPageOff": [],
            "version": null, "commit": "example" })
    }
    fn asset(&self, path: &str) -> Option<Asset> {
        let bytes = std::fs::read(Path::new("ui/dist").join(path)).ok()?;
        let mime = match path.rsplit('.').next()? {
            "html" => "text/html",
            "js" => "text/javascript",
            "css" => "text/css",
            "svg" => "image/svg+xml",
            "webp" => "image/webp",
            "png" => "image/png",
            "woff2" => "font/woff2",
            "mp4" => "video/mp4",
            _ => "application/octet-stream",
        };
        Some(Asset {
            bytes,
            mime: mime.to_owned(),
        })
    }
}

#[tokio::main]
async fn main() {
    let port = std::env::args()
        .nth(1)
        .and_then(|port| port.parse().ok())
        .unwrap_or(DEFAULT_PORT);
    let file = std::env::temp_dir().join("glassorb-serve-example.json");
    let host = Arc::new(DemoHost(Link::new()));
    host.0.set_sending(true);
    host.0.start(Source::Demo).await.expect("the demo starts");
    let tablets = Tablets::new(host.clone(), &file, port);
    tablets.set_on(true).await.expect("the file is written");
    let mut lines = BufReader::new(tokio::io::stdin()).lines();
    let mut ticker = tokio::time::interval(Duration::from_millis(50));
    loop {
        if tablets.offer_code().is_none() {
            tablets.open_offer();
            println!(
                "{}",
                serde_json::to_string(&tablets.view()).expect("the view is plain data")
            );
        }
        tokio::select! {
            _ = ticker.tick() => tablets.publish(&host.0.state()),
            Ok(Some(line)) = lines.next_line() => for device in tablets.view().devices {
                match line.as_str() {
                    "remove" => tablets.remove(&device.id),
                    line => tablets.set_controls(&device.id, line == "controls"),
                }
                .expect("the file is written");
            },
        }
    }
}
