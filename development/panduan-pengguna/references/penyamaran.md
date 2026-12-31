# Penyamaran data

Database lokal aplikasi kepegawaian biasanya salinan data asli. Anggap **semua** nama, NIP, dan dokumen di dalamnya asli, termasuk milik akun uji.

## Yang harus disamarkan

| Data | Ganti dengan |
|---|---|
| Nama orang: pegawai, pejabat penandatangan, user yang login di pojok menu, pembuat dan verifikator | Nama contoh yang jelas bukan orang asli: `Andi B. Contoh` |
| NIP (18 digit, juga yang berspasi), NIK (16 digit) | Angka seukuran berawalan `99` |
| Email, nomor telepon | `contoh@contoh.go.id`, `080000000000` |
| Foto pegawai, tanda tangan, QR | Disembunyikan atau diganti avatar bawaan |
| Tanggal lahir, alamat, nama keluarga, alasan hukuman, diagnosis sakit | Data contoh. Jangan mengandalkan penggantian teks |
| Nomor SK dan nomor surat asli | Nomor contoh |
| Isi pratinjau PDF | Dokumen contoh; teks di dalam PDF tidak bisa disamarkan dari halaman |

Nama OPD, jabatan, golongan, dan status boleh tetap asli, **kecuali** gabungannya langsung menunjuk satu orang dalam konteks sensitif (hukuman disiplin, cuti sakit, perceraian). Untuk layar seperti itu pakai data contoh seluruhnya.

Password, passphrase, token, dan kunci API tidak boleh terlihat, walaupun milik lingkungan lokal.

## Pilih caranya, dari yang paling aman

1. **Data contoh (utama).** Seeder khusus panduan di database terpisah, dengan akun contoh per role. Data asli tidak pernah termuat, dan pengambilan ulang tinggal menjalankan perintah yang sama. Bila repo sudah punya seeder atau instance panduan, pakai itu.
2. **Mengganti props atau respons.** Cegat respons JSON Inertia di browser dan ganti isinya dengan data contoh, termasuk `auth.user`. Cocok bila keadaan data sulit dibuat. Mulai dari halaman lain lalu berpindah lewat klik menu, supaya datanya datang sebagai JSON. Jangan mengganti dokumen HTML: Chrome memblokir skrip Vite dari halaman buatan.
3. **Mengganti teks di layar (terakhir).** Dilakukan `potret.mjs` tepat sebelum memotret. Hanya sekuat pengenalannya, jadi pemeriksaan mata wajib.

Jangan mengubah data asli di database lokal demi gambar. Bila keadaan data perlu diubah sementara, pakai data uji, catat nilai awalnya, dan pulihkan sesudahnya.

## Cara kerja dan batas `potret.mjs`

Skrip mengumpulkan nama dari props Inertia dan respons JSON: isi kunci seperti `nama_pegawai`, dan `nama`/`name` yang seobjek dengan NIP, NIK, atau email. Nama itu diganti di teks dan kolom isian, bersama NIP, NIK, email, dan nomor telepon berdasarkan polanya. Nilai yang sama selalu menghasilkan nama contoh yang sama. Setelah itu layar dipindai ulang; bila masih ada yang tersisa, gambar **tidak ditulis**.

Yang **tidak** dikenali:

- nama yang hanya ada di HTML, atau dengan kunci yang tidak lazim: tambahkan ke `samaran.nama`
- nama di dalam kalimat bebas, bila ditulis berbeda dari datanya
- inisial di avatar akun, misalnya "ER": tambahkan ke `samaran.sembunyikan`
- foto, tanda tangan, canvas, iframe, dan PDF: tambahkan selector ke `samaran.sembunyikan`
- tanggal lahir, alamat, nomor surat, dan alasan: pakai cara 1 atau 2

Bila menulis penyamar sendiri, buat hasilnya aman dijalankan berulang: NIP palsu tetap 18 digit dan cocok lagi dengan pola NIP, sehingga penyamar yang berjalan terus dapat berputar tanpa akhir. Awalan `99` membedakannya.

## Pemeriksaan sebelum commit

- [ ] Setiap gambar dibuka satu per satu pada ukuran 100%, **termasuk pojok akun, latar di belakang dialog, dan isi dropdown**
- [ ] Tidak ada nama tanpa ciri contoh, dan tidak ada NIP yang tidak berawalan `99` (atau pola seeder)
- [ ] Teks panduan, `alt`, dokumen, dan konfigurasi layar tidak memuat nama atau NIP asli
- [ ] Password akun uji hanya di environment variable, tidak di konfigurasi
- [ ] Gambar mentah yang belum disamarkan tidak tertinggal di repo

Bila gambar berisi data asli terlanjur masuk commit, segera beri tahu user. Menghapus filenya di commit berikutnya tidak menghapusnya dari riwayat git.
