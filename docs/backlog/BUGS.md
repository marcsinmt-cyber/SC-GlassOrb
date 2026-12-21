# Bug list

Known errors in the app. The first development build exists since 2026-12-20.

**Status values:** `open` · `in progress` · `fixed (version)` · `cannot reproduce` · `won't fix`
**Severity:** `critical` (unusable or licence risk) · `major` · `minor` · `cosmetic`

| ID | Date | Found in version | Game version | Severity | Description | Steps to reproduce | Status | Fixed in |
|---|---|---|---|---|---|---|---|---|
| B-001 | 2026-12-20 | dev build 25a2daa (pull request 9) | 5.0 (SDK `sc-5.0.4`) | major | DOOR LOCK on the Landing page does not work in the game; everything else on the Quantum and Landing pages does, DOORS included. The tile sends `v_toggle_all_doorlocks` (the toggle the SDK field catalog names for `doors.lock_state`) and shows LOCKED / UNLOCKED from that field. Ship: RSI Constellation Mk V. Martin's answer on what the tile showed: "3 or 4", so either the tile flashed (the game took the input) and nothing changed in the game, or the doors locked and the tile did not follow. Possible causes: the game takes but ignores the toggle (the action list also has `v_lock_all_doors` and `v_unlock_all_doors`), or `lock_state` does not follow the doors. To check later, on Martin's wish (2026-12-20): not urgent. | Landing page, pilot seat, RSI Constellation Mk V, tap DOOR LOCK | open | – |
| B-002 | 2026-12-21 | dev build of pull request 12 | 5.0 (SDK `sc-5.0.4`) | major | PUSH TO TALK on the On foot page does not work at all (Martin's in-game test). The tile sends `foip_pushtotalk` (category `player_input_optical_tracking`, holdable) with a fixed hold of 5 s. Open: what the tile showed (flash or a word), and whether a voice channel was active; `foip_pushtotalk` talks in the active channel, `foip_pushtotalk_proximity` to players nearby. Martin (2026-12-21): the other voice channels have not worked in the game for a long time; use the proximity action. Changed in pull request 12, to check in game. | On foot page, tap PUSH TO TALK | in progress | – |

## How to report

Note the app version, the game version, the device (PC touchscreen, iPad, Android), what you did, what you expected and what happened. A capture file of the session helps if one was recorded.
