#!/bin/sh
# VeyrionOS v0.1 build script
# Rebuilds everything from scratch: downloads pinned sources, verifies
# SHA256 checksums, compiles the Linux kernel and BusyBox, assembles
# the rootfs/initramfs and produces a bootable BIOS+UEFI ISO.
#
# Build dependencies (Debian/Ubuntu):
#   apt-get install build-essential bc flex bison libelf-dev libssl-dev \
#       musl-tools cpio xorriso grub-pc-bin grub-efi-amd64-bin mtools \
#       xz-utils file curl
# For testing you also want: qemu-system-x86
set -eu
cd "$(dirname "$0")"
ROOT=$(pwd)
JOBS=${JOBS:-3}

KERNEL_VER=6.18.71
KERNEL_SHA256=d11c81147c62c5e79497a5b21c53e157cc76ffca768b677f52d8433664896536
KERNEL_URL=https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-$KERNEL_VER.tar.xz
BUSYBOX_VER=1.38.0
BUSYBOX_SHA256=34f9ea6ff8636f2c9241153b9114eefa9e65674a45318ae1ef95bb5f31c53bb2
BUSYBOX_URL=https://busybox.net/downloads/busybox-$BUSYBOX_VER.tar.bz2

for tool in gcc musl-gcc make bc flex bison cpio xorriso grub-mkrescue \
            curl sha256sum tar gzip python3; do
    command -v "$tool" >/dev/null 2>&1 || {
        echo "Missing build tool: $tool (see header of build.sh)" >&2
        exit 1
    }
done

mkdir -p downloads build out

# --- Download + verify sources -------------------------------------------
cd downloads
[ -f "linux-$KERNEL_VER.tar.xz" ] || curl -O "$KERNEL_URL"
echo "$KERNEL_SHA256  linux-$KERNEL_VER.tar.xz" | sha256sum -c -
[ -f "busybox-$BUSYBOX_VER.tar.bz2" ] || curl -O "$BUSYBOX_URL"
echo "$BUSYBOX_SHA256  busybox-$BUSYBOX_VER.tar.bz2" | sha256sum -c -
cd "$ROOT"

# --- Extract --------------------------------------------------------------
[ -d "build/linux-$KERNEL_VER" ] || tar -xf "downloads/linux-$KERNEL_VER.tar.xz" -C build
[ -d "build/busybox-$BUSYBOX_VER" ] || tar -xf "downloads/busybox-$BUSYBOX_VER.tar.bz2" -C build

# --- Kernel ---------------------------------------------------------------
echo "== Building Linux $KERNEL_VER =="
cd "build/linux-$KERNEL_VER"
make tinyconfig >/dev/null
python3 "$ROOT/config/apply-kernel-config.py" "$ROOT/config/kernel-options.txt"
cp .config "$ROOT/config/kernel.config"
make -j"$JOBS" bzImage
cp arch/x86/boot/bzImage "$ROOT/out/vmlinuz"
cd "$ROOT"

# --- BusyBox (static, musl) ----------------------------------------------
echo "== Building BusyBox $BUSYBOX_VER =="
cd "build/busybox-$BUSYBOX_VER"
make defconfig >/dev/null
# Static binary; tc does not build against musl, so disable it.
sed -i 's/^# CONFIG_STATIC is not set/CONFIG_STATIC=y/;
        s/^CONFIG_TC=y/# CONFIG_TC is not set/;
        s/^CONFIG_FEATURE_TC_INGRESS=y/# CONFIG_FEATURE_TC_INGRESS is not set/' .config
cp .config "$ROOT/config/busybox.config"
# musl-gcc does not ship kernel UAPI headers; expose them after musl's own.
make -j"$JOBS" CC=musl-gcc \
    EXTRA_CFLAGS="-idirafter /usr/include -idirafter /usr/include/x86_64-linux-gnu"
cd "$ROOT"

# --- Rootfs + initramfs ---------------------------------------------------
echo "== Assembling rootfs =="
ROOTFS="$ROOT/build/rootfs"
rm -rf "$ROOTFS"
mkdir -p "$ROOTFS/proc" "$ROOTFS/sys" "$ROOTFS/dev" "$ROOTFS/run" \
    "$ROOTFS/tmp" "$ROOTFS/root" "$ROOTFS/home" "$ROOTFS/etc" "$ROOTFS/usr/local/bin"
chmod 1777 "$ROOTFS/tmp"
make -C "build/busybox-$BUSYBOX_VER" install CONFIG_PREFIX="$ROOTFS" >/dev/null
cp -a rootfs-overlay/. "$ROOTFS/"
chmod 755 "$ROOTFS/init"
( cd "$ROOTFS" && find . -print0 | cpio --null -ov --format=newc 2>/dev/null \
    | gzip -9 > "$ROOT/out/initrd.img" )

# --- ISO (BIOS + UEFI via GRUB) ------------------------------------------
echo "== Building ISO =="
ISO_DIR="$ROOT/build/iso"
rm -rf "$ISO_DIR"
mkdir -p "$ISO_DIR/boot/grub"
cp out/vmlinuz out/initrd.img "$ISO_DIR/boot/"
cat > "$ISO_DIR/boot/grub/grub.cfg" <<'EOF'
set timeout=5
set default=0
menuentry "VeyrionOS 0.1" {
    linux /boot/vmlinuz console=ttyS0,115200 console=tty0
    initrd /boot/initrd.img
}
menuentry "VeyrionOS 0.1 (serial console)" {
    linux /boot/vmlinuz console=tty0 console=ttyS0,115200
    initrd /boot/initrd.img
}
EOF
grub-mkrescue -o out/veyrionos-0.1-x86_64.iso "$ISO_DIR" 2>/dev/null

cd out && sha256sum veyrionos-0.1-x86_64.iso vmlinuz initrd.img > SHA256SUMS
echo "Done:"
ls -lh "$ROOT/out"
