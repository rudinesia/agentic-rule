---
name: panduan-pengguna
description: Membuat, menyelaraskan, atau mengaudit halaman Panduan Pengguna di aplikasi layanan berbasis boilerplate Tekvora Mono Core (Laravel + Inertia + Vue) — diagram alur global dan per modul, penjelasan role yang terlibat, langkah per role, screenshot bertanda kontras tinggi yang bisa di-zoom, gaya bahasa untuk ASN nonteknis, dan penyamaran data pegawai. Gunakan saat user menyebut "buat panduan", "panduan pengguna", "user guide", "manual aplikasi", "screenshot bertanda", "perbarui/audit panduan", "samakan gaya panduan", atau setelah UI yang dijelaskan panduan berubah.
---

# 📘 Panduan Pengguna Skill

Hasilnya halaman panduan **di dalam aplikasi**: pembaca hanya melihat langkah untuk rolenya, setiap langkah bernomor, dan nomor yang sama muncul di screenshot.

Berlaku untuk aplikasi layanan (Laravel, Inertia, Vue 3, Tailwind, shadcn-vue). Bukan untuk SPA E-Personal, dokumentasi developer, atau dokumen API.

> ⚠️ **WORKFLOW RULE**: berhenti dan tunggu persetujuan PM setelah Tahap 1 (rencana), dan setelah Tahap 5 (sebelum commit).
>
> 🔒 **Data asli pegawai tidak boleh masuk gambar, teks, atau commit.** Baca [penyamaran.md](references/penyamaran.md) sebelum mengambil gambar pertama.

## Isi skill

| File | Dibaca saat |
|---|---|
| [references/visual.md](references/visual.md) | Ukuran layar, penanda, tata letak halaman, zoom, cetak |
| [references/bahasa.md](references/bahasa.md) | Menulis atau mengaudit teks |
| [references/penyamaran.md](references/penyamaran.md) | Sebelum menyiapkan data dan mengambil gambar |
| [templates/](templates/) | Panduan baru, atau mengganti komponen gambar panduan lama |
| [scripts/potret.mjs](scripts/potret.mjs) | Mengambil gambar, menyamarkan, dan mengukur penanda |
| [scripts/cek-panduan.mjs](scripts/cek-panduan.mjs) | Memeriksa isi dan gambar (format `panduan.js`) |

## Isi wajib

Setiap panduan memuat keempatnya. Tiga yang pertama adalah penjelasan, yang terakhir langkah kerja.

| # | Bagian | Menjawab | Tampil untuk |
|---|---|---|---|
| 1 | **Diagram alur aplikasi (global)** | Modul apa saja, urutannya, siapa di tiap modul, dan aplikasi lain yang terhubung | Semua role |
| 2 | **Role yang terlibat** | Siapa saja, tugasnya, batas datanya, dan modul yang dikerjakan | Semua role, role aktif disorot |
| 3 | **Diagram alur tiap modul** | Urutan kerja di dalam modul: pelaku, status, dan jalur perbaikan | Role yang terlibat di modul itu |
| 4 | **Langkah kerja** | Harus klik apa | Hanya role yang mengerjakannya |

Aplikasi yang hanya punya satu modul tetap memuat 1 dan 3: yang global memperlihatkan hubungan dengan aplikasi lain (misalnya E-Personal dan TTE), yang modul memperlihatkan langkah di dalamnya.

## Standar ringkas

| Hal | Aturan |
|---|---|
| Layar | 1440×900 (16:10), skala 1x, tema terang, zoom browser 100% |
| File | WebP, ≤ 450 KB, tanpa penanda di dalam gambar |
| Penanda | Magenta `#c2007a`, garis tiga lapis (magenta, putih, hitam), nomor = nomor langkah |
| Bahasa | Indonesia baku, sapaan "Anda", kata kerja perintah, lokasi dulu baru aksi, label UI **tebal** persis seperti di layar |
| Urutan | Menu mengikuti tahapan proses, bukan urutan menu aplikasi |
| Lingkup | Alur utama (happy path), desktop, satu role = satu jalur baca |
| Data | Data contoh; bila terpaksa memakai data lokal, disamarkan dan diperiksa mata satu per satu |

## Tahap 0. Kenali aplikasinya

