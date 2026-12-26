# V2Rexo — پروژه‌ی تمیز و کامل

اپ فیلترشکن اندروید V2Rexo (بر پایه‌ی هسته‌ی Xray و v2rayNG) با ظاهر و قابلیت‌های اختصاصی. بیلد همه‌اش روی گیت‌هاب انجام می‌شه.

## توی این پروژه چی هست
| فایل / پوشه | کارش |
|---|---|
| `.github/workflows/build.yml` | ساخت APK (حالت `check` برای چک سریع کد، حالت `build` برای APK کامل) |
| `customize.json` | تنظیمات تو: اسم، رنگ‌ها، تم، ریپوی آپدیت، آدرس سرور آپدیت |
| `customize.py` | تنظیمات بالا رو روی سورس اعمال می‌کنه و کدهای جدید رو داخل اپ می‌ذاره |
| `icon.png` | لوگوی V2Rexo (آیکن اپ) |
| `android/` | کدهای جدید اپ: صفحه‌ی اصلی با دکمه‌ی اتصال بزرگ، پالت رنگی، پنل مدیریت |
| `server/` | سرور آپدیت (روی VPS) برای آپلود فایل آپدیت با پسورد |
| `engines/openvpn/` + `build-ovpn.yml` | مرحله‌ی آزمایشی موتور OpenVPN (اختیاری، بعداً) |
| `HANDOFF.md` | خلاصه‌ی کل پروژه برای ادامه دادن با دستیار دیگه |

## قابلیت‌های اپ
- **صفحه‌ی اصلی جدید:** پس‌زمینه‌ی مشکی-آبی با درخشش، دکمه‌ی اتصال بزرگ با حلقه‌های چرخان (وقتی وصل می‌شی سبز-فیروزه‌ای می‌شه)، وضعیت اتصال و دکمه‌ی تست پینگ، زیرش تب ساب‌ها و لیست کانفیگ‌ها.
- **رنگ تم:** Settings ← «رنگ تم (Theme color)»: ۶ رنگ (پیش‌فرض آبی، فیروزه‌ای، بنفش، سبز، نارنجی، صورتی). حالت روشن/تیره/سیستم هم از Settings ← «تنظیمات حالت رابط کاربری».
- **پنل مدیریت:** تو «درباره‌ی اپ» (About) **۷ بار پشت‌سرهم روی بلوک شماره‌ی نسخه بزن**. صفحه‌ی مدیریت باز می‌شه: پسورد، شماره‌ی نسخه، توضیحات، انتخاب فایل APK و آپلود. فقط وقتی کار می‌کنه که `update_server` رو تو `customize.json` گذاشته باشی.
- **چک آپدیت:** اگه `update_server` خالی باشه از Releaseهای گیت‌هاب می‌خونه، اگه پر باشه از سرور خودت.
- پروتکل‌ها: VLESS، VMess، Trojan، Shadowsocks، WireGuard، Hysteria2، لینک ساب، تست پینگ، DNS. (OpenVPN و تونل DNS هنوز نیستن.)

## راه‌اندازی (روی کامپیوتر)
1. تو github.com یه **ریپوی جدید Public** بساز.
2. این زیپ رو باز کن. داخل پوشه‌ی `v2rexo` **همه‌ی فایل‌ها و پوشه‌ها** رو انتخاب کن و بکش داخل صفحه‌ی ریپو (لینک «uploading an existing file»)، بعد **Commit changes**.
   - اگه پوشه‌ی `.github` آپلود نشد: **Add file ← Create new file** و اسم `.github/workflows/build.yml` رو بنویس، محتوای `build.yml` رو paste کن. (دقیقاً داخل `.github/workflows/`.)
3. فایل `customize.json` رو باز کن، `github_repo` رو بذار `اسم-کاربری-تو/اسم-ریپو`.
4. **اول چک سریع:** تب **Actions ← Build APK ← Run workflow**، `mode` رو **check** بذار. حدود ۱۰ دقیقه. اگه ✅ شد، کد جدید کامپایل می‌شه.
   - اگه ❌ شد: روی مرحله‌ی **Compile check** بزن و چند خط آخر (خطوطی که `e: ` دارن) رو برای من یا دستیار بفرست.
5. بعد **Run workflow** با `mode = build` و `release_tag = v1.0.0`. APK از بخش **Releases** (یا Artifacts) دانلود می‌شه.
6. برای هر بیلد بعدی: `version_name` رو بالاتر ببر (مثلاً `1.0.1`) و تگ جدید (`v1.0.1`) بنویس. تگ تکراری ارور می‌ده.

> صادقانه: کدهای جدید اپ (صفحه‌ی اصلی، پنل مدیریت، پالت) روی سورس واقعی اعمال و از نظر ساختار چک شدن، ولی **روی اندروید کامپایل نشدن**؛ اولین بیلد ممکنه چند خطای کوچیک بده. حالت `check` دقیقاً برای همینه تا هر دور ۱۰ دقیقه باشه نه ۴۰.

## سرور آپدیت (برای پنل مدیریت)
روی یه VPS (می‌تونه همونی باشه که ربات تلگرام روشه):
```bash
sudo apt update && sudo apt install -y python3-venv unzip
sudo adduser --system --group --home /opt/v2rexo-server v2rexo
# پوشه‌ی server/ رو بریز تو /opt/v2rexo-server
cd /opt/v2rexo-server
sudo python3 -m venv venv
sudo ./venv/bin/pip install -r requirements.txt
sudo cp .env.example .env && sudo nano .env      # پسورد مدیر و آدرس عمومی
sudo chown -R v2rexo:v2rexo /opt/v2rexo-server
sudo cp update-server.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now update-server
```
- **HTTPS (خیلی پیشنهادی)** با یه دامنه که به سرور اشاره کنه: `sudo apt install -y caddy`، بعد تو `/etc/caddy/Caddyfile` بنویس `updates.example.com { reverse_proxy 127.0.0.1:8088 }` و `sudo systemctl reload caddy`. تو `.env` هم `TRUST_PROXY=1` و `PUBLIC_URL=https://updates.example.com` بذار.
- بدون دامنه هم می‌شه با `http://آی‌پی:8088` کار کرد، ولی پسورد بدون رمزنگاری می‌ره؛ پسورد قوی و یکتا بذار.
- بعدش تو `customize.json` مقدار `update_server` رو بذار همون آدرس و دوباره بیلد بگیر.
- ورود اشتباه پسورد ۵ بار = قفل ۱۰ دقیقه‌ای. نسخه‌ی جدید باید از نسخه‌ی منتشرشده بالاتر باشه. ۳ نسخه‌ی آخر نگه داشته می‌شه.

## OpenVPN (بعداً)
ورک‌فلو **Build OpenVPN engine** موتور OpenVPN for Android رو به‌صورت جدا می‌سازه تا ببینیم داخل بیلد ما کامپایل می‌شه. هنوز به اپ وصل نشده.
