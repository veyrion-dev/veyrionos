# VeyrionOS

توزيعة لينكس عربية/إنجليزية مبنية من الصفر بسطح مكتب زجاجي قريب من
تجربة macOS، من كتابتنا وأيقوناتنا وخلفياتنا.
An Arabic/English Linux distribution built from scratch with our own
glass, macOS-like desktop, icons, and wallpapers.

## القدرات الحالية — v0.4 / Current capabilities — v0.4

- **الأساس:** نواة Linux 6.18.71 مجمّعة بإعداداتنا (279 خيارًا، 174
  وحدة)، جذر apk/musl موقّع الحزم، ISO حي BIOS+UEFI يعمل من الذاكرة
  دون لمس القرص، ومثبّت عربي/إنجليزي بسيط: تثبيت بجانب ويندوز في مساحة
  فارغة، أو مسح قرص، أو تشفير LUKS2، وملفا Daily وOffice.
- **سطح المكتب:** شريط قوائم زجاجي شفاف، Dock عائم مكبّر عند التمرير،
  بحث Spotlight، Launchpad، مركز تحكم، مركز إشعارات، نوافذ مستديرة
  بأزرار مرور، عربي RTL كامل وإنجليزي، زجاج صافٍ/مظلل، قفل شاشة.
- **تطبيقات حقيقية:** Firefox، LibreOffice بحزمة عربية، Thunderbird
  بريد/تقويم، عارض PDF، مشغلات وسائط، طباعة CUPS، بلوتوث، OCR
  عربي/إنجليزي، قارئ شاشة Orca، و13 أداة Veyrion (حاسبة، محول،
  مولد كلمات سر، بصمات ملفات، منتقي ألوان، إعادة تسمية جماعية، محلل
  قرص، مؤقت، عارض خطوط وصور وفيديو وموسيقى...).
- **النظام:** إعدادات واي فاي/بلوتوث/طاقة/سطوع/إمكانية وصول، مدير
  مهام، مدير أجهزة وحل مشاكل، لقطات قبل التحديث، نسخ احتياطي،
  مشاركة ملفات LAN ورفع من الهاتف، سجل حافظة، لقطة وتسجيل شاشة،
  بحث مفهرس ومصغرات، جدار nftables يرفض الوارد، مستخدم عادي لا root.
- **الحزم والتحديث:** متجر و`vpkg` فوق apk، Flatpak مثبّت وموصّل،
  Waydroid مثبّت، نموذج تحديث دلتا موقّع (مفاتيح اختبار) رفض التلاعب
  وبنى الصورة مطابقة، وقياس Shared Layer أظهر تكرارًا داخليًا 2MiB فقط.
- **الاختبار:** كل تطبيق يُفتح بإجراء حقيقي في QEMU مرتين بصفر
  انهيار (37 تطبيقًا في v0.4)، وإقلاع BIOS وUEFI مثبت.

### حدود صادقة / Honest limits

- لم يُختبر بعد على عتاد حقيقي؛ كل الإثبات QEMU.
- تثبيت تطبيق Flatpak وتشغيل تطبيق أندرويد Waydroid غير مثبتين بعد.
- الكتابة الصوتية تسجيل+OCR دون تعرف صوتي، وSecure Boot غير موقّع
  بعد (يجب إيقافه)، وكلمة سر الجلسة الحية المؤقتة `veyrion`.
- Not yet tested on real hardware; all proof is QEMU. Flatpak app
  install and Waydroid Android apps are not yet proven, voice typing
  has no speech recognition yet, and Secure Boot is not signed yet.

التنزيل: https://github.com/veyrion-dev/veyrionos/releases

---

## تاريخ الإصدارات / Release history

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

## الإصدار 0.2 / Version 0.2 (live desktop)

- ISO يقلع مباشرة إلى **جلسة حية كاملة من الذاكرة** دون تثبيت ودون لمس
  القرص: اختر **“Try VeyrionOS 0.2 (live desktop, no install)”** من قائمة
  GRUB، أو **“VeyrionOS 0.2 Rescue terminal (live)”** للطرفية الاحتياطية.
  المثبّت يأتي في v0.3 كأيقونة داخل الجلسة الحية.
  The ISO boots a full live desktop from RAM without installing or
  touching the disk. The installer arrives in v0.3 as an icon in the
  live session.
