fn main() {
    // Commit and date of the build, set by the build workflow; shown in the settings window.
    println!("cargo:rerun-if-env-changed=GLASSORB_BUILD");
    println!("cargo:rerun-if-env-changed=GLASSORB_BUILD_DATE");
    tauri_build::build()
}
