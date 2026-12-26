#!/bin/sh
# VeyrionOS v0.2.1 visual polish build: reuses v0.2 kernel + Alpine rootfs,
# refreshes our desktop overlay, rebuilds squashfs + live ISO (BIOS+UEFI).
set -eu
cd "$(dirname "$0")"; ROOT=$(pwd)
R="$ROOT/build/rootfs-desktop"
[ -d "$R/usr" ] && [ -f "$ROOT/out/vmlinuz-v02" ] || { echo "run build-v02.sh first"; exit 1; }
cp -a desktop-overlay/. "$R/"
mkdir -p "$R/home/ahmed/.cache" "$R/home/ahmed/.config/labwc"
cp desktop-overlay/etc/xdg/labwc/rc.xml "$R/home/ahmed/.config/labwc/rc.xml"
chroot "$R" /bin/sh -c 'chown -R ahmed:ahmed /home/ahmed'
chmod -R a+rX "$R/usr/lib/veyrionos" "$R/usr/share/veyrionos" "$R/usr/share/themes/Veyrion" "$R/usr/bin/veyrion-"* "$R/usr/bin/vpkg"
IR="$ROOT/build/initramfs-v02"
( cd "$IR" && find . -print0 | cpio --null -ov --format=newc 2>/dev/null | gzip -9 > "$ROOT/out/initrd-v02.img" )
"$R/lib/ld-musl-x86_64.so.1" --library-path "$R/usr/lib:$R/lib" \
  "$R/usr/bin/mksquashfs" "$R" "$ROOT/out/rootfs.squashfs" -comp zstd -b 1M -noappend -quiet
ISO_DIR="$ROOT/build/iso-v021"; rm -rf "$ISO_DIR"
mkdir -p "$ISO_DIR/boot/grub" "$ISO_DIR/veyrionos"
cp out/vmlinuz-v02 "$ISO_DIR/boot/vmlinuz"
cp out/initrd-v02.img "$ISO_DIR/boot/initrd.img"
cp out/rootfs.squashfs "$ISO_DIR/veyrionos/"
cat > "$ISO_DIR/boot/grub/grub.cfg" <<'GRUB'
set timeout=5
set default=0
menuentry "Try VeyrionOS 0.2.1 (live desktop, no install)" {
    linux /boot/vmlinuz console=tty0 quiet
    initrd /boot/initrd.img
}
menuentry "VeyrionOS 0.2.1 Rescue terminal (live)" {
    linux /boot/vmlinuz console=ttyS0,115200 console=tty0 veyrion.rescue
    initrd /boot/initrd.img
}
GRUB
grub-mkrescue -o "$ROOT/out/veyrionos-0.2.1-x86_64.iso" "$ISO_DIR" 2>/dev/null
ls -lh "$ROOT/out/veyrionos-0.2.1-x86_64.iso"
