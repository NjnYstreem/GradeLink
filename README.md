<p align="center">
  <img src="assets/gradelink.png" alt="GradeLink" width="100">
</p>

<h1 align="center">GradeLink</h1>

<p align="center">
  <strong>Your phone. Your editing control surface.</strong>
</p>

<p align="center">
  A lightweight, open-source mobile companion for DaVinci Resolve.<br>
  Color grade, edit, navigate and monitor your timeline from your phone.
</p>

<p align="center">
  <code>Windows x64</code> · <code>Android browser</code> · <code>USB / Wi-Fi</code> · <code>MIT License</code>
</p>

<p align="center">
  <a href="#features">Features</a> ·
  <a href="#getting-started">Getting started</a> ·
  <a href="#using-gradelink">Usage</a> ·
  <a href="#build-from-source">Build</a> ·
  <a href="#contributing">Contribute</a>
</p>

---

## About

GradeLink turns an Android phone into a compact touch controller for DaVinci Resolve. Instead of repeatedly reaching for keyboard shortcuts or moving between grading controls, you can keep the tools you need on a second screen.

Designed around a lightweight Windows companion and a browser-based mobile panel, GradeLink works over USB or your trusted private Wi-Fi network. No cloud service, account, screen-mirroring application or native mobile installation is required.

> **Current version: 1.0.1** — The source release passes the automated core tests. The Windows build and real-device workflow still need the checks in the [release checklist](docs/RELEASE_CHECKLIST.md) before the binaries are distributed as verified releases.

## Features

| Color grading | Editing & navigation |
| --- | --- |
| Lift, Gamma, Gain and Offset wheels | Playback and timeline shortcuts |
| Independent master dials | Split, trim, ripple and editing actions |
| 11 primary adjustment controls | Frame-by-frame jog wheel |
| Fine, Normal and Fast sensitivity | Assignable node and clip shortcuts |
| Individually calibrated resets | Custom button decks and favorites |
| Multiple calibration profiles | Confirmed, ordered shortcut macros |

### Mobile panel

- **Adaptive layout** — portrait, landscape, fullscreen and 180° flip, with paginated shortcut grids on short screens.
- **Workspace following** — automatically changes the mobile control page when a learned Resolve workspace is recognized.
- **Live viewer** — optional mapped screen preview, with Eco, 720p and Full HD quality targets up to 60 FPS.
- **Preview scopes** — approximate histogram, luma waveform and RGB parade derived from preview frames.
- **Touch-first controls** — adjustable sensitivity and optional vibration feedback where supported.

### Desktop companion

- Lightweight native Python/Tkinter interface.
- Persistent private pairing links and optional QR codes.
- Editable Resolve keyboard mappings.
- Calibration profiles with import/export.
- Connection diagnostics, desktop shortcuts and optional startup launch.
- On-demand video streaming and idle workspace sampling.

## How it works

```mermaid
flowchart LR
    A["Android phone<br/>Touch controls & preview"] <-->|"USB or private Wi-Fi"| B["GradeLink<br/>Windows companion"]
    B -->|"Keyboard and calibrated mouse input"| C["DaVinci Resolve"]
    C -->|"Optional mapped screen capture"| B
```

GradeLink sends named keyboard actions and calibrated mouse gestures only to the focused Resolve window. It does not emulate a proprietary hardware panel or directly read Resolve's internal color-grade values.

## Getting started

### Requirements

| Component | Requirement |
| --- | --- |
| PC | 64-bit Windows, with DaVinci Resolve installed |
| Phone | Android with a modern browser |
| USB connection | Data cable, USB debugging and official Android Platform-Tools |
| Wireless connection | Both devices on the same trusted private local network |
| Source mode | Python 3.10+ with Tkinter; optional capture and QR packages |

### Option A — Run the Windows application

Once a verified installer or portable package is published under **Releases**, download and extract the portable package in full, then open `GradeLink.exe`, or use the setup installer.

The packaged build includes the Python runtime and optional capture dependencies. Source users can run GradeLink immediately using the following instructions.

### Option B — Run from source

