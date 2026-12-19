# GradeLink 1.0.1 release checklist

This is the device verification gate. Do not check a box unless the exact test was performed. Use an expendable Resolve project and note the Windows, Resolve and Android/browser versions.

## Automated

- [x] Python compilation / unit tests with mock input controller
- [x] HTTP authentication, host and origin validation; input, focus, layout and stop tests
- [x] Persistent token creation, reloading, mode isolation, rotation and write-failure tests
- [x] HTML identifiers and JavaScript syntax checks
- [ ] Real Chromium UI smoke test in GitHub Actions
- [ ] Windows build workflow completes, including installer and checksums

## Windows installation and upgrade

- [ ] Run portable GradeLink.exe on a fresh Windows user account without Python installed.
- [ ] Install the setup EXE as a regular user, launch from Start and optional desktop shortcut.
- [ ] Close and reopen it; settings persist under the application data folder.
- [ ] Uninstall; check that intentional user data is preserved.
- [ ] Verify both source and packaged launchers exit safely.
- [ ] Verify third-party notices and any additional native runtime licenses before distributing artifacts.

## Connections and safety

- [ ] USB pairing on an Android data cable with official ADB and debugging enabled.
- [ ] USB replug/reconnect, desktop restart, and saved phone bookmark use the same private link.
- [ ] Wi-Fi link survives restarts on the same IPv4 address; changed DHCP address is correctly shown.
- [ ] Wi-Fi over a trusted Private network, PC Ethernet + phone Wi-Fi, firewall rules for actual source/packaged executable.
- [ ] Public or unknown Windows profile is rejected; no Internet exposure.
- [ ] New pairing invalidates the old link for the active mode even after restart; remote remains paused at startup.
- [ ] USB and Wi-Fi keys are independent; no pairing files included in source or published builds.
- [ ] Stop, pause, Esc, focus loss, layout change and timeout release any drag and prevent further commands.
- [ ] Unassigned node commands stay disabled; user-assigned keyboard mappings work.

## Mobile controls

- [ ] Verify both portrait and landscape (especially 650 × 300 or similar short viewport); no main-screen vertical scrolling for wheels.
- [ ] Rotate manually, rotate using phone orientation, flip 180°, enter/exit fullscreen; no clipping.
- [ ] Verify editing/primary pagination and navigation workspace selection.
- [ ] Test decks, favorites, macros (confirm/cancel), jog wheel, sensitivity modes.
- [ ] Verify wheel, master dial and primary changes and their mapped resets in a test project.

## Preview and performance

- [ ] Learn each required workspace and verify automatic following.
- [ ] Map a viewer for each workspace and verify preview does not capture unintended content.
- [ ] Compare Eco/720p/1080p modes, CPU/GPU usage and actual FPS while Resolve plays footage.
- [ ] Verify preview ceases when off, stopped, unfocused or pairing is rotated.
- [ ] Check no continuous image capture when the phone is disconnected.
- [ ] Confirm histogram/waveform/RGB preview scopes and both viewer orientations.
- [ ] Report actual performance instead of claiming guaranteed 1080p/60 FPS.

After all applicable checks pass, publish the reviewed artifacts as GitHub Release `v1.0.1`, attach checksum files, summarize tested platforms and disclose remaining limitations. Until then, the source may be shared as v1.0.1, but the binary is unverified rather than a confirmed stable build.
