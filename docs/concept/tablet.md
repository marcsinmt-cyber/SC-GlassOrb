# Panel on a tablet: concept (I-044)

| | |
|---|---|
| **Status** | Built and tested on 2026-12-26 (pull request 30). Martin's test with his iPad and the game passed ("alles ja und super"): pairing, taps with the focus staying in the game, the screen stays on, the iPad connects again by itself after a restart of the app. |
| **Asked by** | Martin, 2026-12-26: his friends use iPads, so the web service with QR pairing comes into 0.1.0 already |
| **Basis** | Technical concept, sections 3 and 5 (decisions D1 and D4 of 2026-12-19): the hub on the PC serves the same web UI, pairing by QR code with a key per device, plain HTTP in the home network, HTTPS later (I-003) |
| **Test device** | Martin's standard iPad of 2017 (5th generation, 9.7 inch, 1024 × 768 points). It stops at iPadOS 16, so the web UI is built for Safari 16.4 |
| **Previews** | Project files `previews/ipad/`; in the browser `?tablet&fixture=demo-scm`, `?tablet=start` and `?tablet=pair`. The real thing without the Windows app: `cargo run -p glassorb-hub-server --example serve` |

## 1. What the player does

1. On the PC: SETUP › TABLETS, or the section TABLETS in the settings window. Switch the tablet connection on. Windows asks once whether the app may be reached from the network. This prompt takes the focus, so it belongs before the flight.
2. Point the tablet's camera at the QR code and open the link. The code is valid for two minutes and for one tablet.
3. Tap START on the tablet. On an Android tablet the panel then fills the screen. On an iPad: Share › Add to Home Screen, and open it from there. Before iPadOS 17.2 that app does not know the pairing of Safari and asks for the six digits once.

After that the tablet connects by itself whenever the app runs on the PC. Without a camera: open the address shown and type the six digits.

**A PC without a touchscreen.** Most friends will have only the iPad. The panel window would then lie on their only screen, over the game. So "Show the panel on this PC" becomes a setting that is remembered, and the settings window has the QR code too.

## 2. Layout

The tablet shows the same six pages, themes and controls. The page is at least 1366 × 940 units and takes the shape of the screen, from 4:3 (iPad) to 16:10 (Android), so nothing stays black. The top bar has two lines, because six tabs and the status do not fit beside each other.

| ID | Decision | Options | Recommendation | Status |
|---|---|---|---|---|
| T1 | Order of the parts | (a) controls on the left as on the touchscreen, displays on the right · (b) displays above, controls below | (a) | (a) is built; Martin tested it and was content, the card was closed without a separate choice (2026-12-26) |

Defaults, told to Martin, not confirmed one by one:

- Landscape only. In portrait the tablet asks to be turned.
- Every tablet has its own page and its own AUTO key. The theme follows the PC.
- A new tablet may send actions. DISPLAY ONLY can be set per tablet on the PC.
- The tablet's SETUP page has its own AUTO PAGE, HYPERSPACE and FULL SCREEN. Passphrase, data source, file dialog and quit stay on the PC.
- START does not switch an iPad to full screen by itself: Safari takes quick taps in full screen for typing and covers the page with a warning. The key FULL SCREEN on the SETUP page is there for those who want it.
- No layout for phones.

## 3. Connection

