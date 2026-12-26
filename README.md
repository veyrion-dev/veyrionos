# VeyrionOS

توزيعة لينكس خاصة مبنية من الصفر: نواة لينكس الأصلية مجمّعة بإعداداتنا،
وBusyBox مربوطة بـmusl، ونظام إقلاع (init) من كتابتنا.
A Linux distribution built from scratch: vanilla Linux kernel compiled
with our own config, BusyBox statically linked against musl, and our
own init.

## الإصدار 0.1 / Version 0.1

- **النواة / Kernel:** Linux 6.18.71 (LTS) من kernel.org، مجمّعة من
  `tinyconfig` مع خياراتنا في `config/kernel-options.txt` (الإعداد الكامل
  في `config/kernel.config`)، كل شيء مدمج (built-in) بدون وحدات (modules).
  اسم الإصدار يظهر كـ `6.18.71-veyrionos`.
- **الأدوات / Userland:** BusyBox 1.38.0، مجمّعة static بـmusl.
- **الإقلاع / Boot:** ISO قابل للإقلاع BIOS وUEFI عبر GRUB، يعمل كنظام
  live من initramfs. أوامر خاصة بنا: `veyrion` و`veyrion-help`.
- **الشبكة / Networking:** Ethernet سلكي (e1000/e1000e وvirtio-net) مع
  DHCP تلقائي في الخلفية.
- **تجهيز للواجهة الرسومية / GUI-ready kernel:** النواة مفعّل فيها
  DRM/KMS مع virtio-gpu وBochs وQXL وsimpledrm، وevdev وUSB HID،
  تجهيزًا لواجهة v0.2 (انظر `DESKTOP-DESIGN.md`).

## ما ليس في 0.1 / What 0.1 does NOT have

- لا واجهة رسومية بعد — طرفية فقط. No GUI yet, terminal only.
- لا Wi-Fi، لا مدير حزم، لا مثبّت على القرص، لا تحديثات.
  No Wi-Fi, no package manager, no disk installer, no updates.
- نظام live: أي ملفات تنشئها تضيع عند إعادة التشغيل.
  Live system: files are lost on reboot.
- **root بدون كلمة سر** في هذه النسخة التجريبية. لا تستخدمها على جهاز
  فيه بيانات مهمة ولا تعرّضها لشبكة غير موثوقة.
  **Root has no password** in this test build. Do not use it on a
  machine with important data or expose it to an untrusted network.
- لا جدار ناري مضبوط، ولا Secure Boot موقّع. النواة فيها إعدادات تقوية
  (stack protector, KASLR, FORTIFY_SOURCE, PTI, retpoline, mitigations,
  strict devmem, AppArmor...) لكن هذا لا يجعل 0.1 نظامًا آمنًا للاستخدام
  اليومي بعد.
  No configured firewall and no signed Secure Boot. The kernel has
  hardening options enabled, but that does not make 0.1 safe for daily
  use yet.
- العربية لا تظهر صحيحة في طرفية لينكس النصية (تظهر مربعات/حروف مقطعة)،
  لذلك بانر الإقلاع بالإنجليزية. دعم العربية في الطرفية والواجهة لاحقًا.
  Arabic does not render correctly on the Linux text console, so the
  boot banner is in English. Arabic terminal/GUI support comes later.

## البناء / Building

```sh
# Debian/Ubuntu dependencies:
sudo apt-get install build-essential bc flex bison libelf-dev libssl-dev \
    musl-tools cpio xorriso grub-pc-bin grub-efi-amd64-bin mtools \
    xz-utils file curl qemu-system-x86
./build.sh
```

`build.sh` ينزّل المصادر بإصدارات مثبتة، يتحقق من SHA256، يجمّع النواة
وBusyBox، ويخرج `out/veyrionos-0.1-x86_64.iso`.
`build.sh` downloads pinned sources, verifies SHA256 checksums,
compiles kernel + BusyBox, and produces `out/veyrionos-0.1-x86_64.iso`.

## التجربة / Testing in QEMU

```sh
# ISO (BIOS):
qemu-system-x86_64 -m 512 -cdrom out/veyrionos-0.1-x86_64.iso -serial stdio
# Direct kernel boot:
qemu-system-x86_64 -m 512 -kernel out/vmlinuz -initrd out/initrd.img \
    -append "console=ttyS0" -nographic
```

## التراخيص والمصدر / Licenses and source

- نواة لينكس: GPL-2.0 — المصدر من https://www.kernel.org
  (الإصدار المستخدم موثّق في `build.sh` مع checksum).
- BusyBox: GPL-2.0 — المصدر من https://busybox.net
- سكربتات VeyrionOS (init والأوامر وbuild.sh): جزء من هذا المشروع.
- Linux kernel: GPL-2.0, source at https://www.kernel.org
  (exact version + checksum pinned in `build.sh`).
- BusyBox: GPL-2.0, source at https://busybox.net
- VeyrionOS scripts (init, commands, build.sh): part of this project.

## خطة الطريق / Roadmap

- v0.2: واجهة رسومية قريبة من تجربة macOS (انظر `DESKTOP-DESIGN.md`).
- لاحقًا: تثبيت على القرص، مدير حزم، Wi-Fi، عربي كامل.
  Later: disk install, package manager, Wi-Fi, full Arabic support.
