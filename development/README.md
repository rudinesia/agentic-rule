# Development Skills

Kumpulan skill untuk *vibe coding* dengan AI agent. Skill-skill ini memandu agent dari ide fitur sampai kode ter-commit, dengan dokumen terstandar dan checkpoint review PM di setiap tahap.

## Daftar Isi

- [Alur Kerja](#alur-kerja)
- [Daftar Skill](#daftar-skill)
- [Cara Pakai](#cara-pakai)
- [Struktur Folder](#struktur-folder)
- [Aturan Bersama](#aturan-bersama)

## Alur Kerja

```
PRD → User Story → UI/UX Spec → Engineering Task → Eksekusi → Verify App → Git Commit
 │         │            │              │               │           │
 └─────────┴────────────┴──────────────┴───────────────┴───────────┘
              AI Context (rangkuman fase & kondisi modul)
```

Setiap dokumen harus **disetujui PM** sebelum lanjut ke tahap berikutnya. Agent berhenti dan menunggu konfirmasi di akhir tiap skill (*Mandatory Stop*).

## Daftar Skill

### Pipeline (urut)

| # | Skill | Output | Fungsi |
|---|-------|--------|--------|
| 1 | [`prd-user-story`](prd-user-story/SKILL.md) | `[modul]-prd.md`, `[modul]-user-story.md` | Kebutuhan produk: goals, functional/non-functional requirement, data model, edge case, dan user story dengan acceptance criteria Gherkin. |
| 2 | [`ui-ux-spec`](ui-ux-spec/SKILL.md) | `[modul]-ui-spec.md` | Blueprint tampilan berbasis teks: user flow, wireframe ASCII (desktop & mobile), component breakdown (EXIST/NEW), interaction states. |
| 3 | [`engineering-task-gen`](engineering-task-gen/SKILL.md) | `[modul]-task.md` | Blueprint eksekusi step-by-step: urutan DB → hooks → UI → page, draft SQL/TypeScript, acceptance criteria, dan QA akhir. |
| 4 | [`verify-app`](verify-app/SKILL.md) | `.verify/`, laporan bukti (HTML/PDF) | Setelah task dieksekusi: menjalankan aplikasi seperti user sungguhan dan membuktikan setiap acceptance criteria dengan screenshot, transkrip, dan query hanya-baca. Berlaku untuk stack apa pun. |

### Pendukung

| Skill | Output | Fungsi |
|-------|--------|--------|
| [`ai-context-doc`](ai-context-doc/SKILL.md) | `[feature]-ai-context.md` | Merangkum PRD, User Story, dan Task menjadi satu *master reference* (< 10 KB): arsitektur, DB & RLS, anti-pattern, file terkait (verified), bug yang sudah difix, roadmap, dan **Session Handoff** antar sesi. |
| [`panduan-pengguna`](panduan-pengguna/SKILL.md) | Halaman panduan di aplikasi, `panduan-pengguna-ai-context.md` | Panduan pengguna untuk aplikasi Laravel + Inertia + Vue: diagram alur global dan per modul, role yang terlibat, langkah per role, screenshot bertanda, gaya bahasa, dan penyamaran data. |
| [`git-smart-commit`](git-smart-commit/SKILL.md) | Commit | Membuat commit dari *staged changes* dengan format Conventional Commits, dikirim lewat heredoc `git commit -F -` (pesan dalam Bahasa Inggris). |

## Cara Pakai

Salin folder skill yang dibutuhkan ke direktori skill agent Anda (misalnya `.claude/skills/`), sesuaikan dengan tech stack proyek (langkah 0), lalu minta agent menjalankannya secara berurutan.

**0. Sesuaikan dengan tech stack (sekali, setelah install)**

Contoh di dalam skill memakai React, TypeScript, TanStack Query, shadcn/ui, dan SQL dengan RLS. Agar cocok dengan codebase Anda, pastikan [Context7 MCP](https://github.com/upstash/context7) aktif, lalu kirim prompt ini ke agent dari root proyek:

```
Sesuaikan skill development yang baru di-install di .claude/skills/ dengan tech stack codebase ini:
1. Baca AGENTS.md (jika ada), file dependency beserta lockfile, dan struktur folder untuk mengenali stack dan versinya.
2. Gunakan Context7 untuk mengambil dokumentasi terbaru yang sesuai dengan versi tersebut.
3. Tampilkan daftar perubahan per skill dan tunggu persetujuan saya sebelum mengedit.
4. Perbarui hanya bagian yang terikat stack: library, path file, perintah build/test, contoh kode, dan aturan database. Jangan ubah alur kerja, format output, dan Mandatory Stop.
Konfirmasi jika ada keraguan, jangan berasumsi.
```

Ulangi langkah ini jika stack berubah atau ada upgrade versi major.

**1. PRD & User Story**

Minta agent membuat PRD dan User Story untuk fitur baru. Jika kode modul belum terdaftar, agent akan bertanya dulu. Setelah review, balas:

```
Lanjut UI Spec
```

**2. UI/UX Spec**

Dijalankan setelah PRD dan User Story disetujui. Kata kunci pemicu: "buat UI spec", "wireframe", "user flow", "tampilan mobile".

**3. Engineering Task**

Agent membaca `AGENTS.md` dan `[feature]-ai-context.md`, memverifikasi file yang akan disentuh, lalu menyusun task. Eksekusi kode dimulai hanya setelah Anda menjawab:

```
Mulai eksekusi Task 1.1
```

**4. Verify App**

Dijalankan setelah task dieksekusi dan sebelum commit. Kata kunci pemicu: "verifikasi", "uji E2E", "laporan uji".

Pada pemakaian pertama di sebuah repo, minta agent melakukan setup:

```
Setup verify-app untuk repo ini
```

Agent mempelajari cara menjalankan aplikasi, mengisi `.verify/config.toml`, dan membuktikan setup dengan satu flow. Anda hanya perlu menjawab pertanyaan soal akun uji dan data yang tidak boleh disentuh, lalu mengisi password di file kredensial (di luar repo). Setelah itu:

```
Verifikasi fitur [nama fitur]
```

Butuh Python ≥ 3.11 (Linux, macOS, atau WSL); aplikasi web juga butuh Chrome/Chromium. Folder `.verify/` di-commit; skill-nya tidak perlu diedit per proyek, jadi langkah 0 tidak berlaku untuk skill ini.

Setelah hasil verifikasi sesuai, balas:

```
Lanjut Commit
```

**5. AI Context**

Perbarui di akhir setiap sesi (bagian *Session Handoff*) agar sesi berikutnya langsung tahu posisi terakhir. Di sesi baru, minta agent membaca file ini lebih dulu.

**6. Git Smart Commit**

Stage perubahan, lalu panggil skill:

```bash
git add <file>
# minta agent: "commit perubahan"
```

Contoh hasil:

```bash
git commit -m "fix(auth): correct email regex and add validation tests" -m "- update regex to support specialized domains" -m "- add unit tests for edge case emails"
```

## Struktur Folder

```
development/
├── prd-user-story/        # Tahap 1: PRD + User Story
├── ui-ux-spec/            # Tahap 2: UI/UX Spec
├── engineering-task-gen/  # Tahap 3: Engineering Task
├── verify-app/            # Tahap 4: Verifikasi (skrip, template, referensi)
├── ai-context-doc/        # Rangkuman fase & kondisi modul
├── panduan-pengguna/      # Panduan pengguna di aplikasi (template, skrip, referensi)
└── git-smart-commit/      # Bantuan commit
```

Dokumen yang dihasilkan disimpan di proyek target pada `docs/features/[modul]/`; laporan uji di subfolder `verifikasi/`.

Gagasan peta fitur dan siklus launch, doctor, drive, cleanup di `verify-app` mengacu pada `create-verification-skill` dan `maintain-verification-skill` (MIT, Lauren Tan).

## Aturan Bersama

- **Pre-flight**: agent wajib membaca `AGENTS.md` di root proyek sebelum menulis dokumen.
- **Tanya, jangan asumsi**: jika ada ambiguitas, agent bertanya ke PM terlebih dahulu.
- **Mandatory Stop**: tiap dokumen diakhiri permintaan review; agent tidak lanjut tanpa konfirmasi.
- **Verified-only**: path file hanya ditulis setelah dicek ada di codebase (`[VERIFIED]`), selain itu ditandai `[INFERRED]` dan dikonfirmasi.
- **Relative path**: tautan antar dokumen memakai path relatif, bukan absolut.
