# VeyrionOS — What is missing for daily use (2026-12-26)

## v0.1 (building): foundation only
Kernel + BusyBox/musl + our init, live ISO, terminal. Not installable,
no GUI, no Wi-Fi, no user account, no updates. Proves the base boots.

## v0.2: macOS-like desktop (approved, starts right after v0.1)
- Wayland desktop: menu bar, Dock, Spotlight, Launchpad, Control Center,
  Mission Control, Files, Terminal, Settings, login/lock screen.
- Arabic + English UI, Arabic fonts/keyboard, dark/light mode.
- Sound (PipeWire), notifications, screenshots, clipboard, multi-monitor.
- Veyrion Store + `vpkg` (switchable package sources, phased).
- Normal user account with password; firewall on by default.

## v0.3: installable daily candidate
- Installer: partitioning, dual-boot with Windows, UEFI+BIOS bootloader,
  user creation, timezone/locale, LUKS2 encryption option, recovery entry.
- Persistent home, swap, suspend/resume, battery/power management.
- Hardware: Intel/AMD/NVIDIA graphics (Mesa + proprietary where licensed),
  Wi-Fi/Bluetooth firmware, touchpad gestures, webcam, printers (CUPS),
  brightness/volume keys, external displays, HiDPI scaling.
- Core apps: browser with fast security updates, mail, LibreOffice, PDF,
  media player + codecs, photos, archive manager, text editor.
- Network manager UI (Wi-Fi, VPN, captive portals), file sharing.
- Signed A/B system updates with rollback; app updates via store.
- Backups/snapshots and a recovery mode that actually restores.

## v1.0: trustworthy daily system
- Secure Boot signing, full-disk encryption by default option, app
  sandboxing, permission prompts (camera/mic/location like macOS).
- Tested on real laptops/desktops (not only QEMU): Wi-Fi, sleep, audio,
  GPU, battery life measured.
- Release infrastructure: CI builds, signing key custody, stable/beta
  channels, security update cadence, download page + Arabic install guide,
  issue tracker, GPL source compliance.
- Migration help (import files/bookmarks), accessibility basics.

## Biggest risks / hardest parts
1. Real-hardware drivers and firmware (Wi-Fi, NVIDIA, suspend) — needs
   testing on actual machines; QEMU success does not prove laptop success.
2. Installer safety: partitioning/dual-boot must never eat user data.
3. Browser and security update speed: a daily system lives or dies by it.
4. Signing/hosting infrastructure kept at zero cost to Ahmed.

## Core bundle approved by Ahmed (2026-12-26)
On top of the planned v0.3 work, Ahmed approved adding the whole core
bundle from the gap list: mature store (screenshots, ratings, app
updates), system snapshots/restore, automatic user backups,
accessibility (screen reader, magnifier, high contrast, on-screen
keyboard), screenshot/screen recording tool, clipboard history, and a
recovery mode from the boot menu. Sequenced into v0.2.x/v0.3 by
dependency; each passes the app crash gate before delivery.

## Windows-inspired features chosen by Ahmed (2026-12-26)
From the Windows gap list Ahmed chose: 1 Task Manager, 2 Snap
Layouts, 3 automatic disk cleanup (Storage Sense-like), 4 Device
Manager + troubleshooters, 5 Arabic/English voice typing, 6 Phone
Link-like mobile integration, 9 indexed instant search, 10 thumbnail
previews, 11 smart battery saver, 12 easy LAN file/printer sharing,
14 PowerToys-like utilities (color picker, bulk rename, OCR from
image). Sequenced into v0.2.x/v0.3 with the app crash gate.

## Veyrion Utilities (Ahmed, 2026-12-26)
Ahmed asked for the standard utility tools any OS needs. Building as a
separate Python+GTK4 pack: calculator, unit converter, password
generator, file checksum, color picker, bulk rename, disk usage
analyzer, timer/stopwatch, font viewer, character map. Logic-tested;
integrated into the desktop/store after v0.2 delivery.
Ahmed added built-in media apps to the pack (2026-12-26): image
viewer, video player, and music player.
