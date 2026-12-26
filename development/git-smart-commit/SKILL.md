---
name: git-smart-commit
description: Membuat commit dari staged changes dengan pesan berformat Conventional Commits v1.0.0 dalam Bahasa Inggris. Gunakan saat user meminta "commit", "buat pesan commit", "commit perubahan staged", atau "smart commit".
---

# Git Smart Commit Skill

Gunakan skill ini untuk melakukan `commit` pada *staged changes* secara cerdas.

## 🛠️ Alur Kerja (Workflow)

1.  **Status Check**: Jalankan `git diff --cached --name-only`.
    - Jika kosong: Berhenti. Minta user melakukan `git add`. Jangan menjalankan `git add` sendiri tanpa izin.
2.  **Analysis**: Jalankan `git diff --cached` untuk memahami perubahan.
3.  **Atomicity Check**: Jika staged changes berisi beberapa perubahan yang tidak saling terkait (misalnya fitur baru + perbaikan bug lain), jangan digabung. Sarankan pemecahan menjadi beberapa commit dan tanyakan ke user sebelum melanjutkan.
4.  **Generate Message**: Buat pesan commit (Bahasa Inggris) sesuai aturan di bawah.
5.  **Execution**: Jalankan `git commit -F -` dengan heredoc berkutip (lihat Format Perintah).
6.  **Hook Failure**: Jika pre-commit hook gagal, commit **tidak** terjadi. Perbaiki penyebabnya, `git add` ulang file yang diperbaiki, lalu buat commit baru. Jangan pakai `--no-verify` atau `--amend` tanpa izin eksplisit dari user.
7.  **Verify**: Jalankan `git log -1 --format=%B` dan pastikan pesan tersimpan sesuai format.

## 📝 Aturan Pesan Commit (Conventional Commits v1.0.0)

### Struktur
```
<type>(<scope>)!: <subject>

<body>

<footer>
```
- Header wajib. Body dan footer opsional.
- Body diawali **satu baris kosong** setelah header. Footer diawali **satu baris kosong** setelah body.

### Format Perintah
Kirim seluruh pesan lewat stdin dengan heredoc **berkutip** (`<<'EOF'`):

```bash
git commit -F - <<'EOF'
<type>(<scope>): <subject>

- <detail 1>
- <detail 2>

<Footer-Token>: <value>
EOF
```

Alasannya:
- **Jangan pakai `-m` berulang per poin.** Git menggabungkan setiap `-m` sebagai paragraf terpisah, sehingga muncul baris kosong di antara setiap poin, dan poin terakhir bisa terbaca sebagai footer oleh parser.
- **Jangan pakai tanda kutip ganda.** Di dalam `"..."`, shell mengeksekusi backtick dan `$(...)` serta mengekspansi `$VAR`, sehingga pesan seperti ``update `extends` key`` akan rusak atau menjalankan perintah. Heredoc `<<'EOF'` menyimpan teks apa adanya.
- Untuk pesan satu baris tanpa body, boleh `git commit -m '<type>(<scope>): <subject>'` (kutip tunggal).

### Komponen Pesan
- **Type**: Pilih dari daftar di bawah (wajib).
- **Scope**: Kata benda yang menamai bagian codebase, misal `(auth)`, `(parser)`, `(api)` (opsional). Gunakan nama modul/area, bukan nama file.
- **Subject**: Deskripsi singkat, imperatif, lowercase, tanpa titik di akhir (wajib). Maksimal ±50 karakter, batas keras 72 karakter untuk seluruh header.
- **Body**: Jelaskan *apa* dan *mengapa*, bukan *bagaimana*. Boleh berupa daftar poin diawali `- ` (satu poin per baris, tanpa baris kosong di antaranya). Bungkus baris di 72 karakter.
- **Footer**: Format `Token: value` atau `Token #value`. Token memakai `-` sebagai pengganti spasi (contoh: `Refs: #123`, `Reviewed-by: Name`). Pengecualian: `BREAKING CHANGE`.

### Daftar Tipe (Types)
| Tipe | Deskripsi | Tipe | Deskripsi |
| :--- | :--- | :--- | :--- |
| `feat` | Fitur baru | `fix` | Perbaikan bug |
| `refactor` | Perubahan struktur kode tanpa mengubah perilaku (bukan feat/fix) | `perf` | Optimasi performa |
| `docs` | Dokumentasi saja | `style` | Formatting/white-space, tanpa perubahan logika |
| `build` | Sistem build/deps (`vite`, `npm`) | `ci` | Konfigurasi CI/CD |
| `test` | Tambah/perbaiki tests | `chore` | Lain-lain (bukan src/test) |
| `revert` | Membatalkan commit sebelumnya | | |

### Breaking Change
Tandai dengan salah satu (atau keduanya):
- `!` tepat sebelum `:` di header, contoh `feat(api)!: drop v1 endpoints`. Subject lalu harus menjelaskan perubahan yang breaking.
- Footer `BREAKING CHANGE: <deskripsi>` atau `BREAKING-CHANGE: <deskripsi>` (WAJIB huruf besar, keduanya setara menurut spesifikasi). Pilih `BREAKING-CHANGE` agar `git interpret-trailers` juga mengenalinya sebagai trailer. Tulis dalam satu baris; jika perlu penjelasan migrasi panjang, taruh di body.

### Revert
Gunakan header `revert: <subject commit yang dibatalkan>` dan footer `Refs: <sha>`.

### Trailer
Untuk trailer seperti `Co-Authored-By`, `Signed-off-by`, atau `Refs`, boleh ditulis di blok footer heredoc, atau ditambahkan dengan `--trailer`:
```bash
git commit -F - --trailer 'Refs: #123' <<'EOF'
...
EOF
```

### Ketentuan Teknis
- **Imperative**: Gunakan "add" bukan "added" atau "adds".
- **Language**: Isi pesan (Subject, Body, Footer) WAJIB Bahasa Inggris.
- **No literal `\n`**: Jangan menulis `\n` di dalam string. Gunakan baris baru sungguhan di heredoc.

## 💡 Contoh Eksekusi

**Input**: Perubahan regex email di modul auth dan penambahan test.
```bash
git commit -F - <<'EOF'
fix(auth): correct email regex for subdomain addresses

- allow multi-level domains such as `mail.example.co.id`
- add unit tests for edge-case emails
EOF
```

**Input**: Perilaku key `extends` di config berubah dan merusak kompatibilitas.
```bash
git commit -F - <<'EOF'
feat(config)!: let config objects extend other configs

- resolve `extends` recursively before merging

BREAKING-CHANGE: `extends` now loads other config files instead of being ignored
Refs: #42
EOF
```

**Input**: Perubahan kecil satu baris.
```bash
git commit -m 'docs(readme): fix broken install link'
```
