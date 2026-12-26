# Menulis file fitur

Satu file per fitur yang terlihat user di `.verify/features/`, terdaftar di `README.md`-nya. `verify.py lint` memeriksa empat bagian wajib, tautan indeks, tanggal `Checked`, dan `TODO` yang tersisa.

```markdown
# [Nama fitur]

[Satu paragraf: apa yang bisa dilakukan user.]

User Story: `US-[MODUL]-[NO]` di `docs/features/[modul]/[modul]-user-story.md`

## Sub-features

- `NOTE-01` (AC-1) membuat catatan dengan judul.
- `NOTE-02` (AC-2) judul kosong ditolak.

## How to get to it (user POV)

- Menu samping, **Catatan**, tombol **Catatan baru**. Role: Admin, Editor.
- URL langsung `/notes/new`.

## Driving it

Preconditions: akun `ADMIN`; belum ada catatan berjudul `UJI-<waktu>`.

| Layar | Ready marker | Checked |
|---|---|---|
| Daftar catatan | `role=heading[name='Catatan']` | 2026-01-31 |
| Form catatan | `role=textbox[name='Judul']` | belum |

- **NOTE-01.** Isi judul, klik **Simpan**. Terlihat: judul muncul di daftar. Bukti kedua: baris di tabel `notes`. Pemulihan: hapus lewat UI.
- **NOTE-02.** Kosongkan judul, klik **Simpan**. Terlihat: pesan wajib isi. Bukti kedua: tidak ada request terkirim.

Flow: `create_note`, terakhir OK 2026-01-31, profil shared.

## Gotchas

- [Jebakan yang membuang waktu atau membuat hasil salah, beserta cara menghindarinya.]
```

Aturan isi:

- `Checked` adalah tanggal terakhir marker **benar-benar cocok saat dijalankan**. Tulis `belum` bila baru dibaca dari kode.
- Tulis semua jalan masuk. Bukti dari satu jalan masuk tidak berlaku untuk yang lain.
- Tulis hanya hal yang dilihat user, handle, data, dan bukti. Detail implementasi tidak perlu.
- Prasyarat yang tidak terpenuhi ditulis di Gotchas dan dilaporkan sebagai kegagalan. Jangan melonggarkan langkah agar lulus.
- Jangan menulis password, token, atau data pribadi. Sebut akun dengan role-nya.
