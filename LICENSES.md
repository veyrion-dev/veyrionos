# Licenses

- **Linux kernel 6.18.71** — GPL-2.0-only. Source: https://www.kernel.org
  (exact tarball + SHA256 pinned in `build.sh`).
- **BusyBox 1.38.0** — GPL-2.0-only. Source: https://busybox.net
  (exact tarball + SHA256 pinned in `build.sh`).
- **musl libc** (statically linked into BusyBox) — MIT.
  Source: https://musl.libc.org
- **GRUB** (bootloader inside the ISO) — GPL-3.0-or-later.
  Source: https://www.gnu.org/software/grub/
- **VeyrionOS scripts** (init, commands, build.sh, configs, docs) —
  MIT, Copyright (c) 2026 Ahmed Hamada (veyrion-dev). See `LICENSE`.

The ISO is a binary distribution of the above; corresponding source is
available from the upstream URLs above at the pinned versions, plus this
repository for the VeyrionOS-specific parts.