- سطح مكتب Wayland (labwc/wlroots + Mesa + seatd + PipeWire) فوق قاعدة
  Alpine apk/musl موقعة الحزم (321 حزمة)، وواجهة Veyrion من كتابتنا
  (Python+GTK4+layer-shell): شريط قوائم زجاجي بشعار V الرسمي، Dock
  بتكبير عند الوقوف، Spotlight، Launchpad، مركز تحكم، Files، Settings،
  محرر نصوص، Terminal (foot)، متجر/`vpkg` فوق apk، قفل شاشة، عربي/إنجليزي.
- المستخدم `ahmed` وكلمة السر المؤقتة `veyrion` (غيّرها فورًا بـ`passwd`
  عند أي استخدام حقيقي؛ root مقفل). جدار nftables يمنع الوارد افتراضيًا،
  ولا Telemetry.
  User `ahmed`, temporary password `veyrion` (change it with `passwd`);
  root is locked. nftables denies incoming by default; no telemetry.
- النواة أعيد تجميعها: i915/radeon/amdgpu-SI، Wi-Fi (iwlwifi/ath9k/
  b43/brcmfmac + firmware)، HDA audio، Dell laptop/WMI، MMC، NVMe،
  binder/binderfs/PSI/namespaces/cgroups (تجهيز Waydroid فقط؛ Waydroid
  نفسه وFlatpak/Nix/Distrobox ليست في 0.2).
- البناء: `./build-v02.sh` يخرج `out/veyrionos-0.2-x86_64.iso`.
  Rust معتمد للأجزاء الحساسة من v0.3 (المثبّت، التحديثات الموقعة A/B،
  محرك vpkg) والواجهة تبقى Python+GTK.

## الإصدار 0.2.1 / Version 0.2.1 (visual polish)

- أيقونات مرسومة حقيقية لكل تطبيق (مجلد، شبكة تطبيقات، طرفية، ورقة وقلم،
  حقيبة متجر، تروس إعدادات، سلة مهملات) بدل الحروف، بأسلوب زجاجي موحد.
- شريط قوائم شفاف رفيع، Dock زجاجي عريض بحواف دائرية كبيرة وتكبير عند
  الوقوف مع الجيران وحركة نابضة عند الفتح ونقاط تشغيل، حوارات داكنة
  دائرية (Spotlight/Launchpad/مركز التحكم)، خلفية أغنى بتدرجات متداخلة،
  أزرار traffic-light برموز عند الوقوف، ظلال أعمق.
- من بحث شكل macOS الداخلي (`MACOS-REFERENCE.md`) دون نسخ أصول Apple:
  إعداد زجاج واضح/ملون في المظهر، تجميع أقسام الإعدادات
  (شخصي/اتصال/نظام)، ومعاينة سريعة للملفات في Files.
- واجهة عربية RTL كاملة عند الإقلاع بـ`veyrion.lang=ar`.
- البناء: `./build-v021.sh` (يعيد استخدام نواة وجذر v0.2) يخرج
  `out/veyrionos-0.2.1-x86_64.iso`. اختُبر في QEMU مرتين كاملتين بصفر
  tracebacks، وإقلاع ISO BIOS وUEFI، دون رفع على GitHub بعد.

## الإصدار 0.3 / Version 0.3

- **المثبّت / Installer:** أيقونة «تثبيت VeyrionOS» في الجلسة الحية
  (عربي/إنجليزي): كشف ويندوز وخيار إقلاع مزدوج واحد بجانبه دون لمس
  أقسامه، أو مسح القرص بتحذير واضح، مستخدم/كلمة سر، وتشفير LUKS2
  اختياري (النواة وGRUB على قسم ESP غير المشفر). مُختبَر في QEMU:
  مسح قرص فارغ، إقلاع مزدوج بجانب قسم ويندوز وهمي بقي سليمًا،
  وتثبيت مشفر فُتح بكلمة السر وأقلع لسطح المكتب.
