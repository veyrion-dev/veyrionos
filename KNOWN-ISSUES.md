# VeyrionOS 0.1 - known issues

## Fixed during the 0.1 build
- apt mirrors configured in the build VM hung; used archive.ubuntu.com.
- BusyBox+musl failed on missing kernel UAPI headers (linux/kd.h);
  fixed with `-idirafter /usr/include` (musl headers still win).
- Kernel config: virtio drivers needed VIRTIO_MENU, stack protector
  needed its parent option, SLUB_TINY blocked slab freelist hardening;
  PAGE_TABLE_ISOLATION/RETPOLINE are named MITIGATION_* in 6.18.
  Final config satisfies all 149 requested options, 0 modules.
- init duplicated the banner and spawned a competing serial shell when
  the serial port was already the primary console, garbling input.
  Fixed by reading /sys/class/tty/console/active. Re-tested: direct
  kernel, ISO BIOS, ISO UEFI, graphical VGA screenshot - all pass.

## Known limitations / remaining for real-hardware testing (Dell Latitude E6540)
- Root has NO password; live initramfs only; no installer, updates,
  package manager, firewall configuration, or signed Secure Boot
  (Secure Boot must be disabled to boot this ISO on real hardware).
- No Wi-Fi: CFG80211/MAC80211 and all Wi-Fi drivers are off, and no
  firmware blobs are included. Wired Ethernet (e1000/e1000e) + DHCP work.
- Graphics: DRM/KMS with virtio-gpu, Bochs, QXL, simpledrm and fbcon are
  built in, but Intel i915 and AMD radeon/amdgpu drivers are NOT, and no
  GPU firmware is included. On the E6540 expect the EFI/VGA framebuffer
  console only in v0.1; hybrid-GPU behaviour is untested.
- No audio (SND off), no Dell laptop/WMI extras, no SD-card MMC driver.
  ACPI battery/AC, ALPS PS/2 touchpad, USB HID/evdev are built in.
- Android/Waydroid prep: MEMFD_CREATE is on, but ANDROID_BINDER_IPC,
  binderfs, ashmem, PSI, namespaces and cgroups are off in this kernel;
  enable them in the v0.2 kernel rebuild.
- Arabic does not render on the Linux text console; banner is English.
- BusyBox builds with 44 upstream compiler warnings (none fatal);
  kernel builds with 0 warnings. QEMU log shows one harmless ACPI
  MMCONFIG message from the emulated bridge.
- Not yet tested: real hardware boot, suspend/resume, brightness,
  touchpad gestures, battery drain, dual-boot clock (RTC UTC vs local).

- Fixed after first delivery check: VGA console overlapped the figlet banner lines; replaced with a clean boxed banner, rebuilt ISO, re-ran direct/BIOS/UEFI QEMU tests (all pass) and re-shot the graphical boot.

## v0.2 (live desktop) - fixed during build
- Kernel config parents iteratively added (SOUND, DMI, RFKILL, Dell menu,
  etc.); ASHMEM does not exist in Linux 6.18 (memfd replaces it).
  Final: 279 requested options, 0 unsatisfied, 174 modules, 0 warnings.
- Initramfs lacked /proc,/sys,/dev; overlay files were mode 770 so user
  ahmed could not exec the session; FILE_LOCKING was missing so Wayland
  lockfiles all failed and labwc could not open its socket;
  gtk4-layer-shell needs LD_PRELOAD; shell was started twice (labwc
  autostart + startup script); lock screen used a non-existent
  PasswordEntry placeholder API; ping needed ping_group_range.
  All fixed and re-tested: full app set (Files, Settings, Editor, Store,
  Terminal, Spotlight, Launchpad, Control Center, Lock) run twice in
  QEMU with screenshots, 0 tracebacks in both runs.
- QEMU: DHCP + ping work; PipeWire/WirePlumber start and wpctl lists
  clients; apk DNS failed inside QEMU user-net in this environment, so
  live package install from the network is unproven here (vpkg search/
  install/remove are wired to apk; the rootfs itself was built from
  signature-verified Alpine packages).
- Not yet proven: real E6540 hardware (i915+AMD hybrid, Wi-Fi card still
  unidentified, suspend, battery, touchpad), Waydroid, Flatpak/Nix/
  Distrobox backends, Mission Control overview, Secure Boot (must stay
  off), installer (v0.3). Temporary password `veyrion` must be changed.

## v0.2.1 (visual polish) - fixed during build
- Letter icons replaced with drawn SVG icons expressing each app;
  transparent thin menu bar, wide glass Dock (magnification with
  neighbours, launch bounce, running dots), dark rounded panels,
  richer layered wallpaper, traffic-light hover symbols (XBM),
  Clear/Tinted glass setting, grouped Settings sidebar, Files quick
  preview pane, Arabic RTL boot via `veyrion.lang=ar`.
- Found and fixed while testing: dock window opaque full-width bar
  (transparent window class), home directory owned by root breaking
  caches, SIGALRM invalid for GLib unix signals (Control Center now
  SIGWINCH), shell single-instance id blocking the Arabic shell.
- Verified: two full QEMU app runs (Files, Settings, Editor, Store,
  Terminal, Spotlight, Launchpad, Control Center, Arabic, Lock),
  0 tracebacks both runs, screenshots inspected; ISO BIOS and UEFI
  boots reach the new desktop; Arabic RTL desktop screenshot taken.
  Dock hover magnification is implemented; QEMU mouse-move capture did
  not conclusively show the enlarged state. True backdrop blur is not
  available in labwc, so glass is simulated with translucency,
  gradients, borders and shadows. Not uploaded to GitHub (paused by
  Ahmed). E6540 real hardware still untested.

## v0.3 (QEMU-verified, E6540 untested)
- Installer proven in QEMU on virtual disks only: erase blank disk,
  dual-boot beside a fake Windows partition (file verified intact),
  LUKS2 encrypted erase + unlock + desktop boot. Dual mode needs
  existing free space (8GB+); it does not shrink Windows/NTFS.
- Encrypted installs boot via kernel/GRUB on the unencrypted ESP;
  BIOS grub-install is skipped for encrypted installs (UEFI only).
- Waydroid package + launcher shipped; `waydroid init` (~1GB image
  download, LXC/binder) not run in QEMU (user-net DNS + TCG limits),
  so no Android app is proven yet.
- Snap keybinds (Super+arrows) configured in labwc; not visually
  proven with keyboard input in QEMU yet.
- Launchpad utilities are below the first row (scrollable grid).
- Screenshot timing in automated tests lags one app; logs show
  0 tracebacks and grim/rsync/clipboard actions verified in-guest.
- Rust update/installer skeleton compiled+tested; real A/B delta
  updates not enabled. Flatpak/Nix/Distrobox/Shared Layer still
  design-only. Network package install in QEMU still unproven.
- Real hardware (E6540 hybrid GPU/Wi-Fi/suspend) untested;
  Secure Boot must stay off (unsigned ISO).
