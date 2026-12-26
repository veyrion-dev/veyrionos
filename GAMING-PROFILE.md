# VeyrionOS Gaming profile (2026-12-26)

Same base; installer profile like Daily/Work.

## What a gaming profile adds
- Steam + Proton (Windows games), Lutris, Heroic (Epic/GOG), MangoHud
  overlay, GameMode performance tuning, gamescope session option.
- Latest Mesa/kernel graphics stack, Vulkan, 32-bit game libraries.
  Note: Steam needs glibc/32-bit libs, so on our musl/apk core it runs
  via Flatpak or a Distrobox glibc environment (fits the switchable
  package design) rather than natively.
- Controllers: Xbox/PlayStation Bluetooth + USB, remapping.
- Performance mode in Control Center: CPU/GPU governor, effects off,
  FSR upscaling in Proton, low-latency audio.
- Emulators for retro games; cloud gaming in the browser as fallback.

## Honest limits
- Anti-cheat: games with kernel anti-cheat (Valorant/Vanguard, Fortnite,
  many competitive titles) generally do not run on Linux at all.
- Ahmed's E6540 (i7-4600M, HD 4600, AMD HD 8790M 2 GB, 8 GB RAM):
  good for indie, retro/emulation, Minecraft, older AAA and esports
  titles at low settings; not modern AAA. Heat/battery: play plugged in.
- Gaming wants bleeding-edge drivers; Work wants stability — separate
  update channels per profile solve the conflict.
