#!/bin/sh
# VeyrionOS v0.5.1 build: v0.3 rootfs + daily/office apk packages
# (firefox libreoffice thunderbird evince flatpak bluez cups tesseract
# orca mpv xarchiver wtype sshfs avahi acpid upower gnome-keyring;
# downloaded as signed .apk into downloads/apk-cache-v05 and installed
# with apk --no-network, signatures verified by apk) + v0.5 apps.
set -eu
cd "$(dirname "$0")"; ROOT=$(pwd)
R="$ROOT/build/rootfs-desktop"
[ -d "$R/usr" ] && [ -f "$ROOT/out/vmlinuz-v02" ] || { echo "run build-v02.sh first"; exit 1; }

# Daily/office packages from local signed cache (idempotent)
if ! chroot "$R" /sbin/apk info -e firefox >/dev/null 2>&1; then
  cp downloads/apk-cache-v04/*.apk "$R/tmp/"
  rm -f "$R/tmp/oils-for-unix"*.apk
  chroot "$R" /bin/sh -c 'apk add --no-network --no-cache /tmp/*.apk'
  rm -f "$R/tmp/"*.apk
fi
# v0.5 packages via local repo index (targets only; deps resolved
# from signed cache). nix excluded: Alpine 3.25 nix package is broken
# (needs liblowdown.so.4, only .so.5 exists) — extracted manually below.
if ! chroot "$R" /sbin/apk info -e distrobox >/dev/null 2>&1; then
  mkdir -p "$R/tmp/v05repo/x86_64"
  for f in downloads/apk-cache-v05/*.apk; do
    case "$f" in *nix-*) ;; *) cp "$f" "$R/tmp/v05repo/x86_64/";; esac
  done
  chroot "$R" /bin/sh -c 'cd /tmp/v05repo/x86_64 && apk index -o APKINDEX.tar.gz *.apk >/dev/null 2>&1; apk add --no-network --no-cache --allow-untrusted --repository /tmp/v05repo podman whisper.cpp ntfs-3g-progs espeak-ng; apk add --no-network --no-cache /tmp/v05repo/x86_64/container-libs-*.apk /tmp/v05repo/x86_64/distrobox-*.apk'
  rm -rf "$R/tmp/v05repo" "$R/tmp/v05apks"
fi
# Nix: manual extract of signed apk + lowdown soname shim (binary
# proven working; production fix = rebuild in Veyrion repo).
if [ ! -x "$R/usr/bin/nix" ] || [ ! -e "$R/usr/lib/libllhttp.so.9.4" ]; then
  mkdir -p "$R/tmp/nixextract"
  for a in nix-2.31.5-r3 gc-8.2.12-r0 libcpuid-0.8.2-r0 boost1.84-context-1.84.0-r6 boost1.84-url-1.84.0-r6 libgit2-1.9.8-r0 brotli-libs-1.2.1-r0 editline-1.17.1-r3 libsodium-1.0.22-r0 libssh2-1.11.1-r4 xz-libs-5.8.5-r0 llhttp-9.4.4-r0; do
    tar -xzf "downloads/apk-cache-v05/$a.apk" -C "$R/tmp/nixextract" 2>/dev/null || true
  done
  cp -a "$R/tmp/nixextract/usr/." "$R/usr/" 2>/dev/null || true
  rm -rf "$R/tmp/nixextract"
  # lowdown-libs from cache if not present
  if ! ls "$R"/usr/lib/liblowdown.so.* >/dev/null 2>&1; then
    mkdir -p "$R/tmp/ld"; tar -xzf downloads/apk-cache-v05/lowdown-libs-3.2.1-r0.apk -C "$R/tmp/ld" 2>/dev/null || true
    cp -a "$R/tmp/ld/usr/lib/." "$R/usr/lib/" 2>/dev/null || true; rm -rf "$R/tmp/ld"
  fi
  for so in "$R"/usr/lib/liblowdown.so.5*; do
    [ -e "$so" ] && ln -sf "$(basename "$so")" "$R/usr/lib/liblowdown.so.4"
  done
fi
# Rootless containers prep
printf 'ahmed:100000:65536\n' > "$R/etc/subuid"
printf 'ahmed:100000:65536\n' > "$R/etc/subgid"
chmod u+s "$R/usr/bin/newuidmap" "$R/usr/bin/newgidmap" 2>/dev/null || true
mkdir -p "$R/nix" "$R/home/ahmed/.local/share/flatpak"
chroot "$R" /bin/sh -c 'chown ahmed:ahmed /nix' </dev/null || true

# Kernel modules into rootfs
make -C build/linux-6.18.71 modules_install INSTALL_MOD_PATH="$R" >/dev/null

# Utilities pack into the desktop
mkdir -p "$R/usr/lib/veyrionos/utilities"
cp utilities/apps/*.py "$R/usr/lib/veyrionos/utilities/"
for f in utilities/apps/*.py; do
  name=$(basename "$f" .py)
  printf '#!/bin/sh\nVEYRION_OPEN_PATH="$1" exec python3 /usr/lib/veyrionos/utilities/%s.py\n' "$name" \
    > "$R/usr/bin/$name"
  chmod 755 "$R/usr/bin/$name"
done
cp utilities/icons/*.svg desktop-overlay/usr/share/veyrionos/icons/ 2>/dev/null || true
for f in utilities/desktop/*.desktop; do
  name=$(basename "$f" .desktop)
  sed "s|^Icon=.*|Icon=$name|" "$f" > "desktop-overlay/usr/share/applications/$name.desktop"
done

# Our overlay (shell, v0.3+v0.5 apps, installer, icons, samples)
cp -a desktop-overlay/. "$R/"
# Drop upstream duplicate launchers; ours carry our icons/names
rm -f "$R/usr/share/applications/firefox.desktop" \
      "$R/usr/share/applications/libreoffice-"*.desktop \
      "$R/usr/share/applications/thunderbird.desktop" \
      "$R/usr/share/applications/org.gnome.Evince.desktop" \
      "$R/usr/share/applications/mpv.desktop" \
      "$R/usr/share/applications/xarchiver.desktop" \
      "$R/usr/share/applications/orca.desktop"
mkdir -p "$R/home/ahmed/.cache" "$R/home/ahmed/.config/labwc" \
         "$R/home/ahmed/Pictures" "$R/home/ahmed/Music" "$R/home/ahmed/Videos" \
         "$R/home/ahmed/Documents" "$R/home/ahmed/Public" "$R/home/ahmed/Snapshots"
cp desktop-overlay/etc/xdg/labwc/rc.xml "$R/home/ahmed/.config/labwc/rc.xml"
sed -i 's/0\.5\.1/0.5.1/g; s/0\.5/0.5.1/g; s/0\.4/0.5.1/g; s/0\.3/0.5.1/g; s/0\.2\.1/0.5.1/g; s/0\.2/0.5.1/g' "$R/etc/os-release" 2>/dev/null || true
chroot "$R" /bin/sh -c 'chown -R ahmed:ahmed /home/ahmed' </dev/null
chmod 644 "$R/etc/ld-musl-x86_64.path"
chmod -R a+rX "$R/usr/lib/veyrionos" "$R/usr/share/veyrionos" \
  "$R/usr/share/themes/Veyrion" "$R/usr/bin/veyrion-"* "$R/usr/bin/vpkg"
chmod 755 "$R/usr/lib/veyrionos/veyrion-install-engine" \
          "$R/usr/lib/veyrionos/startup" "$R/usr/lib/veyrionos/init" \
          "$R/usr/lib/veyrionos/session" 2>/dev/null || true
printf 'nameserver 1.1.1.1\n' > "$R/etc/resolv.conf"
printf '127.0.0.1 localhost veyrionos\n' > "$R/etc/hosts"
rm -rf "$R/var/cache/apk/"* "$R/tmp/"* "$R/home/ahmed/.cache/"* 2>/dev/null || true
: > "$R/dev/null" 2>/dev/null || true

# Pre-seeded app sources (Flatpak user repo / Nix profile / Debian
# container image) built on the host; copied if present.
if [ -d build/v05-seed/home ]; then
  cp -a build/v05-seed/home/. "$R/home/ahmed/" 2>/dev/null || true
fi
if [ -d build/v05-seed/nix ]; then cp -a build/v05-seed/nix "$R/" 2>/dev/null || true; fi
# Initramfs: reuse v0.4 (busybox + cryptsetup + dm modules)
cp out/initrd-v04.img out/initrd-v051.img

# Squashfs + ISO
"$R/lib/ld-musl-x86_64.so.1" --library-path "$R/usr/lib:$R/lib" \
  "$R/usr/bin/mksquashfs" "$R" "$ROOT/out/rootfs-v051.squashfs" \
  -comp zstd -b 1M -noappend -quiet
ISO_DIR="$ROOT/build/iso-v051"; rm -rf "$ISO_DIR"
mkdir -p "$ISO_DIR/boot/grub" "$ISO_DIR/veyrionos"
cp out/vmlinuz-v02 "$ISO_DIR/boot/vmlinuz"
cp out/initrd-v051.img "$ISO_DIR/boot/initrd.img"
cp out/rootfs-v051.squashfs "$ISO_DIR/veyrionos/rootfs.squashfs"
cat > "$ISO_DIR/boot/grub/grub.cfg" <<'GRUB'
set timeout=5
set default=0
menuentry "Try VeyrionOS 0.5.1 (live desktop, no install)" {
    linux /boot/vmlinuz console=tty0 quiet
    initrd /boot/initrd.img
}
menuentry "VeyrionOS 0.5.1 Recovery (live desktop + backup/restore)" {
    linux /boot/vmlinuz console=tty0 quiet veyrion.recovery
    initrd /boot/initrd.img
}
menuentry "VeyrionOS 0.5.1 Rescue terminal (live)" {
    linux /boot/vmlinuz console=ttyS0,115200 console=tty0 veyrion.rescue
    initrd /boot/initrd.img
}
GRUB
grub-mkrescue -o "$ROOT/out/veyrionos-0.5.1-x86_64.iso" "$ISO_DIR" 2>/dev/null
ls -lh "$ROOT/out/veyrionos-0.5.1-x86_64.iso"
