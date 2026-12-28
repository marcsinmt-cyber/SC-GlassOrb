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
| `WHATS_NEW.md` | A section `## x.y.z`: a few lines for players. Since 0.2.0 (Martin, 2026-12-22: with the updates after the first release). |

`node scripts/check-version.mjs` checks that all of them agree. Every build runs it.

## Preparing a version (before the approval)

1. Set the version in the files above and write the CHANGELOG section, including the known issues
   from `docs/backlog/BUGS.md`, and a short section in `WHATS_NEW.md`. Both become the text of the
   release.
2. Merge the pull request. The workflow "App - build (win64)" builds the installer
   `SC-GlassOrb-dev-<commit>-setup.exe` and the portable EXE as a development build
   (artifact `sc-glassorb-dev-win64`), so the installer can be tried before the release.

## Building the version (after Martin's approval)

1. One small pull request: replace "not released yet" with the date in `CHANGELOG.md`
   (`## [0.1.0] - 2026-12-22`). Merge it into `main`.
2. Start the workflow **"Release (win64)"** on `main` (Actions › Release (win64) › Run workflow).
   It
   - checks the version in all files, the release date, and that the tag `v<version>` is free,
   - builds the app with its version number shown (`GLASSORB_RELEASE=1`),
   - creates a **draft** release "SC GlassOrb <version>" with `SC-GlassOrb-<version>-setup.exe`,
     `SC-GlassOrb-<version>-portable.exe`, their SHA-256 and the sections of `WHATS_NEW.md` and
     the CHANGELOG (`scripts/release-notes.mjs`).

   Only people with write access see a draft, and there is no tag yet. If a check or the build
   fails, there is no draft. A second run replaces the draft.

## Publishing (Martin)

1. Download the files from the draft (Releases › Draft), scan them with VirusTotal and try them.
   They are exactly the files that get published; every new build is a different file.
2. Draft › Edit › **Publish release**. This creates the tag `v<version>`.
3. In `docs/backlog/BUGS.md`, fixed bugs get the version under "Fixed in". The next changes go
   under `## [Unreleased]` in `CHANGELOG.md`.

## What every copy of the app must carry

The Star Citizen Developer Terms ask for it (scope section 4.1):

- before the installation, what the app does, its limits and what it does with data, and the
  contact: `apps/desktop/INSTALLER.txt` (first page of the installer), `README.md`, and the release
  text. A change in what the app does or stores must reach these and `PRIVACY.md`.
- the licence of the SDK, and those of all open source software and fonts inside the app:
  `scripts/licenses.mjs` collects them in every build, the settings window shows them under About.

## Not part of a release yet

Code signing (decided against for 0.1.0), an in-app updater, and the What's new text inside the app
(needs a mockup first).
