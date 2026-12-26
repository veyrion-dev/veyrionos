# VeyrionOS master plan (approved pieces as of 2026-12-26)

## v0.1 — Foundation (building now)
Vanilla Linux kernel compiled with our config (graphics/input/security
hardening, Dell E6540 drivers requested), BusyBox on musl, our own init,
macOS-style identity in name/banner only, bootable BIOS+UEFI ISO.
Gate: QEMU boot test with real commands + ISO boot test, error list,
then live-USB test on Ahmed's Dell Latitude E6540.

## v0.2 — macOS-like desktop (approved, starts immediately after v0.1)
Wayland + our own shell: glass menu bar, magnifying Dock, traffic-light
windows, Spotlight, Launchpad, Control Center, Mission Control,
Finder-like Files, Terminal, System-Settings-like Settings, login/lock
screen, dark/light, Arabic+English RTL. User account + password,
firewall, sound, notifications, screenshots, multi-monitor.
Veyrion Store + `vpkg` switchable package sources, phased:
our repo first, then Flatpak, Nix, Distrobox apt/pacman/dnf.
Android support (Ahmed approved adding it to the build, 2026-12-26):
Waydroid integrated natively — host drivers/network, double-click APK
install, Dock/Launchpad icons, notifications, shared Downloads/clipboard,
start-on-demand, Settings section. Kernel binder preparation starts in
v0.1; Waydroid itself lands with the desktop (v0.2/v0.3) and is tested
by installing and running a real Android app.

## v0.3 — Installable daily/office system
Installer with safe partitioning and Windows dual-boot, persistent home,
LUKS2 encryption, suspend/battery, Wi-Fi/Bluetooth/audio/printer drivers,
browser + LibreOffice + mail/calendar + meetings, signed A/B updates
with rollback, backups/snapshots, recovery mode.
Installer profiles: Daily, Office (approved). Gaming is low priority for
Ahmed by preference (he likes indie/small games up to ~10 GB; not a
device limitation): no heavy gaming profile;
light optional support via the store (Steam/Proton) later.

## v1.0 — Trustworthy release
Secure Boot signing, app sandboxing + permission prompts, proven on real
hardware, CI builds, stable/beta channels, security cadence, download
page, Arabic install guide, GPL compliance, issue tracker.

## Explicitly not promised
Apple assets/branding, native Windows/Android apps, kernel anti-cheat
games (Valorant/Fortnite class), modern AAA gaming on the E6540.

## Language architecture (approved by Ahmed, 2026-12-26)
- C: kernel, BusyBox, drivers, Mesa/Wayland/labwc (upstream, built from source).
- Shell: init and build/session scripts.
- Python + GTK: Veyrion shell UI (menu bar, Dock, Spotlight), Files,
  Settings, Editor, Store UI; fast iteration on the macOS-like look.
- Rust: security-critical core from v0.3 — installer (partitioning),
  signed A/B update engine and signature verification, `vpkg` engine,
  privileged network/security helpers, and a future own init/service
  manager. Memory safety and small static musl binaries; the Python UI
  calls these engines.
- Dart/Flutter: Ahmed's apps (Sarfti, Makhba) in the Veyrion store,
  not the system itself.

## Live session (Ahmed, 2026-12-26)
Every ISO boots into a full live desktop from RAM so users can explore
before installing, like other distributions: "Try VeyrionOS" in the boot
menu, no disk changes, terminal rescue option kept. From v0.3 the
installer appears as an icon inside the live session; installing is
always an explicit choice, never the default boot path.

## Installer simplicity (Ahmed, 2026-12-26)
The v0.3 Rust installer must be simple for any user: a few screens in
Arabic/English, safe defaults, automatic detection of Windows with a
one-choice dual-boot option, a clearly warned erase-disk option,
user/password, auto timezone/keyboard, one encryption toggle, plain
progress, no partitioning jargon, advanced options hidden behind an
explicit button, backup reminder before any disk change, and a hardware
summary carried over from the live session. Recommended path = one
choice and install.

## v0.2 status (2026-12-26)
Built and QEMU-verified locally (not published): live desktop ISO
(~400 MiB), kernel 279/279 requested options, 174 modules, Alpine
apk/musl rootfs (321 signed packages), own GTK4 shell/apps, app set
run twice with screenshots and 0 tracebacks, ISO BIOS+UEFI live
desktop screenshots pass. Rust for sensitive parts from v0.3;
installer icon inside live session in v0.3. Real E6540/Wi-Fi/Waydroid
still unproven. See KNOWN-ISSUES.md v0.2 section.
