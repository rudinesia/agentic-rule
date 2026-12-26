---
name: verify-app
description: Menjalankan aplikasi seperti user sungguhan dan mengumpulkan bukti (screenshot dengan elemen bergaris merah, transkrip CLI, respons API, query database hanya-baca) untuk membuktikan Acceptance Criteria. Berlaku untuk repo dan tech stack apa pun. Gunakan SETELAH Engineering Task dieksekusi dan SEBELUM commit, atau saat user menyebut "verifikasi", "pengujian", "uji E2E", "buktikan fiturnya jalan", "cek di browser", "laporan uji", "setup verify", atau "rawat peta verifikasi".
---

# ✅ Verify App Skill

Skill ini membuktikan fitur lewat aplikasi yang berjalan, bukan lewat klaim. Mesinnya generik; semua yang khusus proyek ada di folder `.verify/` di root repo.

> ⚠️ **WORKFLOW RULE**: Jangan menyatakan fitur "sudah jalan" tanpa bukti dari skill ini. Setelah laporan selesai, agent WAJIB berhenti dan menunggu review PM sebelum commit.

```
.verify/                  # milik proyek, di-commit
├── config.toml           # service, profil data, store, akun, pemeriksaan
├── features/             # peta fitur: cara mencapai, marker, bukti, jebakan
└── flows/                # skrip perjalanan user; ui.py = langkah bersama
```

Di bawah ini `V` berarti `python3 <folder skill ini>/scripts/verify.py`, dijalankan dari dalam repo. Contoh: `python3 .claude/skills/verify-app/scripts/verify.py doctor`.

**Dependency:** Python ≥ 3.11 di Linux, macOS, atau WSL. Surface web butuh Chrome/Chromium; Playwright dipasang `V setup` ke venv sendiri. TUI butuh `tmux`. Sisanya mengikuti stack proyek.

---

## 🧭 Pilih Mode

| Keadaan | Mode |
|---|---|
| Belum ada `.verify/config.toml` | **A. Setup**, lalu B |
| `.verify/` sudah ada, ada fitur yang perlu dibuktikan | **B. Verifikasi** |
| Marker atau flow sudah tidak cocok, atau user meminta perawatan | **C. Perawatan** |

---

## A. Setup (sekali per repo)

1. **Pelajari repo, bukan user.** Baca `AGENTS.md`/`CLAUDE.md`, README, file dependency beserta lockfile, `.env*` (nama variabel dan URL; jangan menampilkan secret), dan harness uji yang ada. Tentukan surface, cara menjalankan, tanda siap, login, dan tempat data, dengan panduan [stack-recipes.md](references/stack-recipes.md).
2. **Konfirmasi flag CLI dan API library** dengan Context7 sesuai versi di lockfile bila ragu.
3. **Tanyakan hanya yang tidak bisa diamati**, dalam satu kali tanya: akun uji mana yang boleh dipakai, data mana milik user, dan apakah instance yang sedang jalan boleh dipakai bersama.
4. Jalankan `V init`, lalu isi `.verify/config.toml` ([config.md](references/config.md)). Masukkan nama data milik user ke `guard.protected`, dan pastikan tidak ada service yang mengarah ke produksi.
5. Jalankan `V setup`. User sendiri yang mengisi password di file kredensial. Bila browser belum ada, minta izin sebelum `V setup --install-browser` karena perintah ini mengunduh browser.
6. Tulis peta untuk 3–5 fitur utama ([feature-map.md](references/feature-map.md)), dan sesuaikan `flows/ui.py`.
7. **Buktikan setup-nya:** `launch` → `doctor` → satu flow → `cleanup`, lalu pastikan bukti masih ada. Setup yang belum pernah dijalankan masih berupa draft; katakan begitu.

## B. Verifikasi fitur

1. **Susun daftar uji.** Baca `[modul]-task.md`, `[modul]-user-story.md`, `.verify/features/README.md`, dan file fiturnya. Petakan setiap Acceptance Criteria ke satu langkah yang bisa diamati, termasuk jalur gagal dan batas hak akses per role. Tanpa dokumen itu, susun dari permintaan user dan diff.
2. **Pilih profil.** Perjalanan yang mengubah data tanpa bisa memulihkannya butuh profil `disposable` (`V prepare --profile fresh`) dan `needs_disposable=True`. Bila profil itu belum ada, tanya user.
3. `V launch [--profile P]`, lalu `V doctor`. Jangan lanjut bila tidak `healthy`.
4. **Pakai flow yang ada, atau tulis yang baru** di `.verify/flows/` ([surfaces.md](references/surfaces.md)). Jalankan dengan `V run <flow>`.
5. **Baca hasil sebagai teks.** Buka screenshot hanya bila langkah gagal atau tata letaknya yang diuji.
6. **Bila gagal:** jalankan `V doctor`, lalu periksa layar yang gagal saja. Tentukan penyebabnya: marker usang (perbaiki flow dan peta), atau bug produk (catat dengan `result="FAIL"`, jangan mengubah uji agar lulus). Untuk bug dalam scope task, perbaiki kode lalu jalankan ulang. Di luar scope, laporkan.
7. **Perbarui peta:** marker baru, tanggal `Checked`, jebakan, flow. Lalu `V lint`.
8. **Laporan** (bila diminta, atau untuk serah terima fitur): lihat di bawah.
9. `V cleanup`, lalu Mandatory Stop.

