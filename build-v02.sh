#!/bin/sh
# VeyrionOS v0.2 build: kernel (v0.1+v0.2 options) + Alpine apk/musl desktop
# rootfs + our GTK4 shell + squashfs live ISO (BIOS+UEFI).
# Deps: same as build.sh. Network needed for Alpine packages (signed).
set -eu
cd "$(dirname "$0")"; ROOT=$(pwd); JOBS=${JOBS:-3}
ALPINE_VER=3.25.1
ALPINE_SHA256=b1382140c8e6c1b83d2aa7a1e2f1ea96d049110e9e75f79ea64af63ec0fa5a53
PACKAGES="labwc mesa-dri-gallium seatd dbus pipewire wireplumber pipewire-alsa
alsa-utils gtk4.0 gtk4-layer-shell py3-gobject3 python3 foot iwd nftables
kmod eudev util-linux shadow doas font-noto-arabic font-dejavu
adwaita-icon-theme hicolor-icon-theme swaybg mako grim wl-clipboard
xkeyboard-config brightnessctl linux-firmware-i915 linux-firmware-amdgpu
linux-firmware-intel linux-firmware-brcm linux-firmware-ath9k_htc
squashfs-tools bash"

# Kernel (sources fetched by build.sh)
cd build/linux-6.18.71
make tinyconfig >/dev/null
python3 "$ROOT/config/apply-kernel-config-v02.py" \
  "$ROOT/config/kernel-options.txt" "$ROOT/config/kernel-options-v02.txt"
cp .config "$ROOT/config/kernel-v02.config"
make -j"$JOBS" bzImage modules
mkdir -p "$ROOT/out"
cp arch/x86/boot/bzImage "$ROOT/out/vmlinuz-v02"
cd "$ROOT"

# Desktop rootfs from signed Alpine packages
R="$ROOT/build/rootfs-desktop"
if [ ! -d "$R/usr" ]; then
  mkdir -p downloads "$R"
  [ -f "downloads/alpine-minirootfs-$ALPINE_VER-x86_64.tar.gz" ] || \
    curl -o "downloads/alpine-minirootfs-$ALPINE_VER-x86_64.tar.gz" \
    "https://dl-cdn.alpinelinux.org/alpine/v3.25/releases/x86_64/alpine-minirootfs-$ALPINE_VER-x86_64.tar.gz"
  echo "$ALPINE_SHA256  downloads/alpine-minirootfs-$ALPINE_VER-x86_64.tar.gz" | sha256sum -c -
  tar -xzf "downloads/alpine-minirootfs-$ALPINE_VER-x86_64.tar.gz" -C "$R"
  cp /etc/resolv.conf "$R/etc/resolv.conf"
  chroot "$R" /sbin/apk update
  chroot "$R" /sbin/apk add --no-cache $PACKAGES
fi
# Kernel modules into rootfs
make -C build/linux-6.18.71 modules_install INSTALL_MOD_PATH="$R" >/dev/null
# Our desktop overlay + user
cp -a desktop-overlay/. "$R/"; chmod -R a+rX "$R/usr/lib/veyrionos" "$R/usr/share/veyrionos" "$R/usr/bin/veyrion-"* "$R/usr/bin/vpkg"
chroot "$R" /bin/sh -c '
  addgroup -S seat 2>/dev/null; addgroup -S render 2>/dev/null
  adduser -D -h /home/ahmed -s /bin/sh ahmed 2>/dev/null || true
  for g in seat video audio input render wheel; do addgroup ahmed $g 2>/dev/null; done
  echo "ahmed:veyrion" | chpasswd
  passwd -l root >/dev/null 2>&1
  mkdir -p /home/ahmed/Desktop /home/ahmed/Documents /home/ahmed/Downloads /home/ahmed/Pictures
  chown -R ahmed:ahmed /home/ahmed
  printf "permit persist ahmed\n" > /etc/doas.conf; chmod 600 /etc/doas.conf
  ln -sf /usr/lib/veyrionos/init /sbin/init
  rm -rf /var/cache/apk/*'
printf 'nameserver 1.1.1.1\n' > "$R/etc/resolv.conf"

# Initramfs (BusyBox from build.sh) that mounts the squashfs image
IR="$ROOT/build/initramfs-v02"; rm -rf "$IR"; mkdir -p "$IR"
make -C build/busybox-1.38.0 install CONFIG_PREFIX="$IR" >/dev/null
cp -a initramfs-overlay/. "$IR/"; chmod 755 "$IR/init"
( cd "$IR" && find . -print0 | cpio --null -ov --format=newc 2>/dev/null \
  | gzip -9 > "$ROOT/out/initrd-v02.img" )

# Squashfs system image (mksquashfs from the rootfs itself, via musl loader)
"$R/lib/ld-musl-x86_64.so.1" --library-path "$R/usr/lib:$R/lib" \
  "$R/usr/bin/mksquashfs" "$R" "$ROOT/out/rootfs.squashfs" \
  -comp zstd -b 1M -noappend -quiet

# ISO
ISO_DIR="$ROOT/build/iso-v02"; rm -rf "$ISO_DIR"
mkdir -p "$ISO_DIR/boot/grub" "$ISO_DIR/veyrionos"
cp out/vmlinuz-v02 "$ISO_DIR/boot/vmlinuz"
cp out/initrd-v02.img "$ISO_DIR/boot/initrd.img"
cp out/rootfs.squashfs "$ISO_DIR/veyrionos/"
cat > "$ISO_DIR/boot/grub/grub.cfg" <<'EOF'
set timeout=5
set default=0
menuentry "Try VeyrionOS 0.2 (live desktop, no install)" {
    linux /boot/vmlinuz console=tty0 quiet
    initrd /boot/initrd.img
}
menuentry "VeyrionOS 0.2 Rescue terminal (live)" {
    linux /boot/vmlinuz console=ttyS0,115200 console=tty0 veyrion.rescue
    initrd /boot/initrd.img
}
EOF
grub-mkrescue -o "$ROOT/out/veyrionos-0.2-x86_64.iso" "$ISO_DIR" 2>/dev/null
ls -lh "$ROOT/out/veyrionos-0.2-x86_64.iso"
