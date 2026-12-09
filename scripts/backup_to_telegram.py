#!/usr/bin/env python3
"""Firestore'dagi ilova bazasini (appData/mainData) JSON qilib Telegramga yuboradi.

Muhit o'zgaruvchilari:
  TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID  - majburiy (GitHub Secrets'da saqlanadi)
  DRY_RUN=1                             - Telegramga yubormasdan, faylni faqat saqlaydi
  FIREBASE_PROJECT_ID, FIREBASE_API_KEY - ixtiyoriy (standart qiymatlar quyida)
"""
import datetime
import json
import os
import sys
import urllib.error
import urllib.request
import uuid

PROJECT_ID = os.environ.get("FIREBASE_PROJECT_ID", "oylik-hisob-9bbb7")
# Bu Firebase veb-kaliti (script.js'da ham ochiq turadi), maxfiy emas
API_KEY = os.environ.get("FIREBASE_API_KEY", "AIzaSyCqEWxMnmpE9AQ3s1b1IxYbRDrzJN5Vi2A")
FIRESTORE_BASE = os.environ.get("FIRESTORE_BASE", "https://firestore.googleapis.com")
TELEGRAM_API = os.environ.get("TELEGRAM_API", "https://api.telegram.org")
DOC_PATH = "appData/mainData"
TASHKENT = datetime.timezone(datetime.timedelta(hours=5))


def from_firestore(value):
    """Firestore REST'dagi turli (typed) qiymatni oddiy Python/JSON qiymatiga aylantiradi."""
    if "nullValue" in value:
        return None
    if "booleanValue" in value:
        return value["booleanValue"]
    if "integerValue" in value:
        return int(value["integerValue"])
    if "doubleValue" in value:
        d = value["doubleValue"]
        return int(d) if isinstance(d, float) and d.is_integer() else d
    if "stringValue" in value:
        return value["stringValue"]
    if "timestampValue" in value:
        return value["timestampValue"]
    if "referenceValue" in value:
        return value["referenceValue"]
    if "mapValue" in value:
        return {k: from_firestore(v) for k, v in value["mapValue"].get("fields", {}).items()}
    if "arrayValue" in value:
        return [from_firestore(v) for v in value["arrayValue"].get("values", [])]
    return str(value)


def fetch_database():
    url = f"{FIRESTORE_BASE}/v1/projects/{PROJECT_ID}/databases/(default)/documents/{DOC_PATH}?key={API_KEY}"
    try:
        with urllib.request.urlopen(url, timeout=60) as resp:
            doc = json.load(resp)
    except urllib.error.HTTPError as e:
        hint = ""
        if e.code in (401, 403):
            hint = " (Firestore Rules ruxsat bermayapti — Firebase Console > Firestore > Rules'ni tekshiring)"
        raise RuntimeError(f"Firestore HTTP {e.code}{hint}") from e
    return {k: from_firestore(v) for k, v in doc.get("fields", {}).items()}


def multipart(fields, file_field, filename, content):
    boundary = uuid.uuid4().hex
    parts = []
    for name, val in fields.items():
        parts.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{val}\r\n'.encode()
        )
    parts.append(
        (f'--{boundary}\r\nContent-Disposition: form-data; name="{file_field}"; filename="{filename}"\r\n'
         "Content-Type: application/json\r\n\r\n").encode() + content + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def telegram_call(token, method, body, content_type):
    req = urllib.request.Request(
        f"{TELEGRAM_API}/bot{token}/{method}", data=body, headers={"Content-Type": content_type}
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            result = json.load(resp)
    except urllib.error.HTTPError as e:
        # Xato matnida token chiqib ketmasligi uchun faqat Telegram javobini ko'rsatamiz
        raise RuntimeError(f"Telegram HTTP {e.code}: {e.read().decode(errors='replace')[:200]}") from None
    if not result.get("ok"):
        raise RuntimeError(f"Telegram xatosi: {result}")


def send_message(token, chat_id, text):
    body = json.dumps({"chat_id": chat_id, "text": text}).encode()
    telegram_call(token, "sendMessage", body, "application/json")


def send_document(token, chat_id, filename, content, caption):
    body, ctype = multipart({"chat_id": chat_id, "caption": caption}, "document", filename, content)
    telegram_call(token, "sendDocument", body, ctype)


def main():
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    dry = os.environ.get("DRY_RUN") == "1"
    if not dry and (not token or not chat_id):
        print("TELEGRAM_BOT_TOKEN va TELEGRAM_CHAT_ID berilmagan", file=sys.stderr)
        return 1

    now = datetime.datetime.now(TASHKENT)
    try:
        data = fetch_database()
    except Exception as e:  # noqa: BLE001
        print(f"Zaxira xatosi: {e}", file=sys.stderr)
        if token and chat_id and not dry:
            try:
                send_message(token, chat_id, f"⚠️ Oylik Hisob zaxirasi olinmadi: {e}")
            except Exception as e2:  # noqa: BLE001
                print(f"Xabar ham yuborilmadi: {e2}", file=sys.stderr)
        return 1

    backup = {
        "backupDate": now.isoformat(timespec="seconds"),
        "source": f"firestore:{PROJECT_ID}/{DOC_PATH}",
        "data": data,
    }
    content = json.dumps(backup, ensure_ascii=False, indent=2).encode("utf-8")
    filename = f"oylik-hisob-zaxira-{now:%Y-%m-%d}.json"

    works = data.get("workRecords") or {}
    caption = (
        f"📦 Oylik Hisob zaxirasi — {now:%d.%m.%Y %H:%M}\n"
        f"Xodimlar: {len(data.get('employees') or [])}\n"
        f"Tarix yozuvlari: {len(data.get('historyList') or [])}\n"
        f"Davomat kunlari: {len(data.get('attendanceRecords') or {})}\n"
        f"Ishbay ishlari: {len(works)}"
    )

    if dry:
        with open(filename, "wb") as f:
            f.write(content)
        print(f"DRY_RUN: {filename} saqlandi ({len(content)} bayt)\n{caption}")
        return 0

    send_document(token, chat_id, filename, content, caption)
    print(f"Yuborildi: {filename} ({len(content)} bayt)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
