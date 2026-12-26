# HANDOFF — V2Rexo (اپ فیلترشکن اندروید) + ربات تلگرام

> برای دستیار بعدی: کاربر فارسی‌زبانه و برنامه‌نویس نیست؛ از گوشی و ویندوز کار می‌کنه. جواب‌ها **فارسی، کوتاه، قدم‌به‌قدم**. سهمیه‌ی دستیار محدوده؛ کارها رو **دسته‌ای** و تست‌شده تحویل بده. خروجی‌ها رو با `present_files` بده. گیت‌هاب: `farnam122`. اندروید رو نمی‌شه تو sandbox کامپایل کرد (SDK/Maven نیست)؛ فقط با CI گیت‌هاب راستی‌آزمایی می‌شه، پس **هیچ‌وقت نگو بیلد می‌شه مگه CI نشون بده**. ابزارهای مفید تو sandbox: `actionlint-py` برای ورک‌فلو، `kotlinc` (دانلود از GitHub releases) فقط برای چک ساختار/سینتکس Kotlin.

## پروژه‌ی تمیز (ریپوی جدید کاربر)
```
.github/workflows/build.yml        ورودی‌ها: mode (build|check)، release_tag، abis
.github/workflows/build-ovpn.yml   موتور OpenVPN (آزمایشی)
customize.json / customize.py / icon.png
android/*.kt                       V2RexoPalette.kt, V2RexoHome.kt, AdminActivity.kt
server/                            server.py (aiohttp), requirements, .env.example, update-server.service
engines/openvpn/ovpn_prepare.py
```
روش: CI سورس `2dust/v2rayNG` رو روی کامیت پین‌شده `c149b06cdcc7b548e83e2146be3cf268db8442b0` کلون می‌کنه، hev + libv2ray.aar رو آماده می‌کنه، `customize.py` رو اجرا می‌کنه، و `assemblePlaystoreRelease` می‌سازه (`mode=check` فقط `compilePlaystoreDebugKotlin`). NDK `30.0.16248370`.

### کاری که `customize.py` می‌کنه (همه روی سورس واقعی تست شده، کامپایل اندروید نه)
برند (اسم، applicationId، نسخه، آیکن از `icon.png`)، رنگ‌های Theme.kt، تم تیره‌ی پیش‌فرض و خاموش کردن Dynamic Color، `isXray()=true`، اشاره‌ی چک‌آپدیت و لینک سورس به `github_repo`؛ و مرحله‌ی جدید:
- کپی `android/*.kt` به `ui/mobile/v2rexo/`؛ پالت پیش‌فرض از رنگ‌های customize.json؛
- `AppConfig`: `PREF_THEME_PALETTE` و `UPDATE_SERVER`؛
- `Theme.kt`: `colorConfigType/colorFabActive` پویا (getter) و `baseScheme.copy(...)` با پالت انتخابی؛
- `SettingsActivity`: آیتم «رنگ تم»؛ `AboutActivity`: ۷ تپ روی بلوک نسخه ← `AdminActivity` (فقط اگر `update_server` ست باشه)؛ مانیفست؛
- `UpdateCheckerManager`: اگر `UPDATE_SERVER` ست باشه از `<server>/update.json` می‌خونه (JSON: version_name, notes, apk_url) وگرنه از Releaseهای گیت‌هاب؛
- `MainScreen.kt`: پس‌زمینه‌ی Aurora (`Modifier.v2rexoBackground`)، Scaffold شفاف، `V2RexoHero` (دکمه‌ی اتصال بزرگ با کمان‌های متحرک) بالای تب‌ها، حذف `MainBottomBar` قدیمی؛ `MainTopBar` شفاف.
هر الگو با `sub1` مطابقت دقیق می‌خواد و اگه نسخه‌ی upstream عوض شده باشه با پیام روشن fail می‌شه.

