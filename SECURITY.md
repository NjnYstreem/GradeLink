# Security

## Supported version

The 1.0.1 source release is maintained on a best-effort basis. The Windows installer and device integration require the manual verification listed in docs/RELEASE_CHECKLIST.md.

## Intended boundary

GradeLink is a local controller for the owner's Windows PC, not a remote-access or internet service. The service starts paused and must be explicitly enabled. USB mode binds to loopback; Wi-Fi requires selection of an RFC1918 IPv4 address on a Windows Private network profile and rejects clients outside the selected subnet. The optional firewall rules are limited to the executable(s), local subnet, TCP 8767 and Private profile. Do not expose or proxy the port to the internet.

Each connection mode has a randomly generated, persistent 192-bit bearer token. Protected routes, commands and preview require the current token. In source and packaged builds, pairing keys are stored as private local files in `%LOCALAPPDATA%\GradeLink\pairing\` (falling back to `~/.gradelink/pairing/` if LOCALAPPDATA is unavailable). They are not compiled into the app, logged by the HTTP handler, exported with calibration, or included in the repository. The files rely on the Windows user profile’s access permissions; they are not encrypted at rest. The private pairing link contains the token in the URL fragment. Keep the key files, links, QR codes and screenshots containing them private. New pairing revokes the previous token for the selected connection mode and persists the replacement. If a key is missing or damaged, a new one is created; failure to access or save the key prevents startup rather than silently using a temporary token. If a saved link or key is exposed, use New pairing and update phone bookmarks. Pause/Stop and exit when finished.

**Wi-Fi is plain HTTP.** Someone who can observe or modify your local network traffic may capture the token or preview frames. Wi-Fi subnet restrictions do not provide encryption. USB mode is preferable for sensitive projects; only authorize your own PC for USB debugging. Do not treat these controls as production-grade authentication for hostile networks.

Keyboard and mouse commands are restricted to named actions and calibrated controls, and the PC checks Resolve focus before acting. A watchdog releases dragging on focus/layout loss or inactivity. However, coordinates and key mappings can still target the wrong control if Resolve's panel changes while its foreground window rectangle stays the same. Test on expendable footage.

Preview captures visible screen pixels and can include overlays. Calibration and workspace files may contain local screen coordinates and image samples. They, user shortcut overrides, exported profiles, local logs, ADB keys, pairing key files and pairing links must not be committed or submitted in issue reports.

GradeLink has no built-in telemetry or cloud service. Optional dependency installation and GitHub builds access external package sources when explicitly run. Build artifacts are unsigned unless a maintainer signs them.

## Reporting a vulnerability

Use the repository's Security / private vulnerability reporting feature if enabled. If not, contact the maintainer privately through their published contact details. Do not paste a live pairing token, private address, local paths or screenshots of sensitive project material into a public issue.

Include affected version, the connection mode (USB or Wi-Fi), a concise description, reproduction steps using a test project, and potential impact. Share sanitized logs only when necessary.
