# Publish GradeLink on GitHub

1. Read README, LICENSE and SECURITY. MIT is the proposed open-source license; check the copyright holder field and adjust it if desired.
2. Use this clean source folder, not your everyday GradeLink folder. The clean source folder has no personal calibration, screen samples, user shortcut file or ADB binaries.
3. Create a new GitHub repository named GradeLink, select Public, and leave README, license and gitignore initialization unchecked because this folder includes them already.
4. Open Git Bash or PowerShell in the extracted source folder, then:

```sh
git init -b main
git add .
git status
git diff --cached --stat
git commit -m "Release GradeLink 1.0.1 source"
git remote add origin https://github.com/YOUR_USERNAME/GradeLink.git
git push -u origin main
```

Replace YOUR_USERNAME. Authenticate through GitHub's normal Git credential flow. Review the staged file list before committing; never paste a personal token into code or a remote URL. Keep the initial upload clean.

5. In GitHub Actions, wait for GradeLink checks. If tests fail, address the failures before publishing compiled artifacts.
6. Run **Build Windows release** manually. Download the artifact with the portable ZIP, setup EXE and hashes.
7. Test the actual build with the checklist in this repository. Then create Release tag `v1.0.1` and attach the verified package(s) and their SHA-256 files. Don't include user settings or actual pairing links.

Suggested repository description:

> Lightweight, open-source mobile control surface for DaVinci Resolve on Windows. USB or private Wi-Fi, color wheels, editing decks, macros and preview.

Suggested topics: davinci-resolve, color-grading, video-editing, android, tkinter, python, control-surface, windows.
