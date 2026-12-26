# VeyrionOS target test hardware (Ahmed's laptop, from his photos 2026-12-26)

- Dell Latitude E6540
- CPU: Intel Core i7-4600M @ 2.90 GHz (x86_64, Haswell)
- RAM: 8 GB DDR3
- GPU: Intel HD Graphics 4600 + AMD Radeon HD 8790M 2 GB (switchable)
- Storage: 256 GB SSD (238 GB usable, ~118 GB used by Windows)
- OS now: Windows 64-bit, Arabic UI; no touch/pen
- Wi-Fi card: not yet identified (E6540 shipped with Intel or Dell/Broadcom
  cards — identify before promising Wi-Fi support)

## Implications
- Strong Linux candidate: i915 graphics, Intel Ethernet (e1000e), Dell
  platform drivers are mature in the kernel.
- Use Intel GPU as primary desktop GPU; AMD HD 8790M (GCN1) via radeon /
  amdgpu-SI for offload; needs AMD firmware blobs in the rootfs.
- 8 GB RAM is enough for the macOS-like desktop; add zram swap.
- ~120 GB free on the SSD leaves room for a later dual-boot install
  (60–80 GB) without touching Windows — installer phase only, with backup.
- UEFI with Secure Boot; unsigned ISO may need Secure Boot disabled for
  the v0.1 live USB test (Dell F12 one-time boot menu).
- Kernel config requested: i915, radeon, amdgpu-SI, dell-laptop/wmi,
  iwlwifi/iwlmvm, ath9k, b43/brcmfmac, e1000e, snd-hda-intel,
  sdhci-pci, ALPS touchpad, ACPI battery/AC.
