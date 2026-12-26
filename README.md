# VeyrionOS

توزيعة لينكس عربية/إنجليزية مبنية من الصفر بسطح مكتب زجاجي قريب من
تجربة macOS، بأيقوناتنا وخلفياتنا وهويتنا الخاصة.
An Arabic/English Linux distribution built from scratch with our own
glass, macOS-like desktop, icons, and wallpapers.

التنزيل / Download: https://github.com/veyrion-dev/veyrionos/releases

## المواصفات / Specifications

### الأساس / Foundation

- **النواة:** Linux 6.18.71 (LTS) من kernel.org مجمّعة بإعداداتنا
  (279 خيارًا موثقًا، 174 وحدة): رسوميات Intel i915 وAMD
  radeon/amdgpu-SI، واي فاي iwlwifi/ath9k/b43/brcmfmac مع firmware،
  صوت HDA، Dell laptop/WMI، NVMe، MMC، USB، binder/PSI/namespaces،
  وتقوية أمنية (stack protector, KASLR, FORTIFY, mitigations,
  AppArmor...).
- **القاعدة:** حزم apk موقعة على musl (لا glibc في القلب)، BusyBox،
  Wayland عبر labwc/wlroots + Mesa + seatd + PipeWire/WirePlumber.
- **الإقلاع:** ISO حي BIOS+UEFI يعمل من الذاكرة دون لمس القرص
  («Try VeyrionOS») مع طرفية استرداد ووضع استرداد.
- **المثبّت:** عربي/إنجليزي بسيط داخل الجلسة الحية: تثبيت بجانب
  ويندوز في مساحة فارغة دون لمس أقسامه، أو مسح قرص بتحذير واضح،
  تشفير LUKS2 اختياري، مستخدم/كلمة سر، وملفا تثبيت Daily وOffice.
  مختبَر في QEMU: مسح، إقلاع مزدوج بجانب ويندوز وهمي بقي سليمًا،
  وتثبيت مشفر فُتح بكلمة السر وأقلع لسطح المكتب.
- **الأمان الحالي:** مستخدم عادي (root مقفل)، جدار nftables يرفض
  الوارد افتراضيًا، لا Telemetry، كلمة سر الجلسة الحية المؤقتة
  `veyrion` تُغيَّر بـ`passwd`.

### سطح المكتب / Desktop

- واجهة Veyrion من كتابتنا (Python+GTK4+layer-shell): شريط قوائم
  زجاجي شفاف، Dock عائم مكبّر عند التمرير مع نقاط تشغيل وحركة
  نابضة، بحث Spotlight، Launchpad، مركز تحكم، مركز إشعارات من
  الساعة، Mission Control، نوافذ مستديرة بأزرار traffic-light
  برموز عند التمرير، Snap للنوافذ، قفل شاشة زجاجي.
- عربي RTL كامل وإنجليزي، زجاج صافٍ/مظلل وتقليل شفافية، أيقونات
  مرسومة خاصة لكل تطبيق، خلفيات متدرجة خاصة.
- إعدادات مجمعة: واي فاي (iwd)، بلوتوث، طاقة وسطوع، إمكانية وصول
  (نص كبير، تباين عالٍ، Orca، مكبّر)، مظهر ولغة.

### التطبيقات / Applications

- **يومية ومكتبية:** Firefox، LibreOffice بحزمة لغة عربية،
  Thunderbird بريد/تقويم، عارض PDF (Evince)، مشغلات وسائط، طباعة
  CUPS، OCR عربي/إنجليزي (Tesseract)، قارئ شاشة Orca.
- **تطبيقات Veyrion:** ملفات بمعاينة سريعة ومصغرات، محرر نصوص،
  متجر، مدير مهام، مدير أجهزة وحل مشاكل، تقويم وتصدير ICS، مشاركة
  LAN ورفع من الهاتف، لقطات نظام ونسخ احتياطي، سجل حافظة، لقطة
  وتسجيل شاشة، بحث مفهرس، تنظيف قرص، توفير بطارية، كتابة صوتية
  وOCR.
- **13 أداة مدمجة:** حاسبة، محول وحدات، مولد كلمات سر، بصمات
  ملفات، منتقي ألوان، إعادة تسمية جماعية، محلل قرص، مؤقت/ساعة
  إيقاف، عارض خطوط، خريطة محارف، عارض صور، مشغل فيديو، مشغل
  موسيقى.

### الحزم والتحديث / Packages and updates

- متجر و`vpkg` فوق apk الموقعة، Flatpak مثبّت وموصّل بـFlathub،
  Waydroid مثبّت بمشغّل «تطبيقات أندرويد».
- نموذج تحديث دلتا موقّع (manifest chunks + ed25519، مفاتيح
  اختبار): تحقق ورفض تلاعب وإعادة بناء صورة مطابقة من المتغير فقط.
- قياس Shared Layer: التكرار داخل جذر apk ‏2MiB فقط لأن المكتبات
  مشتركة أصلًا، وأداة التقرير تقيس التكرار حيًا.
- لقطة نظام تلقائية قبل `vpkg update`.

### الاختبار / Testing

- كل تطبيق يُفتح في QEMU بإجراء حقيقي ويُصوَّر، مرتين كاملتين،
  بصفر انهيار (37 تطبيقًا في الإصدار الحالي)، وإقلاع ISO ‏BIOS
  وUEFI مثبت، والمثبّت مختبَر على أقراص افتراضية.

## حدود حالية / Current limits

- لم يُختبر بعد على عتاد حقيقي؛ كل الإثبات QEMU.
- تثبيت تطبيق Flatpak وتشغيل تطبيق أندرويد عبر Waydroid غير
  مثبتين بعد (التهيئة تحتاج شبكة وتنزيلًا كبيرًا).
- الكتابة الصوتية تسجيل+OCR دون تعرف صوتي بعد.
- Secure Boot غير موقّع بعد؛ يجب إيقافه للإقلاع.
- التحديثات A/B الإنتاجية غير مفعّلة؛ النموذج بمفاتيح اختبار.
- Not yet tested on real hardware; all proof is QEMU. Flatpak app
  install and Waydroid Android apps are not yet proven, voice
  typing has no speech recognition yet, Secure Boot is not signed
  yet, and production A/B updates are not enabled.

## البناء / Building

```sh
./build-v04.sh   # يخرج ISO الإصدار الحالي / current release ISO
```

سكربتات بناء الإصدارات السابقة موجودة في المستودع
(`build.sh`، `build-v02.sh`، `build-v021.sh`، `build-v03.sh`).

## التراخيص / Licenses

- سكربتات وكود VeyrionOS: MIT (انظر `LICENSE`).
- نواة لينكس وBusyBox ومكونات أخرى: GPL وغيرها، التفاصيل في
  `LICENSES.md` والمصادر من مواقعها الرسمية بإصدارات مثبتة.
