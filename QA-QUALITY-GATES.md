# VeyrionOS quality gates (Ahmed's standing rule, 2026-12-26)

Ahmed: take the time needed, quality over speed. After every build stage,
research the errors distros commonly hit, verify each built piece is
error-free, and after building a group of tools re-verify the whole group
again. When finished, upload the distro to GitHub.

## Per-component gate
- Build from clean state with pinned versions + checksum verification.
- Run the component's own tests; check logs for warnings, not only errors.
- Shell scripts: shellcheck-style review, `sh -n`, test failure paths.

## Per-release gate
- QEMU boot: BIOS and UEFI, serial + graphical, real commands executed.
- Regression: re-run previous stage's checks after adding new tools.
- Known distro pitfalls checklist: Secure Boot refusal, Wi-Fi firmware
  missing, hybrid GPU black screen, suspend/resume failure, audio routing,
  dual-boot clock skew (RTC local vs UTC), NTFS dirty flag, HiDPI scaling,
  Arabic RTL/font rendering, package conflicts, update rollback, installer
  data-loss paths, timezone/locale, touchpad gestures, battery drain.
- Real hardware: Dell Latitude E6540 checklist (boot, keyboard, touchpad,
  Wi-Fi, audio, brightness, suspend, battery) before calling it proven.
- Honest report: what was tested, what failed, what remains untested.
  "Error-free" means no known errors in tested paths, never a guarantee.

## GitHub release gate
- Source repo (text) via grouped snapshot; workflow files via web UI
  (connector has no workflow permission); ISO as a Release asset with
  SHA256SUMS, never as a repo file. No secrets, no device identifiers.
- README states exactly what the release is and is not; GPL compliance.
- Verify repo/release links and asset sizes/hashes after upload.
