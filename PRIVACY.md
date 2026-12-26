# Privacy

> Draft, not yet approved. It applies to version 0.1.0 and later.

SC GlassOrb is a free, unofficial fan tool for Star Citizen, made by a private person. **It sends no data to its author or to anyone on the internet.** It has no account, no analytics, no advertising and no crash reports.

## What the app reads, and why

- **Live game data** (ship, speed, shields, vitals, location, shard and similar values) from the Telemetry API of the game on the same PC. The app shows them on the panel and keeps them only in memory. When you close the app, they are gone.
- **The telemetry passphrase** of the game, which you paste or type. The app needs it to connect to the game.
- **A recording** (`.sctcap` file), only if you choose one for the simulator. The app reads it and does not change or copy it.

The app sends an action to the game only when you tap a control.

## What the app stores on your PC

| Data | Where |
|---|---|
| Settings | `%APPDATA%\org.scglassorb.app\settings.json` |
| Paired tablets: name, permission and a hash of the tablet's key | `%APPDATA%\org.scglassorb.app\tablets.json` |
| Cache of the window (WebView2) | `%LOCALAPPDATA%\org.scglassorb.app` |
| The telemetry passphrase | Windows Credential Manager, entry "SC GlassOrb" |

## Tablets

The connection to tablets is off until you switch it on. The app then shows the panel to the tablets you have paired in your home network. The tablet keeps a key as a cookie, so that it can connect again. The passphrase never leaves the PC.

This connection is **not encrypted**. Someone in the same network could read the game data or copy a tablet's key. Use it only in a network that you trust, not in public or shared Wi-Fi.

## Deleting your data

- FORGET in the settings window deletes the passphrase. Do this before you uninstall the app.
- REMOVE on the TABLETS page deletes a paired tablet.
- When you uninstall the app, tick "Delete the application data" to delete the settings too.

## Other parties

The game is made by Cloud Imperium Games, and its own privacy policy applies to it. The app draws its windows with Microsoft Edge WebView2, a part of Windows; Microsoft's privacy statement applies to that part. The installer downloads WebView2 from Microsoft if it is missing.

If you write an email, your address and your message are used only to answer you.

## Contact for support and privacy

marcsin.mt@gmail.com

SC GlassOrb is not affiliated with, endorsed by or supported by Cloud Imperium Games or Roberts Space Industries.
