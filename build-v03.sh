#!/bin/sh
# VeyrionOS v0.3 build: v0.2 kernel (+dm-crypt modules) + Alpine rootfs with
# installer/media/backup packages + utilities + v0.3 apps -> live ISO.
# Prereq: build-v02.sh rootfs exists; extra apk packages (e2fsprogs grub
# grub-efi grub-bios cryptsetup wf-recorder rsync libnotify parted
# efibootmgr waydroid) installed into build/rootfs-desktop.
set -eu
cd "$(dirname "$0")"; ROOT=$(pwd)
R="$ROOT/build/rootfs-desktop"
[ -d "$R/usr" ] && [ -f "$ROOT/out/vmlinuz-v02" ] || { echo "run build-v02.sh first"; exit 1; }

# Kernel modules (includes dm-crypt for LUKS) into rootfs
make -C build/linux-6.18.71 modules_install INSTALL_MOD_PATH="$R" >/dev/null
cp build/linux-6.18.71/.config config/kernel-v03.config

# Utilities pack (13 apps) into the desktop
mkdir -p "$R/usr/lib/veyrionos/utilities"
cp utilities/apps/*.py "$R/usr/lib/veyrionos/utilities/"
for f in utilities/apps/*.py; do
  name=$(basename "$f" .py)
  printf '#!/bin/sh\nVEYRION_OPEN_PATH="$1" exec python3 /usr/lib/veyrionos/utilities/%s.py\n' "$name" \
    > "$R/usr/bin/$name"
  chmod 755 "$R/usr/bin/$name"
done
cp utilities/icons/*.svg desktop-overlay/usr/share/veyrionos/icons/ 2>/dev/null || true
# desktop entries with our icon names
for f in utilities/desktop/*.desktop; do
  name=$(basename "$f" .desktop)
  sed "s|^Icon=.*|Icon=$name|" "$f" > "desktop-overlay/usr/share/applications/$name.desktop"
done

# Our overlay (shell, v0.3 apps, installer engine, icons, samples)
cp -a desktop-overlay/. "$R/"
mkdir -p "$R/home/ahmed/.cache" "$R/home/ahmed/.config/labwc" \
         "$R/home/ahmed/Pictures" "$R/home/ahmed/Music" "$R/home/ahmed/Videos"
cp desktop-overlay/etc/xdg/labwc/rc.xml "$R/home/ahmed/.config/labwc/rc.xml"
sed -i 's/0\.2\.1/0.3/g; s/0\.2/0.3/g' "$R/etc/os-release" 2>/dev/null || true
chroot "$R" /bin/sh -c 'chown -R ahmed:ahmed /home/ahmed' </dev/null
chmod -R a+rX "$R/usr/lib/veyrionos" "$R/usr/share/veyrionos" \
  "$R/usr/share/themes/Veyrion" "$R/usr/bin/veyrion-"* "$R/usr/bin/vpkg"
chmod 755 "$R/usr/lib/veyrionos/veyrion-install-engine" \
          "$R/usr/lib/veyrionos/startup" "$R/usr/lib/veyrionos/init" \
          "$R/usr/lib/veyrionos/session" 2>/dev/null || true
printf 'nameserver 1.1.1.1\n' > "$R/etc/resolv.conf"
printf '127.0.0.1 localhost veyrionos\n' > "$R/etc/hosts"
rm -rf "$R/var/cache/apk/"* "$R/tmp/"* 2>/dev/null || true
: > "$R/dev/null" 2>/dev/null || true

# Initramfs v0.3: busybox + cryptsetup (+libs) + dm modules for LUKS unlock
IR="$ROOT/build/initramfs-v03"; rm -rf "$IR"; mkdir -p "$IR"
cp -a build/initramfs-v02/. "$IR/"  # prebuilt BusyBox tree from v0.2
cp -a initramfs-v03-overlay/. "$IR/"; chmod 755 "$IR/init"
mkdir -p "$IR/sbin" "$IR/usr/lib" "$IR/lib"
cp "$R/sbin/cryptsetup" "$IR/sbin/" 2>/dev/null || cp "$R/usr/sbin/cryptsetup" "$IR/sbin/"
for lib in libcryptsetup.so.12 libpopt.so.0 libuuid.so.1 libblkid.so.1 \
           libdevmapper.so.1.02 libcrypto.so.3 libjson-c.so.5 libeconf.so.0; do
  cp -L "$R/usr/lib/$lib" "$IR/usr/lib/" 2>/dev/null || true
done
cp -a "$R/lib/ld-musl-x86_64.so.1" "$IR/lib/"
KVER=$(ls "$R/lib/modules" | head -1)
mkdir -p "$IR/lib/modules/$KVER"
for m in dm-mod dm-crypt dm-integrity dm-bufio xts aes_generic cbc essiv sha256 sha512 libaes authenc gf128mul ecb; do
  f=$(find "$R/lib/modules/$KVER" -name "$m.ko*" | head -1)
  [ -n "$f" ] && cp "$f" "$IR/lib/modules/$KVER/" || echo "WARN module $m missing"
done
cp "$R/lib/modules/$KVER/modules.alias" "$IR/lib/modules/$KVER/" 2>/dev/null || true
depmod -b "$IR" "$KVER" 2>/dev/null || true
( cd "$IR" && find . -print0 | cpio --null -ov --format=newc 2>/dev/null \
  | gzip -9 > "$ROOT/out/initrd-v03.img" )

# Squashfs + ISO
"$R/lib/ld-musl-x86_64.so.1" --library-path "$R/usr/lib:$R/lib" \
  "$R/usr/bin/mksquashfs" "$R" "$ROOT/out/rootfs.squashfs" \
  -comp zstd -b 1M -noappend -quiet
ISO_DIR="$ROOT/build/iso-v03"; rm -rf "$ISO_DIR"
mkdir -p "$ISO_DIR/boot/grub" "$ISO_DIR/veyrionos"
cp out/vmlinuz-v02 "$ISO_DIR/boot/vmlinuz"
cp out/initrd-v03.img "$ISO_DIR/boot/initrd.img"
cp out/rootfs.squashfs "$ISO_DIR/veyrionos/"
cat > "$ISO_DIR/boot/grub/grub.cfg" <<'GRUB'
set timeout=5
set default=0
menuentry "Try VeyrionOS 0.3 (live desktop, no install)" {
    linux /boot/vmlinuz console=tty0 quiet
    initrd /boot/initrd.img
}
menuentry "VeyrionOS 0.3 Recovery (live desktop + backup/restore)" {
    linux /boot/vmlinuz console=tty0 quiet veyrion.recovery
    initrd /boot/initrd.img
}
menuentry "VeyrionOS 0.3 Rescue terminal (live)" {
    linux /boot/vmlinuz console=ttyS0,115200 console=tty0 veyrion.rescue
    initrd /boot/initrd.img
}
GRUB
grub-mkrescue -o "$ROOT/out/veyrionos-0.3-x86_64.iso" "$ISO_DIR" 2>/dev/null
ls -lh "$ROOT/out/veyrionos-0.3-x86_64.iso"
