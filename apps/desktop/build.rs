fn main() {
    // Commit and date of the build, set by the build workflow; shown in the settings window.
    // GLASSORB_RELEASE=1 is set only by the release workflow and makes the build show its version.
    println!("cargo:rerun-if-env-changed=GLASSORB_RELEASE");
    println!("cargo:rerun-if-env-changed=GLASSORB_BUILD");
    println!("cargo:rerun-if-env-changed=GLASSORB_BUILD_DATE");
    tauri_build::build()
}