1. Baca `AGENTS.md`/`CLAUDE.md` repo dan ai-context modulnya. Konvensi antar repo berbeda: jangan membawa pola route atau permission dari repo lain.
2. Cari panduan yang sudah ada:
   ```bash
   git ls-files | grep -iE 'panduan|modules/docs|guide' | grep -vE '^docs/|\.(png|webp|jpg|pdf)$'
   ```
3. Pilih mode:

| Keadaan | Mode | Yang dikerjakan |
|---|---|---|
| Hanya halaman Docs bawaan boilerplate | **Baru** | Tahap 1 s.d. 5 dengan `templates/` |
| Sudah ada panduan sendiri | **Selaraskan** | Pertahankan format konten, route, dan mesin PDF-nya. Samakan penanda, ukuran gambar, bahasa, dan susunan |
| Sudah sesuai standar, UI berubah | **Audit** | Bandingkan panduan dengan UI yang berjalan, perbaiki selisihnya saja |

Pada mode Selaraskan, jangan mengganti mesin panduan hanya supaya seragam. Tanyakan dulu ke PM bila mesinnya tidak mampu memenuhi standar (misalnya penanda sudah menyatu di gambar).

4. Kumpulkan fakta dari kode, bukan dari ingatan:
   - **Modul**: dari menu, route, dan folder modul. Satu modul = satu proses dengan awal dan akhir sendiri. Halaman pendukung (Dashboard, User, Authorization) bukan modul panduan.
   - **Role**: dari seeder role/permission dan pemeriksaan permission di controller, termasuk batas data (SKPD sendiri atau semua).
   - **Alur**: dari perpindahan status di service/model, termasuk siapa yang memindahkannya dan jalur kembalinya.
   - **Aplikasi lain**: dari client API, job, dan webhook.
   - Label status, batas angka (misalnya jumlah maksimal), dan syarat validasi.

## Tahap 1. Rencana isi (berhenti untuk review)

Tulis `docs/features/panduan-pengguna/panduan-pengguna-rencana.md`. Satu file ini menggantikan PRD, user story, UI spec, dan task, karena tampilannya sudah diatur skill ini. Isinya:

1. **Alur aplikasi global**: daftar modul berurutan, role di tiap modul, aplikasi lain yang terhubung.
2. **Tabel role × modul**: tugas tiap role, batas datanya, dan yang dikerjakan di tiap modul.
3. **Alur per modul**: pelaku → tindakan → status sesudahnya, dan jalur perbaikannya. Beri rujukan file kode untuk setiap perpindahan status, supaya PM dan agent berikutnya bisa memeriksanya.
4. **Tabel tahap × role**: nomor, judul, modul, role yang melihatnya. Susunan baku ada di [visual.md](references/visual.md#susunan-isi).
5. **Daftar layar**: nama file, tahap, akun, keadaan data yang dibutuhkan, elemen yang ditandai.
6. **Sumber data gambar** dan cara penyamarannya.
7. **Di luar lingkup**: alur galat, mobile, login SSO, regulasi.
8. **Pertanyaan terbuka**. Yang hampir selalu perlu dijawab PM:
   - Role dan modul mana saja yang dibahas? Apakah alur di kode sama dengan alur kerja sebenarnya?
   - Apakah istilah user sama dengan istilah di UI (misalnya "membatalkan" ternyata tombol **Hapus**)?
   - Syarat diambil dari aturan sistem saja, atau juga regulasi?
   - Ada SKPD dengan langkah khusus? Bila ya, kerjakan setelah panduan umum selesai.
   - Perlu versi cetak/PDF?

Akhiri dengan:

```
✅ Rencana panduan selesai: docs/features/panduan-pengguna/panduan-pengguna-rencana.md
📋 [n] modul, [n] tahap, [n] layar, role: [daftar]
❓ Perlu keputusan: [daftar, atau "tidak ada"]
Jika sudah sesuai, ketik: "Lanjut panduan"
⏸️ Saya menunggu konfirmasi sebelum menulis kode.
```

## Tahap 2. Halaman dan teks

Buat branch baru bila repo memintanya.

- **Role ditentukan server** dari permission role aktif, supaya bisa diuji. Urutkan dari permission paling khusus, karena satu role sering memegang permission role lain. Tanpa akses → `null`, halaman tetap terbuka dan menampilkan bagian umum.
- Route `GET /panduan` cukup `auth`. Menu **Panduan** diletakkan di bawah Dashboard.
- Semua teks ada di **satu sumber data** (`panduan.js` atau format yang sudah dipakai repo). Menambah tahap = menambah data, bukan markup.
- Label status, ikon, dan batas angka diambil dari model/konstanta aplikasi. Jangan mengetik ulang.
- Jangan memanggil API lain dari halaman panduan, dan jangan menambah library untuk markdown, diagram, atau zoom.
- Tulis teks mengikuti [bahasa.md](references/bahasa.md) **sambil membuka layarnya**, bukan dari kode saja.

Untuk mode Baru, salin `templates/` ke modul utama aplikasi. Isinya data, diagram, tabel role, dan komponen gambar; `Index.vue` disusun mengikuti [visual.md](references/visual.md) memakai komponen `ui/` yang sudah ada di repo.

## Tahap 3. Gambar

1. Siapkan data contoh sesuai [penyamaran.md](references/penyamaran.md).
2. Tulis konfigurasi layar (contoh lengkap di kepala [potret.mjs](scripts/potret.mjs)), lalu jalankan dari folder yang memiliki Playwright:
   ```bash
   node <skill>/scripts/potret.mjs ./layar.mjs --keluaran <repo>/public/images/panduan
   node <skill>/scripts/potret.mjs ./layar.mjs --keluaran <repo>/public/images/panduan --only buat-usulan
   ```
   Skrip menyamarkan teks **sebelum** mengukur, menolak host selain localhost, dan tidak menulis gambar bila masih ada nama/NIP asli yang dikenalinya.
3. Salin angka dari `penanda.json` ke data panduan.
4. **Buka setiap gambar dan periksa dengan mata**. Skrip tidak mengenali semua data pribadi (lihat batasnya di penyamaran.md).
5. Naikkan `VERSI_GAMBAR` setiap kali gambar diganti; tanpa itu browser menampilkan gambar lama.

## Tahap 4. Uji

- [ ] Format `panduan.js`: `node <skill>/scripts/cek-panduan.mjs <panduan.js> <folder gambar>` tanpa GAGAL
- [ ] Tes otomatis: role yang dipilih untuk setiap role dan untuk user tanpa akses, tautan sesuai permission, tamu diarahkan ke login
- [ ] Diagram global memuat semua modul dan role; alur tiap modul cocok dengan perpindahan status di aplikasi
- [ ] Tabel role cocok dengan permission sebenarnya, termasuk batas datanya
- [ ] Browser, **untuk setiap role**: hanya tahap miliknya yang tampil, nomor langkah berurutan, tanpa error console
- [ ] Setiap langkah diikuti di aplikasi: label sama persis dan hasilnya sesuai kalimat **Hasil**
- [ ] Penanda tepat pada elemennya, di halaman dan di dialog zoom
- [ ] Zoom: Pas layar tidak melebihi layar, 100%, tombol dan panah ← →, Esc
- [ ] Versi cetak (bila ada): gambar tidak terpotong, nomor halaman cocok dengan Daftar Isi

Sebutkan apa adanya bila ada role atau layar yang belum diuji.

## Tahap 5. Dokumentasi (berhenti sebelum commit)

Ringkas rencana menjadi `panduan-pengguna-ai-context.md` (< 10 KB), lalu hapus file rencananya. Wajib ada: alur global dan per modul, tabel role × modul, tabel tahap × role, **tabel gambar → akun → keadaan data** untuk pengambilan ulang, penyimpangan dari standar beserta alasannya, dan yang belum diuji.

```
✅ Panduan selesai.
📄 [n] modul, [n] tahap, [n] gambar, role diuji: [daftar]
🔒 Penyamaran: [cara], [n] gambar sudah diperiksa mata
⚠️ Belum diuji: [daftar, atau "tidak ada"]
⏸️ Mohon review di /panduan sebelum saya commit.
```

## Audit setelah UI berubah

1. Cari commit yang menyentuh halaman yang dijelaskan panduan sejak audit terakhir (tanggalnya ada di ai-context).
2. Ikuti panduan langkah demi langkah di browser untuk setiap role, hanya membaca.
3. Catat selisih: modul, role, atau status baru yang belum ada di diagram; label berubah, langkah hilang, fitur baru belum dibahas, janji yang tidak terjadi di aplikasi.
4. Bila yang salah **aplikasinya**, laporkan sebagai bug. Jangan menyesuaikan teks panduan dengan bug.
5. Perbaiki teks. Ambil ulang gambar hanya untuk layar yang berubah.