| Topic | Design | Reason |
|---|---|---|
| Server | `axum` in the hub process, own crate `crates/hub-server`, port 2950, off by default | As in the technical concept |
| State to the tablet | One HTTP stream (server-sent events) with the same state the panel gets, at most 20 times per second | **Replaces the WebSocket of the technical concept.** Apple's forum has a report of `ws://` connections in a home network that iPadOS 26 closes after one second, without an answer. A plain HTTP stream avoids that, reconnects by itself, and the data flows in one direction anyway |
| Tap to the PC | One `POST` per tap into the same action gateway as a tap on the panel | One tap, one request; the gateway's rules stay in one place |
| Pairing | The QR code holds the address and a random one-time secret behind `#`. The page sends the secret with a `POST` | The part behind `#` is not sent when a camera app only previews the link, so a preview cannot use the code up |
| Device key | A long random key as a cookie (`HttpOnly`, `SameSite=Strict`); the PC stores only its hash | iPadOS keeps the storage of Safari and of a home screen app apart, but copies cookies when the page is added to the home screen (since 17.2) |
| Checks | `Host` must be the PC's own address, `Origin` must match, wrong secrets and codes are limited (five tries, then a new code) | Another web page on the tablet cannot send taps |
| Removing | REMOVE on the PC deletes the hash and ends the open stream at once | |
| Lost connection | The PC sends a sign of life every 2 s. After 6 s of silence, or at once when the connection breaks, the tablet shows PC NOT FOUND, clears all values, takes no taps and tries again every 1.5 s | Old values must not look live, and a tap must not be sent later |
| New build on the PC | The tablet loads the page again when the build of the app changes | Page and server always fit together |

The game stays on "Local Only", and the passphrase never leaves the PC.

## 4. Limits

- **Not encrypted.** Whoever is in the same home network and reads along could see telemetry and copy a device key (known from decision D4). Not for public or shared Wi-Fi.
- **The screen switches off.** A web page may keep the screen on only over HTTPS. Until I-003, a small silent video keeps playing instead, the way of the NoSleep library. It holds on Martin's iPad of 2017 (tested 2026-12-26). On a tablet where it does not, Auto-Lock › Never is the sure way. The video stops music that plays on the same iPad.
- **An old tablet may be slow** in the hyperspace effect. The effect then lowers its resolution by itself, and HYPERSPACE can be switched off per tablet.
- **The PC's address may change.** Then the tablet does not find the PC and is paired again.
- **Windows Firewall.** Without administrator rights Windows writes a rule that blocks the app, whatever is chosen in its prompt. The TABLETS page and the settings window name the way: Windows Security › Firewall › Allow an app.
- **Licence §5** of the Developer Terms: telemetry stays "on the player's device and connected local peripherals". A tablet of the player in the player's own network fits our reading, and CIG's own documentation describes access from other devices ("External"). Martin considers the pairing in local networks allowed (2026-12-26).

## 5. Tests

- `cargo test`: pairing (valid, expired, used twice, too many tries), missing or removed key, display only, foreign origin and host, one tap sends exactly one action.
- Playwright against the `serve` example (done 2026-12-26, Chromium): pairing by QR code and by digits, wrong and used codes, a tap, display only, own settings, PC away and back, silence, removal. Sizes 1024 × 698 (Safari on the iPad of 2017), 1024 × 768, 1180 × 820 and 1280 × 800.
- Build machine (Windows): `scripts/check-tablet.ps1` starts the finished app and asks for the panel, its script and the live state as a paired tablet does.
- Real iPad (2017) and the game: Martin, 2026-12-26: scan, START, taps in the game, screen stays on, restart of the app, all passed. Not tried on a real tablet yet: the home screen app, Wi-Fi off and on, Android, other iPads.

## Sources (read 2026-12-26)

- Warning about typing in full screen: https://bugs.webkit.org/show_bug.cgi?id=206853
- Keeping the screen on with a video: https://www.npmjs.com/package/nosleep.js (0.12.0)
- WebSocket closed by iPadOS 26 in a local network: https://developer.apple.com/forums/thread/811063
- Home screen apps on iPadOS, storage and cookies: https://firt.dev/notes/pwa-ios/
- Wake lock in home screen apps (since 18.4): https://bugs.webkit.org/show_bug.cgi?id=254545
- Wake lock needs a secure context: https://developer.mozilla.org/docs/Web/API/Screen_Wake_Lock_API
- Windows Firewall prompt and rules: https://learn.microsoft.com/windows/security/operating-system-security/network-security/windows-firewall/rules
- Developer Terms: https://github.com/cig-oss/starcitizen-sdk (`LICENSE`, `docs/telemetry-service.md`)