1. Install [Python 3.10 or newer](https://www.python.org/downloads/windows/) with Tkinter and the Python launcher.
2. Download or clone the repository and extract the complete folder.
3. Double-click **GradeLink App.pyw**.
4. Choose USB or Wi-Fi.

For workspace recognition, video preview and QR pairing, install the optional dependencies:

```powershell
py -3 -m pip install -r requirements-optional.txt
```

Alternatively, run `Enable_Preview.bat` and `Enable_QR.bat`. Core input control does not require these packages.

### Connect using USB

1. Download the official [Android SDK Platform-Tools](https://developer.android.com/tools/releases/platform-tools) and place its `platform-tools` folder alongside GradeLink, or locate its `adb.exe` using the desktop app.
2. Connect your phone with a data cable, enable USB debugging and authorize your own PC.
3. In GradeLink, choose **USB**, then **Connect USB / open on phone**.
4. Tap the pairing link if the browser does not open automatically.
5. Click **Enable remote** on the PC and focus Resolve.

USB uses ADB reverse to reach the loopback-only companion at `http://127.0.0.1:8767/`. Wi-Fi and scrcpy are not required. Bookmark the **full private link**, including the token after `#`, the first time you pair after updating. It stays the same when GradeLink restarts or USB is reconnected. The ADB reverse connection must still be active.

### Connect using Wi-Fi

1. Connect the phone and PC to the same trusted network. The PC can use Ethernet.
2. Set that Windows network profile to **Private**.
3. Choose **Wi-Fi** in GradeLink, select the listed PC address and open the full pairing link or QR code on your phone.
4. If the phone cannot connect, run `Allow_WiFi.bat` as administrator and approve the restricted GradeLink firewall rules.
5. Test the health address shown on the PC. Once reachable, open the private pairing link and enable remote control.

The Wi-Fi pairing token is saved separately from USB. The Wi-Fi link stays the same as long as your PC keeps the selected IPv4 address. To avoid router-assigned address changes, reserve that address for your PC using your router’s DHCP reservation settings. If the address changes, copy the updated link.

**Wi-Fi mode uses unencrypted HTTP.** Use it only on a trusted private network. Never forward port 8767 to the internet or disable the firewall. Remove the optional firewall rules with `Remove_WiFi.bat` when no longer needed.

## Using GradeLink

### Editing

Editing, playback and node shortcuts do not require coordinate calibration. Open the **Keyboard shortcuts** page on the PC to match the commands to your Resolve keyboard preset. Additional node commands with no assigned shortcut remain disabled until you assign them.

The mobile **Decks** page lets you arrange frequently used commands. **Macros** let you chain up to six named shortcuts, with confirmation before running. Cancellation stops later steps but does not undo completed actions.

### Color grading

1. Maximize Resolve and open the **Color** page with the Primaries / Color Wheels panel visible.
2. In GradeLink, open **Calibration**, select a wheel and click **Map selected (F8)**.
3. Switch to Resolve, hover over the wheel center and press **F8**. Press Esc to cancel.
4. Repeat for the other wheels, master dials and primary adjustment numbers.
5. Enable remote control, focus Resolve and test the controls on the phone.

Map resets separately: use the actual reset arrow for each wheel and the parameter name for primary controls. Verify each reset on a test project. F8 may also trigger any existing Resolve shortcut assigned to it.

> Wheel pointers show the movement sent by GradeLink, not actual Resolve parameter values. Recalibrate after changing the monitor arrangement, window layout or grading panel.

### Workspace tracking and preview

1. Install the optional capture dependencies.
2. In **Workspaces & preview**, map the bottom Resolve workspace navigation bar using its two corners and F8.
3. Open each workspace and use **Learn selected page** to teach GradeLink its appearance.
4. With a learned workspace open, map the video viewer corners and enable saved previews.
5. Open **Preview** on the mobile panel and select a quality mode.

| Mode | Target frame rate | Intended use |
| --- | ---: | --- |
| Eco | 12 FPS | Low-resource monitoring |
| HD (720p) | 30 FPS | Balanced preview |
| Full HD (1080p) | 60 FPS | Higher-quality monitoring |

Actual resolution and FPS depend on the mapped viewer, available bandwidth and PC/phone performance. Preview captures visible screen pixels, so overlapping content can also appear. The preview and its scopes are not a color-managed reference monitor.

## Privacy and safety

- The companion starts with remote control **paused**.
- USB binds to loopback; Wi-Fi only permits a selected private LAN subnet.
- A random pairing token is saved per Windows user and connection mode in `%LOCALAPPDATA%\GradeLink\pairing\` (outside the source folder). **New pairing** replaces the active mode’s token and revokes the old link. A missing or damaged key is regenerated.
- Pause/Stop, loss of focus and gesture timeout protect against unintended control; Stop also turns off preview.
- Workspace sampling idles when there is no active paired phone, and streaming is on demand.
- GradeLink does not include built-in telemetry or send project data to a cloud service.

Use an expendable project for initial testing. Screen-coordinate mappings depend on the correct Resolve window, page and panel.

Keep pairing key files, pairing URLs, QR codes, `calibration.json`, `workspace.json`, `shortcuts.json`, exported profiles and local logs private. Never upload them to a public repository. See [SECURITY.md](SECURITY.md) for the complete security model and reporting guidance.

## Build from source

Extract the entire source ZIP into a writable folder. On Windows, double-click **Build GradeLink.bat**. Choose **1** for the portable app or **2** to also build the installer. The menu looks for Python 3.12 through the Python launcher, then tries the python command. It runs the PowerShell build script with a process-only execution policy override. The script installs build dependencies in a local virtual environment and runs the tests. On success, the menu opens `build/release`.

To run the portable app, extract the entire portable ZIP and open `GradeLink.exe` inside its folder. Keep the supporting files beside the EXE. Android Platform-Tools are separate for USB use.

GradeLink's Windows build recipe produces a standalone portable application with PyInstaller and a user-level installer with Inno Setup.

**Build requirements:** 64-bit Windows, Python 3.10+ (3.12 recommended), internet access for build packages, and [Inno Setup 6.3+](https://jrsoftware.org/isinfo.php) for the setup EXE.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Build_Windows.ps1
```

For the portable application only:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Build_Windows.ps1 -PortableOnly
```

The execution-policy option applies to this process only. Review downloaded scripts before running them.

Builds are written to `build/release/` together with SHA-256 checksums. The included **Build Windows release** GitHub Actions workflow can also create these artifacts manually; it does not publish them automatically.

The generated Windows binaries are unsigned until a maintainer signs them. Test them with the [release checklist](docs/RELEASE_CHECKLIST.md) before publishing.

### Development and testing

```powershell
py -3 -m unittest discover -s tests -v
py -3 scripts/check_panel.py
```

The JavaScript check requires Node.js. To exercise the mobile UI in a real Chromium browser with a mock backend:

```powershell
py -3 -m pip install "playwright>=1.48,<2"
py -3 -m playwright install chromium
py -3 tests/browser_smoke.py
```

### Project structure

```text
GradeLink/
├── GradeLink App.pyw   Desktop launcher
├── gradelink.py       Windows bridge and HTTP server
├── panel.html         Mobile control panel
├── workspace.py       Workspace recognition
├── gradelink_usb.py   USB / ADB connection
├── app_paths.py       Resource and settings paths
├── assets/            App artwork
├── installer/         Windows installer definition
├── scripts/           Development utilities
├── tests/             Automated tests
├── docs/              Security and release guides
└── .github/workflows/  CI and Windows artifact builds
```

## Settings & upgrades

Source mode stores calibration and desktop settings beside the application. Packaged mode uses `%LOCALAPPDATA%\GradeLink\data`. To migrate, close GradeLink, copy your old `calibration.json`, `workspace.json` and `shortcuts.json` into the applicable location, and recheck your mappings. Decks, macros, favorites and mobile preferences are saved locally in the phone browser per address.

## Contributing

Contributions, bug reports and feedback are welcome.

- Check the [contribution guide](CONTRIBUTING.md) before submitting code.
- Include your GradeLink, Resolve, Windows and Android/browser versions when reporting a bug.
- Use sanitized screenshots and a test project; never post a private pairing link.
- Read the [changelog](CHANGELOG.md) for version history.

For maintainers preparing the first public repository, see [Publishing on GitHub](docs/PUBLISH_TO_GITHUB.md).

## License

GradeLink source code is available under the [MIT License](LICENSE). Optional third-party packages and bundled runtime components retain their respective licenses.

GradeLink is an independent project and is not affiliated with, sponsored by or endorsed by Blackmagic Design. DaVinci Resolve is referenced for compatibility.

<p align="center">
  <strong>Built for editors who want more control over their workflow.</strong>
</p>
