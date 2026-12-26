# Veyrion Utilities — test results

Date: 2026-12-26

## Automated logic tests

Command: `python3 tests/test_utilities.py`

Result: **15 tests ran, all passed (OK)**.

Covered with real assertions:
- Calculator arithmetic/functions and rejection of code execution.
- Unit conversions: mile/km, Celsius/Fahrenheit/Kelvin, GiB/MiB, km/h to m/s.
- Password length, character classes, entropy estimate, invalid selection.
- SHA256 of known text and a real temporary file; match/mismatch compare.
- Color HEX/RGB/HSL parsing and round trips.
- Bulk rename preview, duplicate-target rejection, and actual renaming in a
  temporary directory.
- Disk scan ordering/total and human-readable sizes in a temporary directory.
- Stopwatch/countdown with a fake clock: lap, pause, finish, formatting.
- Font `fc-list` parsing/filtering and non-empty font list/fallback.
- Character search by Unicode name and codepoint info.
- Image gallery folder listing, next/previous wrap, zoom clamp, rotation.
- Video sidecar subtitle discovery and playback state (toggle, seek clamp,
  progress, volume clamp, time formatting).
- Music playlist next/previous history, repeat wrap, shuffle changes track,
  folder cover art, and embedded ID3 APIC extraction from a synthetic tag.
- All 13 tools import without GTK, are executable, and have `.desktop` and
  SVG icon files.

## Other checks

- `python3 -m py_compile apps/*.py tests/test_utilities.py` — passed.
- Every app `--version` runs headlessly without importing GTK — passed (13/13).
- All 13 SVG icons parse as XML; all 13 `.desktop` files parse with
  `Type=Application`.
- `install.sh` was run into a temporary prefix: 13 commands, 13 desktop
  entries and 13 icons installed; installed calculator `--version` ran.

## Not graphically tested (honest limits)

- The build host has no PyGObject/GTK4 (`gi` module missing) and no graphical
  session was used, so windows were **not** opened or screenshot-verified.
- Real image rendering, video/audio playback with real media files, subtitle
  rendering, fullscreen, clipboard and cover-art display still need a
  graphical VeyrionOS/QEMU session test with sample media.
- Video sidecar subtitles are discovered and reported; rendering depends on
  the GTK4/GStreamer media backend and is unproven.
