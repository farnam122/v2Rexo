#!/usr/bin/env python3
"""سرور آپدیت V2Rexo.

- GET  /update.json          آخرین نسخه (اپ ازش برای «چک آپدیت» استفاده می‌کنه)
- GET  /files/<name>.apk     دانلود APK
- POST /admin/check          بررسی پسورد مدیر
- POST /admin/upload         آپلود نسخه‌ی جدید (فیلدها به این ترتیب: password, version_name, notes, file)

تنظیمات از متغیرهای محیطی (یا فایل .env کنار همین فایل):
  ADMIN_PASSWORD   (لازم، حداقل ۸ کاراکتر)
  PUBLIC_URL       آدرس عمومی سرور، مثل https://updates.example.com (اگه خالی باشه از هدر Host ساخته می‌شه)
  PORT=8088  HOST=0.0.0.0  DATA_DIR=./data  MAX_UPLOAD_MB=300  TRUST_PROXY=0
"""
import hashlib
import hmac
import json
import os
import re
import secrets
import sys
import time
import zipfile
from pathlib import Path

from aiohttp import web


def load_env():
    p = Path(__file__).with_name(".env")
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


load_env()
PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
PUBLIC_URL = os.environ.get("PUBLIC_URL", "").rstrip("/")
PORT = int(os.environ.get("PORT", "8088"))
HOST = os.environ.get("HOST", "0.0.0.0")
DATA = Path(os.environ.get("DATA_DIR", str(Path(__file__).with_name("data"))))
FILES = DATA / "files"
META = DATA / "update.json"
MAX_BYTES = int(os.environ.get("MAX_UPLOAD_MB", "300")) * 1024 * 1024
TRUST_PROXY = os.environ.get("TRUST_PROXY", "0") == "1"
VERSION_RE = re.compile(r"^\d+(\.\d+){0,3}$")
KEEP_FILES = 3
FAILS = {}  # ip -> [timestamps]
FAIL_LIMIT, FAIL_WINDOW = 5, 600


def jerr(status, msg):
    return web.json_response({"ok": False, "error": msg}, status=status)


def client_ip(request):
    if TRUST_PROXY:
        xff = request.headers.get("X-Forwarded-For", "")
        if xff:
            return xff.split(",")[0].strip()
    return request.remote or "?"


def is_blocked(ip):
    now = time.time()
    FAILS[ip] = [t for t in FAILS.get(ip, []) if now - t < FAIL_WINDOW]
    return len(FAILS[ip]) >= FAIL_LIMIT


def password_ok(candidate):
    return hmac.compare_digest(candidate.encode("utf-8"), PASSWORD.encode("utf-8"))


def vtuple(v):
    return tuple(int(x) for x in v.split("."))


def current_meta():
    try:
        return json.loads(META.read_text(encoding="utf-8"))
    except Exception:
        return None


def base_url(request):
    if PUBLIC_URL:
        return PUBLIC_URL
    scheme = request.headers.get("X-Forwarded-Proto", request.scheme) if TRUST_PROXY else request.scheme
    return f"{scheme}://{request.host}"


async def update_json(request):
    meta = current_meta() or {"version_name": "0.0.0", "notes": "", "apk_url": ""}
    return web.json_response(meta, headers={"Cache-Control": "no-store"})


async def get_file(request):
    name = request.match_info["name"]
    if not re.fullmatch(r"[A-Za-z0-9._-]+\.apk", name):
        raise web.HTTPNotFound()
    path = FILES / name
    if not path.is_file():
        raise web.HTTPNotFound()
    return web.FileResponse(path, headers={"Content-Type": "application/vnd.android.package-archive"})


async def read_text_part(part, limit=4000):
    data = await part.read(decode=True)
    return data.decode("utf-8", "replace")[:limit]


async def admin_check(request):
    ip = client_ip(request)
    if is_blocked(ip):
        return jerr(429, "تلاش‌های ناموفق زیاد بود. ۱۰ دقیقه بعد دوباره امتحان کن.")
    if request.content_type.startswith("multipart/"):
        reader = await request.multipart()
        part = await reader.next()
        pw = await read_text_part(part) if part is not None and part.name == "password" else ""
    else:
        pw = str((await request.post()).get("password", ""))[:4000]
    if not password_ok(pw):
        FAILS.setdefault(ip, []).append(time.time())
        return jerr(401, "پسورد اشتباهه")
    return web.json_response({"ok": True})