### Exit code flow

| Kode | Arti |
|---|---|
| 0 `OK` | Semua langkah terbukti |
| 1 `FAIL` | Perjalanan berhenti; langkah sesudahnya **belum** diuji |
| 3 `FINDINGS n` | Perjalanan selesai, ada n bug produk tercatat |

## C. Perawatan

1. `V lint`, lalu bandingkan peta dengan route, menu, dan perintah di kode untuk mencari fitur yang belum terdaftar.
2. Jalankan minimal satu flow per fitur. Perbaiki marker, flow, dan peta yang usang.
3. Ubah hanya `.verify/`. Perilaku aplikasi yang rusak dilaporkan, bukan disamarkan di peta.
4. Laporkan cakupan apa adanya: diuji, tidak terjangkau (beserta prasyaratnya), belum diuji.

---

## 🔍 Standar Bukti

- **Jalur user asli.** Tidak ada token suntikan, endpoint khusus uji, baris DB buatan, atau panggilan API sebagai pengganti klik.
- **Aksi dan hasilnya.** Satu bukti saat bertindak, satu bukti keadaan sesudahnya.
- **Bukti kedua untuk efek samping.** Data tersimpan, file dibuat, atau email terkirim dibuktikan lewat `V query`, file di disk, atau kotak masuk uji. Notifikasi sukses saja bukan bukti.
- **Tidak terjangkau tetap dilaporkan**, beserta jalur yang dicoba dan prasyaratnya. Jangan menggantinya dengan jalur lain.

## 🛡️ Isolasi & Keamanan

**DO:**
- Jalankan browser, port, dan data sendiri. Bila berbagi instance user (`reuse = true`), ubah data seminimal mungkin dan pulihkan di dalam flow.
- Uji berurutan. Dua login pada akun yang sama bisa saling memutus sesi; mesin menolak dua flow bersamaan.
- Arahkan layanan luar (email, pembayaran, API pihak ketiga) ke alamat lokal lewat `env`.

**DON'T:**
- Mematikan proses berdasarkan nama atau port. `V cleanup` hanya menghentikan yang dicatat `V launch`.
- Menyetujui consent, syarat, atau mengganti password atas nama pemilik akun tanpa izin user.
- Menampilkan password atau menulisnya ke flow, peta, dan laporan. Nilai di file kredensial disensor otomatis dari output dan bukti teks; screenshot hanya menutup kolom password.
- Mengganti branch, menjalankan migration, atau mengimpor dump ke data user.

## 📄 Laporan

```bash
V report --run <run-id> --out docs/features/[modul]/verifikasi/[topik]-YYYY-MM-DD
```

Hasilnya `steps.json`, gambar, dan `index.html`/`.pdf`. Edit `steps.json` untuk merapikan kalimat, lalu render ulang dengan `V report <folder>`. Tambahkan `summary` pada skenario untuk menghasilkan `summary.html`/`.pdf` yang siap dikirim ke klien: hanya apa yang berubah bagi user, tanpa query atau catatan internal.

```json
"summary": {"text": "Pegawai kini bisa ...", "before": "img/flow/01-a.png", "after": "img/flow/04-b.png"}
```

Urutkan skenario menurut alur, bukan waktu uji. Periksa gambar dan tabel terhadap data pribadi sebelum laporan di-commit atau dikirim. Gabungkan beberapa flow dalam satu laporan dengan menyetel `VERIFY_RUN_ID` yang sama saat menjalankannya.

---

## 📋 Checklist Sebelum Lapor

- [ ] `V doctor` healthy sebelum flow pertama dan setelah setiap kegagalan
- [ ] Setiap AC punya status: terbukti, gagal, atau belum diuji
- [ ] Efek samping punya bukti kedua
- [ ] Data user yang berubah sudah dipulihkan
- [ ] Peta diperbarui dan `V lint` bersih
- [ ] `V cleanup` sudah dijalankan dan bukti masih ada

## 🛑 Mandatory Stop — Menunggu Review PM

```
✅ Verifikasi selesai: [Nama Fitur]

📋 Hasil per Acceptance Criteria:
- US-[MODUL]-01 / AC-1: TERBUKTI — flow [nama], langkah [n]
- US-[MODUL]-01 / AC-2: GAGAL — [yang terjadi vs yang diharapkan]
- US-[MODUL]-02 / AC-1: BELUM DIUJI — [prasyarat yang tidak terpenuhi]

📄 Bukti: [folder bukti atau laporan]
🧪 Profil & revisi: [profil], [branch@commit]
🧹 Perubahan data: [tidak ada / dipulihkan / tersisa: ...]

Jika sudah sesuai, ketik: "Lanjut Commit"
Jika ada yang perlu diperbaiki, sebutkan AC-nya.

⏸️ Saya menunggu konfirmasi sebelum melanjutkan.
```