### سرور آپدیت (`server/server.py`) — تست‌شده کامل (۱۵ سناریو)
`GET /update.json`، `GET /files/<name>.apk`، `POST /admin/check` (urlencoded یا multipart)، `POST /admin/upload` (ترتیب فیلدها: password, version_name, notes, file). پسورد سمت سرور (`ADMIN_PASSWORD` ≥ ۸ کاراکتر)، قفل ۵ خطا/۱۰ دقیقه، نسخه باید بالاتر از منتشرشده باشه، فایل باید APK معتبر باشه (zip با AndroidManifest.xml)، ۳ نسخه‌ی آخر نگه داشته می‌شه. اپ قبل از آپلود `/admin/check` رو می‌زنه تا خطای پسورد واضح باشه.

## وضعیت و کارهای بعدی (اولویت کاربر)
۰. **اول**: کاربر باید `mode=check` رو اجرا کنه؛ اگه خطای کامپایل بود، `e:` خط‌های لاگ رو ازش بگیر و درست کن (کد جدید Kotlin کامپایل‌نشده است: V2RexoHome/AdminActivity/V2RexoPalette و patchهای بالا).
۱. **OpenVPN داخل اپ**: لایسنس ics-openvpn «GPLv2 یا جدیدتر» ⇒ با GPLv3 سازگار. ماژول `main` اون یک *application* است (flavorهای ui/skeleton و ovpn23/ovpn2، CMake، SWIG). `ovpn_prepare.py` اون رو به library تبدیل می‌کنه و `build-ovpn.yml` یک AAR می‌سازه (کامیت `69f3336676a710d048845df11fddc67ced58645a`)؛ **نتیجه‌ی اجرا هنوز گزارش نشده**. بعد از AAR: گذاشتن تو `app/libs`، کپی init از `ICSOpenVPNApplication` (پروسه‌ی `:openvpn`)، حذف اجزای exported کتابخونه از مانیفست با `tools:node="remove"`، صفحه‌ی جدا برای OpenVPN (`.ovpn` ← `ConfigParser` ← `VpnProfile` ← `VPNLaunchHelper`)، فقط یک VpnService فعال در هر لحظه.
۲. تونل DNS (dnstt/SlowDNS): موتور Go جدا؛ کاربر هنوز روشن نکرده منظورش «تنظیم DNS» (که از قبل هست) یا «تونل DNS»ه — بپرس.
۳. بهبود ظاهر: فونت Vazirmatn (OFL) + RTL، کارت‌های شیشه‌ای برای لیست سرورها، بج رنگی پروتکل، کارت سرعت زنده؛ ۳ مرجع کاربر: اپ بنفش با دکمه‌ی پاور بزرگ، اپ سرمه‌ای با «Best server» و نوار شناور، و اپ شیشه‌ای/نارنجی Aimobix. تأکید کاربر: «شبیه اون‌ها ولی سبک خودم، نه کپی».

## ربات فروش تلگرام (جدا از اپ)
`bot.py` (aiogram 3 + SQLite، ~۲۵۰۰ خط) + `bot-hosting.zip` (systemd، `.env`: BOT_TOKEN, OWNER_ID, BRAND, PROXY). امکانات تحویل‌شده: فروش با کارت‌به‌کارت/کیف پول، کد تخفیف، دعوت و پورسانت، گزارش، اعلان فروش به چنل، عضویت اجباری، لیست اعضا، مسدودسازی، بکاپ خودکار، آپدیت درون‌ربات، ضداسپم، احراز هویت (شماره + عکس کارت، پیش‌فرض روشن). کاربر خواسته نوع کسب‌وکار ربات «ساده‌تر» بشه (هنوز تصمیم نگرفته)؛ ایده‌های ثبت‌شده: تشخیص رسید تکراری، خاموش/روشن محصول، یادآوری سفارش معطل، قیمت خودکار از نرخ دلار، VIP، نظرسنجی، همگانی هدفمند، پرداخت خودکار TON با آدرس ولت از پنل. فایل `bot.py` رو از خود کاربر بخواه.
