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