async def admin_upload(request):
    ip = client_ip(request)
    if is_blocked(ip):
        return jerr(429, "تلاش‌های ناموفق زیاد بود. ۱۰ دقیقه بعد دوباره امتحان کن.")
    reader = await request.multipart()
    authed = False
    fields = {}
    tmp_path = None
    sha = hashlib.sha256()
    size = 0
    try:
        while True:
            part = await reader.next()
            if part is None:
                break
            if part.name == "file":
                if not authed:
                    return jerr(400, "ترتیب فیلدها درست نیست (پسورد باید اول بیاد)")
                version = fields.get("version_name", "").strip()
                if not VERSION_RE.match(version):
                    return jerr(400, "شماره‌ی نسخه درست نیست؛ مثل 1.0.1 بنویس")
                cur = current_meta()
                if cur and vtuple(version) <= vtuple(cur["version_name"]):
                    return jerr(400, f"نسخه باید از نسخه‌ی منتشرشده ({cur['version_name']}) بالاتر باشه")
                FILES.mkdir(parents=True, exist_ok=True)
                tmp_path = FILES / f".upload-{secrets.token_hex(6)}.tmp"
                with open(tmp_path, "wb") as f:
                    while True:
                        chunk = await part.read_chunk(256 * 1024)
                        if not chunk:
                            break
                        size += len(chunk)
                        if size > MAX_BYTES:
                            return jerr(413, "فایل خیلی بزرگه")
                        sha.update(chunk)
                        f.write(chunk)
            else:
                fields[part.name] = await read_text_part(part)
                if part.name == "password":
                    if not password_ok(fields["password"]):
                        FAILS.setdefault(ip, []).append(time.time())
                        return jerr(401, "پسورد اشتباهه")
                    authed = True
        if not authed:
            return jerr(401, "پسورد ارسال نشد")
        if tmp_path is None or size == 0:
            return jerr(400, "فایلی ارسال نشد")
        try:
            with zipfile.ZipFile(tmp_path) as z:
                if "AndroidManifest.xml" not in z.namelist():
                    raise zipfile.BadZipFile("no manifest")
        except zipfile.BadZipFile:
            return jerr(400, "این فایل APK معتبر نیست")
        version = fields["version_name"].strip()
        final_name = f"V2Rexo-{version}.apk"
        os.replace(tmp_path, FILES / final_name)
        tmp_path = None
        meta = {
            "version_name": version,
            "notes": fields.get("notes", "").strip()[:2000],
            "apk_url": f"{base_url(request)}/files/{final_name}",
            "size": size,
            "sha256": sha.hexdigest(),
            "updated_at": int(time.time()),
        }
        tmp_meta = META.with_suffix(".tmp")
        tmp_meta.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp_meta, META)
        apks = sorted(FILES.glob("V2Rexo-*.apk"), key=lambda p: p.stat().st_mtime, reverse=True)
        for old in apks[KEEP_FILES:]:
            old.unlink(missing_ok=True)
        return web.json_response({"ok": True, "version_name": version, "apk_url": meta["apk_url"]})
    finally:
        if tmp_path is not None and tmp_path.exists():
            tmp_path.unlink(missing_ok=True)


async def health(request):
    return web.json_response({"ok": True})


def make_app():
    app = web.Application(client_max_size=1024 ** 2)
    app.add_routes([
        web.get("/update.json", update_json),
        web.get("/files/{name}", get_file),
        web.post("/admin/check", admin_check),
        web.post("/admin/upload", admin_upload),
        web.get("/health", health),
    ])
    return app


if __name__ == "__main__":
    if len(PASSWORD) < 8:
        sys.exit("ADMIN_PASSWORD باید حداقل ۸ کاراکتر باشه (تو فایل .env کنار server.py بذارش).")
    FILES.mkdir(parents=True, exist_ok=True)
    web.run_app(make_app(), host=HOST, port=PORT)
