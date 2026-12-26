# VeyrionOS — Apps, Security, Updates (plan, 2026-12-26)

## Honest status of v0.1
- Apps: BusyBox command-line applets + our `veyrion` commands only.
  No GUI apps, no browser, no package manager; .deb/.rpm do not install
  (musl base, no glibc). Static x86_64 binaries may run.
- Security: live ISO runs from RAM and is wiped on reboot, and no network
  services listen by default — but it is root-only with no password, no
  firewall, no disk encryption, unsigned bootloader/kernel (no Secure Boot
  chain), and no updates. It is a foundation test, not a daily system.
- Updates: none. A new ISO replaces the old one.

## Apps plan (v0.2+)
Recommended: adopt Alpine's `apk` package manager and musl package ecosystem
(thousands of maintained packages: browser, media, dev tools) with our own
signed Veyrion repository on top for the shell and our apps, plus a
macOS-App-Store-like store UI written by us. Alternative — writing our own
package manager from scratch — means maintaining every package ourselves.
Ahmed's Flutter apps (Sarfti, Makhba) can ship as Linux desktop builds in
our repository. Windows apps would need Wine (later, optional); Android
apps are out of scope.

## Switchable package manager (Ahmed's idea, approved 2026-12-26)
Package managers cannot simply be swapped on one root filesystem: apt, apk,
pacman and dnf each own the same /usr tree with incompatible databases,
libraries (glibc vs musl) and signing. Running several natively side by
side corrupts the system. The workable design that gives the user real
choice:
- **System core**: apk only, locked, updated as signed A/B images — the
  user can never break the base system with a package conflict.
- **Apps layer, switchable**: one Veyrion Store and one `vpkg` command with
  selectable backends per app or as a default in Settings:
  Veyrion repo (apk), Flatpak, Nix, and Distrobox containers that provide
  real apt (Debian/Ubuntu), pacman (Arch) and dnf (Fedora) environments
  whose GUI apps appear in the Dock like native apps.
  Example: `vpkg install firefox --from flatpak|nix|debian|veyrion`.
- Each installed app shows its source badge in the store and Launchpad.
- Alternative rejected for now: separate ISO editions per package manager
  (apk/apt/pacman bases) triples maintenance, testing and security work.

## Android apps (Ahmed asked 2026-12-26)
Alpine `apk` packages and Android `.apk` files share only the extension;
they are unrelated formats and neither installs the other. Android support
route: Waydroid (LineageOS container on Wayland) as an optional store
backend — double-clicking an Android APK installs it there, icons appear
in Launchpad/Dock. Needs kernel binder/binderfs (requested for v0.1
config). Limits: ARM-only apps need translation layers with licensing
issues, Google Play services via microG, banking/DRM/anti-cheat apps may
refuse. Ahmed's own Flutter apps are better as native Linux builds.
Integration goal (Ahmed asked 2026-12-26): Waydroid must feel native —
it shares the host kernel, so Wi-Fi/Ethernet, GPU, audio and input all use
VeyrionOS's own drivers; Android traffic passes through the host network
(NAT bridge) and host firewall/VPN. Preconfigure it in the system:
double-click APK install, Launchpad/Dock icons, notifications, shared
Downloads folder and clipboard, start-on-demand, Android section in
Settings, updates delivered with system updates.

## Security plan (v0.2+)
- Normal user account (not root), password login, doas/sudo, lock screen.
- nftables firewall, deny incoming by default; no telemetry.
- Kernel hardening config (stack protector, KASLR, strict RWX, fortify,
  init-on-alloc, CPU mitigations, AppArmor) — requested already for v0.1.
- Signed packages and signed system images; checksums published.
- LUKS2 full-disk encryption in the installer; Secure Boot signing later
  (needs key enrollment on the user's machine).
- App sandboxing (bubblewrap/AppArmor profiles) for store apps.

## Updates plan
- System: A/B atomic image updates like macOS/ChromeOS — download a signed
  new system image, verify signature, reboot into it, automatic rollback
  if boot fails. User files live on a separate partition and are untouched.
- Apps: updated separately through the store/package manager.
- Kernel follows the LTS branch; security updates checked automatically
  and surfaced in the menu bar; delta downloads later to shrink size.
- Hosting at zero cost to Ahmed first: GitHub Releases for ISOs/packages.
- One fixed Veyrion signing key (like his app signing key); the private
  key stays with Ahmed, never published.
