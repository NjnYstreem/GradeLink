# Contributing to GradeLink

Thanks for helping improve GradeLink.

- Discuss large UI changes, platform integrations and architectural changes in an issue first.
- Keep the mobile panel lightweight: avoid external assets and unnecessary continuous background work.
- Test additions both in portrait and landscape, and respect larger tap targets where possible.
- Do not hard-code a private address, pairing token, keyboard profile or screen calibration.
- Maintain default paused behavior, local-only binding, token checks, focus validation and drag release safeguards.
- Update documentation and tests when adding or changing commands.
- Run `python -m unittest discover -s tests -v` and `python scripts/check_panel.py`.
- Run the optional browser test before changing panel layout or interaction.
- For actual Device/Resolve tests, use the manual checklist and expendable projects.

Open a pull request with a description, testing notes and known limitations. Do not upload calibration files, ADB binaries, private settings or unpublished footage. By contributing source code, you agree to offer that contribution under the project's MIT license.
