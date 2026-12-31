# Visual: layar, penanda, dan tata letak

## Ukuran layar dan file

| Hal | Nilai | Alasan |
|---|---|---|
| Viewport | **1440×900** (16:10) | Laptop kantor umum; sidebar dan tabel tampil utuh |
| Skala | `deviceScaleFactor: 1` | 100% pada dialog zoom = ukuran layar asli |
| Format | WebP, target ≤ 250 KB, batas **450 KB** | Satu tahap bisa memuat 3 gambar |
| Isi gambar | Seluruh layar, **bukan potongan** | Pembaca mengenali posisi menu; koordinat semua gambar seragam |
| Tema, zoom browser | Terang, 100% | |
| Nama file | `kebab-case` menurut layar: `buat-kandidat`, `hapus-konfirmasi` | Satu gambar bisa dipakai beberapa tahap dengan penanda berbeda |
| Lokasi | `public/images/panduan/` | Bila repo sudah punya lokasi sendiri, pakai itu |

- Elemen yang ditandai harus terlihat utuh. Gulir dulu bila perlu, dan jangan memotret saat animasi atau spinner masih berjalan.
- Dialog, dropdown, dan menu difoto **dalam keadaan terbuka**.
- Window boleh lebih tinggi dari 900 saat bekerja, asal hasilnya dipotong 1440×900 dari atas dan persennya dihitung terhadap 900.

## Penanda kontras tinggi

Penanda harus langsung terlihat di latar **apa pun** di aplikasi. Satu warna saja tidak cukup. Rasio kontras hasil hitungan (WCAG; minimal 3:1 untuk elemen grafis, 4,5:1 untuk teks kecil):

| Warna garis | di putih | di abu-abu tabel `#f3f4f6` | di header biru `#1d4ed8` | Putusan |
|---|---|---|---|---|
| **Magenta `#c2007a`** | 5,87 | 5,34 | 1,14 | Dipakai, **dengan lapisan putih dan hitam** |
| Kuning `#ffd400` | 1,43 | 1,30 | 4,68 | Hilang di latar putih |
| Merah `#e11d48` | 4,70 | 4,27 | 1,43 | Mirip tombol hapus dan pesan galat |
| Biru `#2563eb` | 5,17 | 4,70 | 1,30 | Sama dengan warna utama aplikasi |

Magenta dipilih karena terbaca di latar terang dan tidak dipakai di UI, sehingga tidak dikira bagian dari aplikasi. Di latar biru, yang membuatnya terbaca adalah lapisan putih.

| Bagian | Spesifikasi |
|---|---|
| Kotak | `border: 3px solid #c2007a`, sudut 4px, tanpa isian supaya tulisan di dalamnya terbaca |
| Lapisan | `box-shadow: 0 0 0 2px #fff, 0 0 0 3.5px rgb(0 0 0 / .85), inset 0 0 0 2px #fff` |
| Nomor | Lingkaran 28px, latar magenta, angka putih tebal 13px, lapisan putih dan hitam yang sama |
| Posisi nomor | Sudut kiri atas kotak; digeser ke dalam bila kotak menempel di tepi gambar |
| Jarak | 4px di luar elemen |

Aturan:

- **Nomor penanda = nomor langkah** di daftar, dengan gaya lingkaran yang sama di keduanya.
- **Jangan menggambar penanda ke dalam file gambar.** Simpan sebagai data persen (`{ x, y, w, h }`, satu desimal, terhadap 1440×900) dan gambar dengan HTML. Teks dan nomor bisa diubah tanpa memotret ulang, dan penanda ikut skala saat di-zoom.
- Ukur dari elemen asli (`boundingBox()`), jangan mengira-ngira.
- Tandai bagian yang benar-benar diklik atau diisi, bukan seluruh panel. Untuk langkah "periksa", tandai area yang diperiksa.
- Paling banyak **5 penanda** per gambar. Lebih dari itu, pecah menjadi dua layar.
- Langkah tanpa elemen yang jelas boleh tanpa penanda (`penanda: null`).
- Tanpa panah, efek sorot gelap, kursor palsu, atau teks tambahan di atas gambar.

## Tata letak halaman

