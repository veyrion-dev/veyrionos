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

## v0.4 (daily/office, QEMU-verified, E6540 untested)
- 227 signed Alpine packages added (Firefox 161, LibreOffice 25.8
  + Arabic lang, Thunderbird, Evince, Flatpak, BlueZ, CUPS,
  Tesseract ara+eng, Orca, mpv...); rootfs 631 packages, ISO
  ~892MiB. Packages were downloaded on the build host and installed
  with `apk --no-network` (apk verifies signatures) because chroot
  DNS does not work in the build cell. `oils-for-unix-binsh` had to
  be excluded (conflicts with busybox-binsh as /bin/sh provider).
- LibreOffice needs `/etc/ld-musl-x86_64.path` to include
  `/usr/lib/libreoffice/program`; the file must be world-readable
  (mode 644) or every dynamically linked program fails for the
  desktop user with "Permission denied" loading libraries. Both
  fixed and re-tested.
- Flatpak is installed and `vpkg --from=flatpak` is wired, but
  adding the Flathub remote failed in QEMU user-net (no working
  DNS), so no Flatpak app install is proven yet.
- Waydroid: `waydroid status` works; `waydroid init` needs root
  and a ~1GB image download, not run in QEMU. No Android app proven.
- Voice typing: recording works; no offline Arabic/English speech
  recognition model is packaged yet (no whisper-cpp/vosk model in
  Alpine). OCR (Tesseract ara+eng) is the working half.
- Mission Control is an honest overview (running apps + workspace
  switching via labwc keys), not a live window-thumbnail compositor
  view. Phone link is LAN file sharing/upload, not KDE Connect.
- Signed delta updates are a tested prototype with test keys only;
  production A/B updates, Nix/Distrobox backends and Shared Layer
  emulation remain unenabled. Shared Layer measurement: only
  2.0MiB duplicate copies inside the apk rootfs.
- Screenshot timing lags heavy apps (Firefox/LibreOffice/Thunderbird
  under TCG); logs + in-guest actions confirm they ran.
- Real E6540 hardware still untested; Secure Boot must stay off.

## v0.5 (complete the rest, except real-hardware test)
Proven:
- Flatpak: Flathub user remote + org.gnome.Calculator 51.1 installed
  in isolated overlay experiment (GNOME runtime ~1.1GB installed);
  binary ran headless from runtime files. In-guest `flatpak list`
  works; Calculator is NOT pre-seeded in the ISO (size), and QEMU
  user-net DNS blocks remote-add in-guest (flatpak-remote-rc=1).
- Nix 2.31.5 binary runs in guest (nix-rc=0) via manual extract of
  signed apk + liblowdown.so.4->.so.5 shim; Alpine 3.25 nix package
  itself is broken (so:liblowdown.so.4 unsatisfiable). Trivial nix
  build proven in experiment; nixpkgs#hello not proven (host xattr).
- Distrobox/podman installed; `distrobox list` rc=0 in guest after
  mounting cgroup2 in init; podman container run + distrobox create
  proven in experiment with local Alpine image. Debian image pull
  failed (TLS timeout to registry-1.docker.io; retry needs approval),
  so Debian/apt GUI apps are NOT proven.
- Waydroid: status works; init not proven (no binder on build host,
  ~1.04GB download; kernel has binder/binderfs). No Android app proven.
- A/B delta updates: Rust engine, 6 unit + 59 integration tests pass
  (delta-only fetch, tamper/wrong-key rejection, rollback after 3
  boot failures, promotion). Test keys only; production key with Ahmed.
- Sandbox: bubblewrap default-deny proven (host fixtures + in-guest
  sandbox-ran rc=0); camera/mic were fixture files, portals not covered.
- Secure Boot: PK/KEK/db test hierarchy, sbsign/sbverify, OVMF boot
  with our keys; unsigned/tampered rejected. ISO itself unsigned.
- NTFS shrink: ntfsresize proven on synthetic image (payload identical
  after shrink); installer opt-in --shrink-ntfs, real Windows partition
  (BitLocker/hibernation/dirty) untested; schedules chkdsk.
- Voice: whisper.cpp on musl proven, English transcript exact on human
  sample; Arabic with tiny model largely unintelligible; model not in
  ISO (download on first use).
- Store mature (catalog/screenshots/incremental size/duplicate warning/
  source badges), permissions/updates/secureboot/first-login/mission
  apps, docs (Arabic install guide, hardware list, download page).
- QEMU app gate: 41 markers, 0 tracebacks, two full runs (run 2 after
  fixing nix deps, sandbox /bin bind, cgroup2 mount). ISO BIOS+UEFI
  boot screenshots clean. Some app screenshots mistimed/black under
  TCG; logs/in-guest actions are the evidence.
Fixed during v0.5 completion: build script skipped v0.5 packages when
firefox already present; noarch container-libs/distrobox needed direct
file install; nix missing gc/cpuid/boost/git2/llhttp libs; sandbox
could not exec sh (/bin not bound); podman "Cgroups v1 not supported"
(no cgroup2 mount in init).
Still not proven: real E6540 hardware, Waydroid Android app, Debian
container apps, production signing keys, Arabic dictation quality.

## v0.5.1 (desktop gaps vs KDE/GNOME) — see DESKTOP-GAPS.md
- Added: separate Bluetooth/sound menu-bar icons with live state,
  V-logo system menu, per-app File/Edit/View/Window/Help menus,
  editable keyboard shortcuts UI (writes user rc.xml, next login),
  night light + scheduled dark mode, 6 selectable wallpapers,
  settings search, always-on-top/omnipresent/workspace keybinds,
  hot corners (toggleable), Launchpad recent/favorites, lock-screen
  notification history, scheduled-backup UI, clearer permissions UI,
  local Arabic/English assistant (typed commands proven; voice needs
  whisper model download + real microphone, not Siri).
- Still limits: no desktop widgets/plasmoids, no KDE Activities,
  no session restore, no full phone link (LAN sharing only), no
  scheduled Do Not Disturb UI, multi-monitor/HDR/ICC unproven,
  no built-in remote desktop, no downloadable themes. Hot corners
  and night overlay are layer-shell surfaces; pointer behaviour on
  real hardware untested. Wallpaper/shortcut changes apply at next
  login. E6540 real hardware still untested.
- Themes/wallpapers: 6 full themes + 6 own 3840x2160 SVG wallpapers
  (gradients/waves/Arabic geometry/glass), preview + instant saved
  switching from Settings, proven by QEMU screenshots per theme.
