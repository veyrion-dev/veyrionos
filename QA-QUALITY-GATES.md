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

## App crash gate (Ahmed, 2026-12-26)
While building, verify apps do not crash or fail to run. Before delivery,
launch every app/feature in the graphical QEMU session one by one,
perform a real action inside each (open a folder, change a setting,
type and save text, search/install a package, run a terminal command),
screenshot each, scan session logs for crashes/tracebacks, fix and
retest any failure, then rerun the whole set a second time. The report
states per app what was tried and any crash found and fixed.

## Hardware coverage with one laptop (Ahmed, 2026-12-26)
Ahmed has only his E6540, so coverage comes from layers, not one
device: QEMU hardware matrix (BIOS/UEFI, virtio/Bochs/QXL graphics,
varied RAM/resolutions/storage), broad built-in kernel drivers plus
firmware, ACPI/UEFI standards compliance, CI boot tests per release,
safe-graphics fallback boot option, installer hardware check, opt-in
anonymous hardware reports from beta testers, a public certified-
hardware list, and community testing rounds before stable. No claim of
"works on all devices" — only tested classes, honestly listed.

## Standards commitment (Ahmed, 2026-12-26)
VeyrionOS commits to well-known standards: UEFI/BIOS boot, ACPI,
AHCI/NVMe storage, USB xHCI, Intel HDA audio, DRM/KMS graphics,
standard networking. Minimum spec target: x86_64, 4 GB RAM (2 GB
light), 20 GB storage, KMS-capable graphics. A standards-compliant
device meeting the minimum should boot and run the core system;
full feature support (Wi-Fi, hybrid GPU, suspend, fingerprint) still
depends on specific drivers/firmware and firmware quality, and is
reported honestly per device class.
