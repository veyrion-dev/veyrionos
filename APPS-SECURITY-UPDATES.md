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

## Delta updates (Ahmed asked 2026-12-26, adopted)
System updates must not require downloading the whole image. The Rust
A/B update engine (v0.3) will use chunk-based deltas, like Android OTA:
the signed update manifest lists content-defined chunks with hashes;
the client downloads only chunks that changed since its current image,
reconstructs the new image locally, verifies the whole-image hash and
signature, then reboots into the inactive slot with automatic rollback
on boot failure. A full image remains the fallback when no delta path
exists. App updates are already incremental: apk installs only changed
packages, Flatpak uses OSTree static deltas, Nix fetches only missing
store paths.

## Mirrors
A mirror is an identical copy of the package repository/ISO hosted in
another place. Benefits: faster downloads near the user, availability
if the main host is down, and load sharing. Safety comes from signed
manifests/packages, so a tampered mirror cannot inject software; the
client verifies signatures and hashes regardless of source. VeyrionOS
starts with GitHub Releases as the single zero-cost host; mirrors are
added when the user base grows, with `vpkg`/updater picking the fastest
reachable mirror and falling back automatically.

## Shared libraries and honest sizes (Ahmed, 2026-12-26)
Apps from the same source share libraries instead of duplicating them:
the Veyrion apk repo installs shared libs once in /usr/lib with
dependency resolution; Flatpak apps share runtimes and OSTree
deduplicates identical files; Nix shares identical store paths;
Distrobox apps in one container share that container's libraries.
Duplication happens mainly across different sources or runtime
versions. The store therefore shows the real incremental download size
(given what is already installed), prefers a source whose libraries are
already present, and warns before installing a second copy of the same
app from another source.

## Cross-manager sharing (Ahmed's idea, 2026-12-26)
Ahmed proposed one shared copy (e.g. Python) borrowed by all package
managers, like Rust borrowing: one owner, many readers. Direct sharing
between managers is unsafe in general — different libc (glibc vs musl),
versions, paths, patches and database ownership mean apt's Python is
not interchangeable with apk's. Adopted partial version:
- A Veyrion-owned shared runtime layer (Python, Node, Java) lent
  read-only to backends that can use it; Veyrion updates it once.
- Filesystem-level deduplication (reflinks/hardlinks, btrfs dedup) so
  identical files across managers occupy disk once, transparently.
- Store preference for sources whose libraries already exist.

## Package emulation/translation layer (Ahmed's idea, 2026-12-26)
Ahmed proposed: download the base package once, and an emulation layer
presents it to each package manager in the form it expects. Assessment:
converting package format/metadata is easy; making binaries run across
glibc/musl, paths and versions is the hard part. Feasible scoped
version to prototype in v0.3 for common runtimes we control (Python,
Node, Java): Veyrion-owned shared runtime + virtual package
registration in each manager's database (so apt believes python3 is
installed) + bind-mounted expected paths + gcompat where glibc
binaries must run on musl. Not promised universally: maintainer
scripts, version skew and subtle ABI breaks make a general translator
a testing matrix we will not fake. Prototype must prove real apps run
before any claim.

Clarification (Ahmed, 2026-12-26): Python was only an example. The
sharing/emulation principle is general — any common package, runtime
or library that multiple managers need — applied wherever testing
proves it safe, starting with the most duplicated ones.

## Approved: Veyrion Shared Layer (Ahmed, 2026-12-26)
Ahmed approved merging his two ideas into one Shared Layer:
1. Filesystem deduplication from day one.
2. Shared packages/runtimes owned and updated once by Veyrion
   (borrowing model), starting with the most duplicated by measurement.
3. Emulation layer presenting each shared package to every manager in
   its expected form (virtual registration, bound paths, gcompat).
4. Store shows real incremental size and prefers the cheapest source.
Prototype in v0.3 with the Debian environment; success = real apps run
and update unbroken with measured savings; only tested packages join
the approved list.

## Update cadence (Ahmed, 2026-12-26)
Monthly stable feature/system releases; security updates ship
immediately when needed, never waiting for the monthly train. Channels:
stable for everyone, beta for early testers, nightly for development.
Automatic check + menu-bar notice, background delta download, user
deferral, metered-connection awareness, snapshot before system update,
automatic rollback on boot failure.
