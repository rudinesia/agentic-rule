# Resep per stack

Titik awal, bukan jawaban akhir. Utamakan perintah dari dokumentasi repo. Untuk flag CLI, cocokkan dengan versi di lockfile lewat Context7 sebelum menulisnya ke `config.toml`.

## Yang harus ditemukan

| Pertanyaan | Tempat mencari |
|---|---|
| Perintah menjalankan | README, `AGENTS.md`, `package.json` scripts, `Makefile`, `composer.json`, `pyproject.toml`, `Procfile`, `docker-compose*.yml` |
| Port dan URL API | `.env*`, konfigurasi dev server, compose `ports:` |
| Origin yang diizinkan | Konfigurasi CORS, redirect URI OAuth/SSO, trusted hosts |
| Endpoint siap | Health check, atau endpoint yang menjawab 401 tanpa login |
| Layanan luar | URL email, pembayaran, storage, dan API pihak ketiga di `.env*`. **Pastikan tidak ada yang mengarah ke produksi**; timpa lewat `env` service. |
| Data awal | Migration, seeder, dump, fixture. Buktikan bahwa migration dari DB kosong benar-benar menghasilkan aplikasi yang bisa dipakai. |
| Gerbang login | OTP, MFA, consent, password kedaluwarsa, batas sesi per user |
| Selector yang sudah ada | Spec Playwright/Cypress, `data-testid`, `aria-label`, page object |

## Dev server

- **Kunci portnya.** Banyak dev server pindah ke port lain bila port terpakai, sehingga kita menguji instance yang salah. Pakai opsi strict bila ada (Vite: `--port 5173 --strictPort`).
- **Siap berarti bisa dipakai.** Dev server menjawab 200 sebelum kode selesai di-compile. Tambahkan `ready_cmd` yang mengambil file entry bila kompilasi sering gagal.
- **Hindari auto-reload** saat menguji bila kode sedang diedit di tempat lain.
- **Aplikasi terkompilasi** (Go, Rust, Java, .NET): beri `timeout` cukup untuk build pertama.

## Docker Compose

```toml
[[service]]
name = "stack"
mode = "command"
start = "docker compose up -d db api"
stop = "docker compose stop db api"
ready_http = "${v.api_url}/health"
reuse = true
```
Jangan memakai `down -v` sebagai `stop`: volume user ikut terhapus. Untuk stack terpisah, pakai nama proyek sendiri (`docker compose -p <app>-verify ...`) dan port lain di profil `fresh`.

## Penyimpanan data hanya-baca

MySQL/MariaDB dalam container, password tetap di dalam container:
```toml
[stores.main]
cmd = '''docker exec -i ${v.db_container} sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysql -uroot -B --default-character-set=utf8mb4 "$0"' ${v.db_name}'''
stdin = "SET SESSION TRANSACTION READ ONLY; START TRANSACTION READ ONLY; {query}\n; COMMIT;\n"
format = "tsv"
```

PostgreSQL:
```toml
[stores.main]
cmd = "docker exec -i -e PGOPTIONS='-c default_transaction_read_only=on' ${v.db_container} psql -X --csv -v ON_ERROR_STOP=1 -U ${v.db_user} ${v.db_name}"
stdin = "{query}\n;\n"
format = "csv"
```

SQLite:
```toml
[stores.main]
cmd = "sqlite3 -readonly -csv -header ${v.db_file}"
stdin = "{query}\n;\n"
```

Redis (`raw`, hanya perintah baca):
```toml
[stores.cache]
kind = "raw"
cmd = "docker exec -i ${v.redis_container} redis-cli"
allow = ['(GET|TTL|TYPE|HGETALL|LRANGE|SMEMBERS|EXISTS) [\w:. -]+']
format = "text"
```

Database lain (MongoDB, SQL Server, Firestore, ...): ambil perintah client dan cara sesi hanya-baca dari Context7, lalu uji dua hal: satu query baca berhasil, dan satu percobaan tulis **ditolak**. Lakukan percobaan tulis itu hanya di data sekali pakai.

## Email

Mailpit: isi `vars.mailpit_url`, lalu `wait_mail(to, since=now(), subject="OTP")` di flow. Membaca pesan lewat API menandainya sudah dibaca. Penampung lain: tulis helper di `flows/ui.py`.
