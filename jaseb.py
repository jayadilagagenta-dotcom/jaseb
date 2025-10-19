import asyncio
import csv
import os
import time
from telethon import TelegramClient, errors
from telethon.tl.functions.channels import JoinChannelRequest
from telethon.tl.functions.messages import ForwardMessagesRequest
from colorama import Fore, init

init(autoreset=True)

ACCOUNTS_FILE = "accounts.csv"
TARGETS_FILE = "targets.txt"
SESSION_DIR = "sessions"

if not os.path.exists(SESSION_DIR):
    os.makedirs(SESSION_DIR)


# === Load data akun dan target ===
def load_accounts():
    with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_targets():
    with open(TARGETS_FILE, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


# === Buat client ===
async def create_client(account):
    session_path = os.path.join(SESSION_DIR, account["session_file"])
    client = TelegramClient(session_path, int(account["api_id"]), account["api_hash"])
    await client.connect()
    if not await client.is_user_authorized():
        raise Exception(f"Akun {account['name']} belum login.")
    return client


# === Ambil pesan dari Saved Messages ===
async def get_saved_messages(client, limit=10):
    msgs = []
    async for msg in client.iter_messages("me", limit=limit):
        if not msg.message and not msg.media:
            continue
        msgs.append(msg)
    return list(reversed(msgs))


# === Worker utama per akun ===
async def worker(account, targets, footer, msg_data, delay_session, drop_author):
    name = account["name"]
    duration_hours = int(account["duration_hours"])
    end_time = time.time() + duration_hours * 3600

    while time.time() < end_time:
        try:
            client = await create_client(account)
            me = await client.get_me()
            print(Fore.CYAN + f"\n[{name}] ✅ Connected as {me.first_name}")

            cycle = 1
            while time.time() < end_time:
                print(Fore.MAGENTA + f"\n[{name}] 🔁 Memulai sesi ke-{cycle}...")

                for target in targets:
                    try:
                        try:
                            await client(JoinChannelRequest(target))
                        except Exception:
                            pass

                        for msg_info in msg_data:
                            # Cek apakah pesan masih aktif
                            if time.time() > msg_info["expire_at"]:
                                continue

                            msg = msg_info["msg"]
                            if msg_info["type"] == "f":
                                await client(ForwardMessagesRequest(
                                    from_peer="me",
                                    id=[msg.id],
                                    to_peer=target,
                                    drop_author=drop_author
                                ))
                            elif msg_info["type"] == "t":
                                content = msg.text or ""
                                full_text = f"{content}\n\n────────────\n{footer}" if footer else content
                                await client.send_message(target, full_text)

                        print(Fore.GREEN + f"[{name}] ✅ Kirim pesan aktif → {target}")

                    except errors.FloodWaitError as e:
                        print(Fore.YELLOW + f"[{name}] ⚠️ FloodWait {e.seconds}s — skip target.")
                        await asyncio.sleep(2)
                        continue
                    except Exception as e:
                        print(Fore.RED + f"[{name}] ❌ Gagal kirim ke {target}: {e}")
                        await asyncio.sleep(1)

                print(Fore.CYAN + f"[{name}] 💤 Jeda {delay_session} detik sebelum sesi berikutnya...\n")
                await asyncio.sleep(delay_session)
                cycle += 1

            print(Fore.YELLOW + f"[{name}] ⏰ Waktu akun habis, disconnect.")
            await client.disconnect()
            return

        except Exception as e:
            print(Fore.RED + f"[{name}] ⚠️ Error utama: {e}")
            await asyncio.sleep(10)


# === MAIN ===
async def main():
    print(Fore.CYAN + "\n🚀 JASEB Auto Forward v8 — Durasi Pesan Individual ✅\n")

    targets = load_targets()
    accounts = load_accounts()

    print(Fore.YELLOW + f"📋 Total target ditemukan: {len(targets)}")
    print(Fore.YELLOW + f"📂 Total akun aktif: {len(accounts)}\n")

    footer = input(Fore.YELLOW + "Footer (kosongkan jika tidak mau): ").strip()
    msg_limit = int(input(Fore.YELLOW + "Jumlah pesan yang akan ditampilkan: ") or 5)

    dummy_client = await create_client(accounts[0])
    messages = await get_saved_messages(dummy_client, limit=msg_limit)

    msg_data = []
    print(Fore.CYAN + "\nPilih jenis & durasi pesan (f = forward, t = teks + footer, s = skip)\n")
    for i, msg in enumerate(messages, start=1):
        preview = msg.text[:40].replace("\n", " ") if msg.text else "<media>"
        print(Fore.YELLOW + f"{i}. {preview}")

        jenis = input(Fore.GREEN + "  ➤ (f/t/s): ").strip().lower() or "s"
        if jenis == "s":
            continue

        durasi_input = input(Fore.CYAN + "  ⏳ Durasi aktif (contoh: 1d / 12h / 30d): ").strip().lower()
        if durasi_input.endswith("d"):
            durasi_detik = int(durasi_input[:-1]) * 86400
        elif durasi_input.endswith("h"):
            durasi_detik = int(durasi_input[:-1]) * 3600
        else:
            durasi_detik = 86400  # default 1 hari

        expire_at = time.time() + durasi_detik
        msg_data.append({"msg": msg, "type": jenis, "expire_at": expire_at})

    await dummy_client.disconnect()

    delay_session = float(input(Fore.YELLOW + "Jeda antar sesi (detik): ") or 180)
    mode = input(Fore.CYAN + "Kirim sebagai forward asli? (y/n): ").strip().lower()
    drop_author = False if mode == "y" else True

    print(Fore.GREEN + f"\n✅ Mode: {'Forward Asli' if not drop_author else 'Tanpa Label Forward'}")
    print(Fore.GREEN + "✅ Tiap pesan punya waktu aktif sendiri\n")

    tasks = [
        worker(acc, targets, footer, msg_data, delay_session, drop_author)
        for acc in accounts
    ]
    await asyncio.gather(*tasks)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print(Fore.RED + "\n❌ Dihentikan manual oleh pengguna.")