```
┌───────────────────────────────────────────────────────────────┐
│ Panduan Pengguna                             [Cetak Panduan]  │
│ Panduan untuk role: Admin SKPD · Dinas X                      │
├───────────────┬───────────────────────────────────────────────┤
│ PAHAMI        │ (i) Panduan ini menampilkan langkah untuk     │
│  1 Alur       │     role Admin SKPD.                          │
│  2 Role       │                                               │
│  3 Syarat     │ TAHAP 5                                       │
│ MODUL USULAN  │ Membuat usulan               [Buka Nominatif] │
│  4 Alur modul │ Ringkasan satu atau dua kalimat.              │
│ ▌5 Membuat    │                                               │
│  6 Pengantar  │ LAYAR 1 DARI 3 · NOMINATIF USULAN             │
│  7 Status     │ ┌──────────────────────────┐ ① Di menu …      │
│ MODUL REKAP   │ │ screenshot   [Perbesar]  │ ② Klik …         │
│  8 Alur modul │ └──────────────────────────┘                  │
│  9 Melihat …  │ [! Penting: …]                                │
│               │ [✓ Hasil: …]                                  │
└───────────────┴───────────────────────────────────────────────┘
```

- Kolom kiri 15rem, menempel saat digulir, bagian yang sedang dibaca disorot. Kolom isi maksimal 860px.
- Yang menggulir di layout aplikasi adalah `<main>`, bukan `window`: pakai `IntersectionObserver` dan `scrollIntoView`.
- Tombol **Buka …** hanya tampil bila role boleh membuka halaman itu.
- Kalimat "Ganti role …" hanya tampil bila user memiliki lebih dari satu role.
- Tahap yang tidak berlaku untuk role **tidak ditampilkan**, bukan diredupkan. Nomor tahap tetap sama untuk semua role, supaya "Tahap 8" berarti hal yang sama saat dibicarakan lewat telepon.

## Susunan isi

Urutan menu mengikuti proses: penjelasan umum dulu, lalu satu kelompok per modul menurut urutan modul di alur global.

| Kelompok | Tahap | Bentuk |
|---|---|---|
| **Pahami** | Alur aplikasi | Diagram global |
| | Role yang terlibat | Tabel role |
| | Siapa, apa, syarat | Kartu tanya jawab: siapa/apa yang bisa diusulkan, apa yang dilengkapi, siapa memutuskan |
| **Modul …** (satu kelompok per modul) | Alur modul | Diagram lajur, selalu tahap pertama di kelompoknya |
| | Membuat; surat pengantar | Layar bertanda |
| | Memantau status | Layar + tabel **Status / Artinya / Yang perlu dilakukan** |
| | Mengubah; membatalkan | Layar bertanda |
| | Memverifikasi; mencetak atau menandatangani SK | Layar bertanda |
| | Rekap, export, notifikasi | Layar bertanda |

Lewati yang tidak ada di aplikasi. Bila satu modul memiliki lebih dari 8 tahap, pecah kelompoknya menurut fase (Mengajukan, Verifikasi & SK), dengan alur modul tetap di fase pertama.

Langkah khusus SKPD tertentu menjadi sub-tahap (3a) tepat setelah tahap umumnya, dan hanya tampil untuk SKPD itu dan BKPSDM.

Susunan di dalam satu tahap, selalu berurutan:

1. Nomor tahap, judul, tombol **Buka …**
2. **Ringkasan**: apa yang dikerjakan dan kapan
3. **Layar 1..n** menurut urutan klik. Gambar di kiri, langkah di kanan (16rem); bertumpuk di layar sempit
4. Tabel status (khusus tahap status)
5. **Penting** (kuning): satu hal yang membuat user gagal atau kehilangan data
6. **Hasil** (hijau): apa yang terlihat bila berhasil, dan tahap berikutnya

Nomor langkah berlanjut antar layar dalam satu tahap, dihitung **setelah** langkah disaring menurut role.

## Diagram alur aplikasi (global)

Menjawab "aplikasi ini mengerjakan apa, dan saya di bagian mana" dalam satu pandangan.

```
┌ ① Usulan ─────────┐   ┌ ② Verifikasi ─────┐   ┌ ③ SK ─────────────┐   ╎ E-Personal ╎
│ Mengusulkan …     │ → │ Memeriksa dan …   │ → │ Mencetak atau TTE │ → ╎ Riwayat    ╎
│ [Admin SKPD]      │   │ [Verifikator]     │   │ [Verifikator]     │   ╎ pegawai    ╎
└───────────────────┘   └───────────────────┘   └───────────────────┘   ╎╌╌╌╌╌╌╌╌╌╌╌╌╎
```

