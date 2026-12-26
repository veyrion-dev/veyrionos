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
