# Changelog

## 1.0.1 — Persistent pairing links

- Save independent USB and Wi-Fi pairing tokens in the Windows user profile instead of regenerating them on each launch.
- Keep the USB link stable across app restarts; Wi-Fi links remain stable while the PC keeps the same IPv4 address.
- Confirm New pairing before revoking a saved link, and persist the replacement. Remote still starts paused.
- Add persistence, rotation and failure-handling tests.

## 1.0.0 — Source release

- Consolidated the GradeLink desktop, lightweight mobile panel, workflow tools and adaptive landscape update.
- Added Windows executable and user-level installer build recipes, icon and GitHub checks/build workflows.
- Restored optional preview dependency setup; firewall setup recognizes both Python source launcher executables and a packaged executable.
- Wi-Fi is limited to a selected private LAN adapter and its subnet, rejects invalid request hosts/origins and bounds concurrent HTTP handlers.
- Workspace sampling idles when no paired client is active. Preview remains on demand.
- Enforced coordinate and imported viewer bounds.
- Added core and HTTP validation tests, HTML and JS checks and an optional real browser smoke test.
- Added public documentation, MIT license, private-data ignore rules and a release checklist.

**Verification:** automated core tests passed in development with a mocked Windows backend. Real Windows/Android/Resolve operation, browser rendering and the generated unsigned Windows binaries still need verification before broad distribution.

## 0.6 — Workflow update

Custom decks, ordered macros, jog wheel, sensitivity modes, assignable node commands, approximate preview scopes, latency diagnostics, calibration profile portability and desktop shortcut management.

## Prior development builds

USB ADB reverse, optional local Wi-Fi, touch editing/color grading, calibration and reset controls, workspace recognition, viewer mapping, mobile landscape/rotation and preview.