- Satu kotak per **modul**, berurutan menurut proses. Isinya nama modul, satu kalimat, dan badge semua role yang terlibat.
- Aplikasi lain yang mengirim atau menerima data ditampilkan sebagai kotak **bergaris putus-putus**.
- Badge role aktif disorot. Kotak bisa diklik ke tahap alur modulnya bila tahap itu tampil untuk role tersebut.
- Tampil sama untuk semua role, supaya setiap orang tahu siapa yang mengerjakan bagian sebelum dan sesudahnya.
- Tanpa nama tabel, API, atau istilah teknis. Paling banyak 8 kotak; gabungkan modul pendukung bila lebih.
- Modul yang berdiri sendiri (tidak mengikuti urutan) ditulis di kalimat catatan, bukan dipaksa masuk rangkaian.

## Role yang terlibat

Tabel dengan satu baris per role, **termasuk** role yang bukan milik pembaca:

| Kolom | Isi | Contoh |
|---|---|---|
| Role | Nama yang dikenal user, dan nama di UI bila berbeda | Verifikator BKPSDM (Superadmin) |
| Tugas | Satu kalimat, diawali kata kerja | Memeriksa usulan dan memilih satu kandidat. |
| Data yang terlihat | Batasnya | Semua SKPD |
| Modul | Modul dan perannya di sana | Usulan, SK |

- Baris role aktif disorot dengan badge **Peran Anda**.
- Pihak yang terlibat tanpa login (pejabat penandatangan, pimpinan yang menerima surat) ditulis di catatan, supaya tidak dikira akun.
- Sumbernya permission di kode. Jangan menyimpulkan tugas hanya dari nama role.

## Diagram alur modul

Satu per modul, sebagai tahap pertama di kelompok modulnya.

- Satu lajur per pelaku, kotak berurutan dari atas ke bawah. Paling banyak 4 lajur, 4 kotak per lajur.
- Tiap kotak: tindakan, satu kalimat, dan **status sesudahnya** bila berubah, dengan label yang sama dengan aplikasi.
- Lajur role aktif disorot dengan badge **Peran Anda**.
- Nomor di kotak = nomor tahap. Bila tahapnya tampil untuk role itu, kotaknya bisa diklik.
- Jalur balik (perbaikan, penolakan) ditulis sebagai satu kalimat di bagian akhir diagram, bukan panah bersilangan.
- Alur modul harus dimulai dan berakhir di titik yang sama dengan kotaknya di diagram global.

Kedua diagram dibuat dari data `ALUR` dengan HTML dan Tailwind (`templates/AlurDiagram.vue`); tidak perlu library diagram, dan tidak dibuat sebagai gambar.

## Dialog zoom

- Satu dialog untuk seluruh halaman, berisi semua layar yang tampil. Pindah layar dengan tombol ‹ › dan panah ← → tanpa menutup dialog, lintas tahap.
- Tombol **Perbesar** di pojok kanan **bawah** gambar. Pojok kanan atas sering berisi tombol aksi halaman yang ditandai.
- Dua ukuran: **Pas layar** (dibatasi lebar *dan* tinggi window) dan **100%** (lebar 1440px, bisa digulir).
- Daftar langkah tetap terlihat di bagian bawah dialog. Esc menutup.

## Versi cetak (bila diminta)

- A4 tegak: cover (logo, instansi, nama aplikasi), Daftar Isi bernomor halaman, lalu satu bagian per role.
- Pakai komponen isi yang sama dengan halaman layar; jangan menulis konten kedua.
- Gambar dan daftar langkahnya tidak boleh terpisah halaman; judul tahap ikut pindah bersama layar pertamanya.
- Jangan memakai varian lebar layar (`sm:`, `lg:`) di mode cetak, karena lebar saat mengukur berbeda dengan saat mencetak.
- `print-color-adjust: exact`, supaya penanda tetap berwarna.
- Ikuti mesin PDF yang sudah ada di repo (dialog cetak browser atau Gotenberg).
