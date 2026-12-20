//! The passphrase store. The settings file itself is in `glassorb_hub_core::settings`.
//!
//! The game's telemetry passphrase in the Windows Credential Manager
//! (shown there as "SC GlassOrb").

const SERVICE: &str = "SC GlassOrb";
const USER: &str = "game-telemetry-passphrase";

fn entry() -> Result<keyring::Entry, String> {
    keyring::Entry::new(SERVICE, USER).map_err(|e| format!("The credential store cannot be used: {e}"))
}

pub fn get() -> Option<String> {
    entry().ok()?.get_password().ok().filter(|p| !p.trim().is_empty())
}

pub fn set(passphrase: &str) -> Result<(), String> {
    let passphrase = passphrase.trim();
    if passphrase.is_empty() {
        return Err("The passphrase is empty. Copy it from the game options.".to_owned());
    }
    entry()?
        .set_password(passphrase)
        .map_err(|e| format!("The passphrase cannot be stored: {e}"))
}

pub fn clear() -> Result<(), String> {
    match entry()?.delete_credential() {
        Ok(()) | Err(keyring::Error::NoEntry) => Ok(()),
        Err(e) => Err(format!("The passphrase cannot be removed: {e}")),
    }
}
