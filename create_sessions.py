import os
import csv
from telethon.sync import TelegramClient
from telethon.errors import SessionPasswordNeededError

ACCOUNTS_FILE = "accounts.csv"
SESSION_DIR = "sessions"

if not os.path.exists(SESSION_DIR):
    os.makedirs(SESSION_DIR)

def parse_duration_input(dur_str):
    unit = dur_str[-1]
    value = int(dur_str[:-1])
    if unit == "h":
        return value
    elif unit == "d":
        return value * 24
    elif unit == "m":
        return value * 24 * 30
    else:
        return None

accounts = []

n = int(input("Berapa akun ingin dibuat sessions? "))
for i in range(n):
    print(f"\n== Akun {i+1} ==")
    name = input("Nama akun: ").strip()
    api_id = int(input("API ID: ").strip())
    api_hash = input("API Hash: ").strip()
    session_file = input("Nama file session (contoh: akun1.session): ").strip()
    
    while True:
        dur = input("Durasi aktif (contoh 12h, 1d, 7d, 1m): ").strip()
        dur_hours = parse_duration_input(dur)
        if dur_hours:
            break
        print("Format salah! Gunakan contoh 12h, 1d, 7d, 1m.")
    
    # buat session
    client = TelegramClient(os.path.join(SESSION_DIR, session_file), api_id, api_hash)
    client.start()
    try:
        me = client.get_me()
        print(f"✅ Session berhasil dibuat untuk {me.first_name}")
    except SessionPasswordNeededError:
        print("⚠️ Akun memiliki 2FA, login manual di Telegram dulu.")
    client.disconnect()
    
    accounts.append({
        "name": name,
        "api_id": api_id,
        "api_hash": api_hash,
        "session_file": session_file,
        "duration_hours": dur_hours
    })

# simpan ke CSV
with open(ACCOUNTS_FILE, "w", newline="", encoding="utf-8") as f:
    fieldnames = ["name","api_id","api_hash","session_file","duration_hours"]
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    for acc in accounts:
        writer.writerow(acc)

print("\n✅ Semua session dan durasi akun tersimpan di accounts.csv")
