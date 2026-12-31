# Gaya bahasa

Pembaca: ASN nonteknis, sering membaca sambil mengerjakan. Mereka mencari "saya harus klik apa", bukan cara kerja sistem.

Dasar: pemisahan penjelasan dan langkah dari Diátaxis, serta aturan prosedur dari Google developer documentation style guide, disesuaikan untuk Bahasa Indonesia.

## Aturan

| Aturan | Tulis | Jangan |
|---|---|---|
| Mulai dengan lokasi, lalu kata kerja perintah | Di pojok kanan atas halaman, klik **Buat Baru**. | Tombol Buat Baru dapat diklik untuk membuat usulan. |
| Label **tebal**, persis seperti di layar | klik **Aksi usulan** | klik tombol "aksi" |
| Satu langkah, satu tindakan. Dua klik beruntun di tempat yang sama boleh digabung | Klik **Aksi usulan**, lalu pilih **Hapus Usulan**. | Isi semua data, unggah berkas, simpan, lalu cetak. |
| Tujuan atau syarat di depan | Untuk mengunduh ulang, pilih **Unduh SK**. | Pilih **Unduh SK** untuk mengunduh ulang. |
| Langkah tidak wajib diawali "Opsional:" | Opsional: persempit daftar dengan filter, lalu klik **Cari**. | (Opsional) Anda juga bisa memakai filter. |
| Tanpa "di atas" dan "di bawah" sebagai rujukan | Arti tiap status ada di tabel berikut. | Lihat tabel di bawah. |
| Rujuk tahap dengan tautan | Lanjutkan ke [[tahap:4]]. | Lanjutkan ke langkah selanjutnya. |
| Tanpa "silakan", "mohon", "harap" | Klik **Simpan**. | Silakan klik **Simpan**. |
| Sapaan "Anda", kalimat aktif | Anda memilih satu jabatan. | User melakukan pemilihan jabatan. |
| Satu cara saja, yang paling mudah | | Tiga cara membuka menu yang sama |

- Kalimat langkah paling panjang sekitar 20 kata. Keterangan tambahan boleh satu kalimat pendek sesudahnya.
- Posisi di layar ("di menu samping", "pojok kanan atas halaman") boleh sebagai petunjuk lokasi, tetapi label elemennya tetap disebut.
- Sebutkan bila sebuah proses lama: "tunggu sampai selesai (bisa sampai 1 menit)".

## Istilah

- Pakai kata yang tampil di UI. Bila istilah kantor berbeda, jelaskan sekali: "Membatalkan berarti menghapus."
- Satu benda satu istilah. Jangan bergantian "usulan", "pengajuan", dan "permohonan".
- Nama role ditulis seperti yang dikenal user; tambahkan nama di UI dalam kurung bila berbeda: Verifikator BKPSDM (Superadmin).
- Hindari kata teknis:

| Jangan | Pakai |
|---|---|
| submit, input, upload, download | kirim/simpan, isi, unggah, unduh |
| field, dropdown, checkbox, modal, popup | kolom isian, pilihan/daftar, kotak centang, kotak dialog |
| record, database, API, endpoint, sinkronisasi | data, sistem, atau jelaskan akibatnya bagi user |
| error, invalid | pesan galat, belum sesuai |
| user, login | Anda/nama role, masuk |

Pengecualian: bila kata itu memang tertulis di tombol (**Export Excel**), tulis persis seperti di layar.

## Per jenis teks

| Bagian | Isi | Contoh |
|---|---|---|
| Judul tahap | Kata kerja, 2 sampai 5 kata | Membuat usulan |
| Kotak di diagram | Judul kata kerja atau nama modul, 1 sampai 4 kata; keterangan satu kalimat | Verifikasi: Memeriksa usulan dan memilih kandidat. |
| Tugas role | Satu kalimat diawali kata kerja | Mengusulkan pegawai dari SKPD-nya sendiri. |
| Ringkasan | Apa dan kapan, 1 atau 2 kalimat | Usulan bisa diubah selama belum ada kandidat yang Disetujui. |
| Judul layar | Nama halaman atau dialog | Surat Pengantar |
| Alt gambar | Apa yang terlihat, tanpa kata "gambar" | Dialog Edit Usulan berisi jenis penugasan, keterangan, dan tombol Simpan |
| Penting | Satu risiko dan cara mengatasinya | Usulan yang SK-nya sudah dicetak tidak bisa dihapus. Hubungi BKPSDM. |
| Hasil | Bukti berhasil di layar, lalu tahap berikutnya | Usulan tampil di daftar dengan status **Sedang Diproses**. Lanjutkan ke [[tahap:4]]. |
| Arti status | Artinya, lalu yang perlu dilakukan, per sudut pandang role | Usulan ditunda BKPSDM. → Perbaiki usulan ([[tahap:6]]). |

## Isi

- **Aturan sistem, bukan regulasi.** Tulis yang benar-benar diperiksa aplikasi. Pasal dan peraturan hanya bila PM memintanya dan memberi sumbernya.
- Bedakan peringatan dan larangan: "hanya pengingat dan tidak menghalangi usulan" atau "tidak bisa dipilih".
- Jangan menjanjikan yang belum diuji di aplikasi berjalan untuk role itu.
- Alur galat tidak dibahas; cukup satu kalimat penutup, "Bila muncul pesan galat, hubungi [unit pengelola]."
- Angka yang berasal dari aturan aplikasi memakai placeholder (`{maks}`), bukan diketik.