- **الأدوات / Utilities:** حزمة Veyrion Utilities (13 تطبيقًا) مدمجة
  في Launchpad مع عينات صورة/صوت/فيديو، إضافة إلى مدير مهام،
  لقطات/تسجيل شاشة، سجل حافظة، نسخ احتياطي تلقائي، تنظيف قرص،
  بحث مفهرس، معاينات مصغرة في الملفات، وSnap للنوافذ
  (Super+الأسهم). وضع استرداد في قائمة إقلاع ISO والمثبّت.
- **Android:** Waydroid مثبّت مع مشغّل «تطبيقات أندرويد»؛ التهيئة
  الأولى (`waydroid init`، تنزيل ~1GB) لم تُختبَر بعد — لا ادعاء
  بتشغيل تطبيقات أندرويد حتى تُختبَر فعليًا.
- **Rust:** هيكل محرك تحديثات/مثبّت في `rust/` مجمّع ومختبَر
  (2/2) ومشحون كـ`veyrion-update`/`veyrion-installer-core`؛
  التحديثات الفعلية غير مفعّلة بعد.
- ISO ‏441MiB تقريبًا، إقلاع BIOS وUEFI مُختبَر في QEMU، وكل
  التطبيقات فُتحت بإجراء حقيقي وصُوّرت مرتين دون tracebacks.
  غير مُختبَر على Dell E6540 الحقيقي بعد؛ Secure Boot يجب إيقافه.

## الإصدار 0.4 / Version 0.4 (daily/office)

- **تطبيقات يومية ومكتبية حقيقية / Real daily & office apps** from
  signed Alpine apk packages: Firefox, LibreOffice (Writer/Calc/
  Impress, Arabic language pack), Thunderbird mail/calendar, Evince
  PDF viewer, mpv, Xarchiver, CUPS printing, BlueZ Bluetooth, Avahi
  LAN discovery, Tesseract OCR (Arabic+English), Orca screen reader.
  Sample `sample.docx`/`sample.xlsx`/`sample.pdf` in Documents.
  ISO grew to ~892MiB because of these apps.
- **إعدادات / Settings:** Wi-Fi page (iwd scan/connect), Bluetooth,
  Power & brightness, Accessibility (large text, high contrast,
  reduce transparency, Orca, magnifier). Control Center gains Wi-Fi,
  brightness, battery and shortcuts; clicking the clock opens the
  Notification Center (mako history).
- **تطبيقات Veyrion جديدة / New Veyrion apps:** Device Manager +
  troubleshooters, Mission Control overview (running apps +
  workspaces), Calendar (local events + ICS export), LAN Sharing &
  Phone upload (`~/Public` over local HTTP, user-started only),
  Voice Typing & OCR (recording + Tesseract; offline speech
  recognition model not packaged yet), Battery Saver, System
  Snapshots (also taken automatically by `vpkg update`), Shared
  Layer duplication report.
- **المثبّت / Installer profiles:** Daily (browser/media/utilities,
  office packages removed) and Office (Daily + LibreOffice +
  Thunderbird) selectable in the installer.
- **Flatpak:** package + `vpkg install --from=flatpak` backend wired
  (Flathub user remote); installing a Flatpak app still needs real
  network/DNS, unproven in QEMU user-net. Waydroid still needs
  `waydroid init` with root + ~1GB download; no Android app proven.
- **تحديثات Delta موقعة (نموذج) / Signed delta prototype:**
  `veyrion-delta` chunk manifest + ed25519 signature (test keys
  only), verified in QEMU including rejecting a tampered manifest
  and rebuilding an identical image from changed chunks only.
  Production A/B updates are not enabled yet.
- **Shared Layer measured:** scanning `/usr/lib`+`/usr/share`
  (>=64KiB files, 1706MiB) found only 4 duplicate copies /
  2.0MiB reclaimable inside the apk rootfs — shared libraries are
  already shared; real duplication would come from other sources
  (Flatpak runtimes etc.), which the report tool measures live.
- Build: `./build-v04.sh` (needs `downloads/apk-cache-v04/` signed
  .apk cache). QEMU app gate run twice, ISO BIOS+UEFI boot tested.
  Not yet tested on the real Dell E6540; Secure Boot must stay off.
