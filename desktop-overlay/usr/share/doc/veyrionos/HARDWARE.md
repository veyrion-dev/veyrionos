# Certified hardware (honest list)

## Proven in QEMU (2026-12-26)
- BIOS and UEFI live boot, virtio-gpu/Bochs/QXL/simpledrm graphics,
  virtio keyboard/tablet, e1000 networking + DHCP, Intel HDA audio
  (PipeWire), NVMe/AHCI virtual disks, installer erase/dual-boot/
  LUKS2 on virtual disks.

## Target, not yet proven on real hardware
- Dell Latitude E6540 (i7-4600M, Intel HD 4600 + AMD HD 8790M,
  8GB RAM): kernel carries i915/radeon/amdgpu-SI, iwlwifi/ath9k/
  b43/brcmfmac, HDA, Dell platform drivers and firmware, but the
  machine itself has not been boot-tested yet. Wi-Fi card model
  still unidentified.

## Minimum spec target
x86_64, 4GB RAM (2GB light), 20GB storage, KMS-capable graphics,
UEFI or BIOS, AHCI/NVMe, USB xHCI, HDA audio. Standards-compliant
devices should boot the core system; Wi-Fi/hybrid-GPU/suspend/
fingerprint depend on specific drivers and firmware.

No device is claimed "certified" until it passes the real-hardware
checklist (boot, keyboard, touchpad, Wi-Fi, audio, brightness,
suspend, battery) recorded in QA-QUALITY-GATES.md.
