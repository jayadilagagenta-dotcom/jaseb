import csv
import os

FILENAME = "accounts.csv"

def delete_account(account_name):
    rows = []
    found = False
    with open(FILENAME, newline='', encoding='utf-8') as f:
        rdr = csv.DictReader(f)
        for row in rdr:
            if row['name'].strip().lower() != account_name.strip().lower():
                rows.append(row)
            else:
                found = True
                # Hapus file session juga
                session_file = row['session_file']
                if os.path.exists(session_file):
                    os.remove(session_file)
                    print(f"🗑️ Session file {session_file} dihapus.")
    if not found:
        print(f"❌ Akun '{account_name}' tidak ditemukan di accounts.csv.")
        return

    # Tulis ulang CSV
    with open(FILENAME, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=["name", "api_id", "api_hash", "session_file"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"✅ Akun '{account_name}' berhasil dihapus dari accounts.csv.")

if __name__ == "__main__":
    nama = input("Masukkan nama akun yang ingin dihapus: ")
    delete_account(nama)
