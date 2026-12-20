# How a version is released

A version of SC GlassOrb is created **only after Martin has approved it**. Until then every build
is a development build: it shows "dev build" and its commit, never a version number (scope R4).

## Where the version lives

| File | Content |
|---|---|
| `Cargo.toml` (`[workspace.package] version`) | The version. The app, the installer and `tauri.conf.json` take it from here. |
| `ui/package.json`, `ui/package-lock.json` | The same version (`npm version <x.y.z> --no-git-tag-version` in `ui/`). |
| `Cargo.lock` | The same version for the two app crates (`cargo update --workspace`). |
| `CHANGELOG.md` | A section `## [x.y.z] - not released yet`, with the release date once released. |
| `WHATS_NEW.md` | `## Version x.y.z (not released yet)`, with the release date once released. |

`node scripts/check-version.mjs` checks that all of them agree. Every build runs it.

## Preparing a version (before the approval)

1. Set the version in the files above and write the CHANGELOG section and the "What's new"
   overview, including the known issues from `docs/backlog/BUGS.md`.
2. Merge the pull request. The workflow "App - build (win64)" builds the installer
   `SC-GlassOrb-dev-<commit>-setup.exe` and the portable EXE as a development build
   (artifact `sc-glassorb-dev-win64`), so the installer can be tried before the release.

## Releasing (after the approval)

1. One small pull request: replace "not released yet" with the date in `CHANGELOG.md`
   (`## [0.1.0] - 2026-12-22`) and in `WHATS_NEW.md` (`## Version 0.1.0 · 2026-12-22`).
   Merge it into `main`.
2. Start the workflow **"Release (win64)"** on `main` (Actions › Release (win64) › Run workflow).
   It
   - checks the version in all files, the release date, and that the tag `v<version>` is free,
   - builds the app with its version number shown (`GLASSORB_RELEASE=1`),
   - creates the tag `v<version>` and a GitHub release "SC GlassOrb <version>" with the
     "What's new" text, `SC-GlassOrb-<version>-setup.exe` and `SC-GlassOrb-<version>-portable.exe`.

   If a check or the build fails, nothing is tagged or published.
3. In `docs/backlog/BUGS.md`, fixed bugs get the version under "Fixed in". The next changes go
   under `## [Unreleased]` in `CHANGELOG.md`.

## Not part of a release yet

Code signing and an in-app updater (scope section 3). Before the app is given to anyone else, the
support and privacy contact and the installer notice required by the Developer Terms must be in
place (scope R5).
