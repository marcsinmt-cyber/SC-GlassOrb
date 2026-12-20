# Bug list

Known errors in the app. The first development build exists since 2026-12-20.

**Status values:** `open` · `in progress` · `fixed (version)` · `cannot reproduce` · `won't fix`
**Severity:** `critical` (unusable or licence risk) · `major` · `minor` · `cosmetic`

| ID | Date | Found in version | Game version | Severity | Description | Steps to reproduce | Status | Fixed in |
|---|---|---|---|---|---|---|---|---|
| B-001 | 2026-12-20 | dev build 25a2daa (pull request 9) | 5.0 (SDK `sc-5.0.4`) | major | DOOR LOCK on the Landing page does not work in the game; everything else on the Quantum and Landing pages does, DOORS included. The tile sends `v_toggle_all_doorlocks` (the toggle the SDK field catalog names for `doors.lock_state`) and shows LOCKED / UNLOCKED from that field. What the tile showed after the tap is still being asked. Possible causes: the game does not offer or ignores the toggle (the action list also has `v_lock_all_doors` and `v_unlock_all_doors`), or the doors lock but `lock_state` does not follow. | Landing page, pilot seat, tap DOOR LOCK | open | – |

## How to report

Note the app version, the game version, the device (PC touchscreen, iPad, Android), what you did, what you expected and what happened. A capture file of the session helps if one was recorded.
