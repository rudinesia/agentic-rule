# Referensi `.verify/config.toml`

`${v.nama}` diganti dari `[vars]`, lalu ditimpa `vars` milik profil aktif. Sintaks shell biasa (`$HOME`, `${HOME}`, `{{.State}}`) tidak tersentuh. Semua path relatif terhadap root repo.

## `[app]`

| Kunci | Arti |
|---|---|
| `name` | Slug (a-z, 0-9, -). Menentukan folder cache, bukti, dan kredensial. |
| `surface` | `web`, `api`, `cli`, `mobile`, `desktop`. Hanya `web` yang membuka browser dan memasang Playwright. |
| `base_url` | Wajib untuk `web`. Dipakai `f.goto()` dan `f.http()`. |
| `route_prefix` | `"/#"` untuk hash router. |
| `repos` | Daftar folder git yang revisinya dicatat di bukti. Default `["."]`. |
| `default_profile` | Profil saat `--profile` tidak diberikan. Default: profil pertama. |

## `[profiles.<nama>]`

| Kunci | Arti |
|---|---|
| `disposable` | `true` hanya bila datanya boleh dihancurkan. `prepare` dan flow `needs_disposable` menolak profil lain. |
| `data_target` | Nama DB/folder yang dibuat ulang oleh `prepare`. Ditolak bila ada di `guard.protected`. |
| `vars` | Nilai yang berbeda di profil ini (port, nama DB, URL). |

`guard.protected` hanya membandingkan **nama** `data_target`. Perintah `prepare` tidak dibaca isinya, jadi pakai `$VERIFY_DATA_TARGET` atau `${v.db_name}` di sana dan jangan menulis nama DB langsung.

## `[[service]]`

Dijalankan sesuai urutan tulis, dihentikan dengan urutan terbalik.

| Kunci | Arti |
|---|---|
| `name` | Wajib. |
| `start` | Perintah shell. Kosong = tidak pernah dijalankan; bila mati, `launch` gagal dengan `hint`. |
| `mode` | `process` (default): berjalan di foreground, dihentikan lewat process group. `command`: perintah selesai sendiri (`docker compose up -d`), wajib punya `stop`. |
| `stop` | Untuk `command`. Hentikan hanya yang dinyalakan, misalnya `docker compose stop api`. |
| `ready_http`, `ready_status` | URL dan daftar kode yang berarti siap (default `[200]`). Redirect tidak diikuti. API yang butuh login: `[401]`. |
| `ready_cmd`, `ready_match` | Exit 0 dan stdout cocok dengan regex. Untuk DB: jalankan query ke tabel nyata, bukan ping. |
| `ready_port` | Port menerima koneksi. Bukti paling lemah; pakai bila tidak ada yang lain. |
| `port` | Port yang harus kosong sebelum `start`. |
| `reuse` | `true` = memakai instance yang sudah jalan dan tidak pernah menghentikannya. Default `false`: `launch` gagal bila sudah ada yang menjawab. |
| `env`, `cwd`, `timeout`, `profiles`, `hint` | Environment tambahan, folder kerja, batas detik (60), profil yang memakai service ini, pesan saat mati. |

Minimal satu `ready_*` wajib ada. Bila beberapa diisi, semuanya harus terpenuhi.

## `[[prepare]]`

`name`, `cmd`, `skip_if` (exit 0 = lewati, kecuali `--force`), `timeout`, `cwd`, `env`, `profiles`. Berjalan berurutan, berhenti pada kegagalan pertama. Jaga agar setiap langkah aman diulang.

## `[[check]]`

`name`, `cmd` (hanya baca), `expect` (regex pada stdout; exit 0 juga wajib), `level` (`fail` atau `warn`), `hint`, `timeout`, `profiles`. Kredensial tersedia sebagai `$CRED_<KUNCI>`, misalnya `$CRED_ADMIN_USERNAME`.

Isi dengan hal yang pernah membuat pengujian gagal tanpa pesan jelas: origin CORS, redirect URI OAuth, frontend mengarah ke backend yang salah, akun terkunci atau password kedaluwarsa.

## `[stores.<nama>]`

| Kunci | Arti |
|---|---|
| `kind` | `sql` (default): satu pernyataan baca, tanpa `;` di tengah dan tanpa backslash. `raw`: query harus cocok penuh dengan salah satu regex di `allow`. |
| `cmd` | Perintah client. Query dikirim lewat stdin dan juga tersedia sebagai `$VERIFY_QUERY`. |
| `stdin` | Template stdin, default `{query}`. |
| `format` | `csv` (default), `tsv`, `json`, `text`. |

Pemeriksaan query mencegah salah ketik, bukan pengaman mutlak. Pakai juga sesi atau user hanya-baca milik database.

## `[browser]`

| Kunci | Arti |
|---|---|
| `mode` | `cdp` (default): satu jendela Chrome/Chromium milik kita, dipakai semua flow. `launch`: Playwright membuka browser baru per flow; wajib untuk Firefox/WebKit. |
| `engine` | `chromium`, `firefox`, `webkit` (untuk `launch`). |
| `headless` | Default `false` agar user bisa melihat. `VERIFY_HEADLESS=1` untuk mesin tanpa layar. |
| `args` | Argumen Chrome tambahan (hanya `cdp`). |
| `width`, `height`, `locale`, `timezone_id` | Pengaturan context. |

Playwright mencatat bahwa koneksi CDP hanya untuk Chromium dan fidelitasnya lebih rendah. Bila sebuah fitur Playwright berperilaku aneh, coba `mode = "launch"` dulu.

## Lokasi di mesin

| Isi | Default | Override |
|---|---|---|
| State, log, profil browser (dihapus `cleanup`) | `~/.cache/verify/<app>/run` | `VERIFY_RUN_DIR` |
| Bukti (tidak pernah dihapus) | `~/verify-evidence/<app>/<run-id>/<flow>/` | `VERIFY_EVIDENCE` |
| Kredensial | `~/.config/verify/<app>/credentials.env` | `VERIFY_CREDS` |
| Venv Playwright, dipakai bersama semua proyek | `~/.cache/verify/venv` | `VERIFY_VENV` |

Lainnya: `CHROME=/path`, `VERIFY_RUN_ID` (menggabungkan beberapa flow dalam satu run), `VERIFY_PROJECT` (root repo bila dijalankan dari luar).
