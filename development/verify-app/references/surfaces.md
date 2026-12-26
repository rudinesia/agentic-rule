# Menjalankan flow per surface

Pilih surface yang benar-benar disentuh user. Satu repo bisa punya beberapa; mulai dari yang utama. Bila repo sudah punya harness E2E, pakai selector dan page object-nya.

| Surface | Cara | Bukti per langkah |
|---|---|---|
| Web | `f.goto`, `f.marker`, `f.shot` | Screenshot dengan elemen bergaris merah, lalu layar hasilnya |
| API | `f.http` | Request, kode status, field penting |
| CLI | `f.run` | Perintah, stdout/stderr, exit code |
| TUI | `Tui` (butuh `tmux`) | Isi layar terminal |
| Mobile, desktop | Harness milik repo atau tool platform lewat `f.run` | Screenshot dan dump elemen |

## Web

```python
from lib import Flow, query
import ui

with Flow("create-note", "Membuat catatan", tests="Catatan tersimpan dan muncul di daftar",
          data="Akun ADMIN", needs_disposable=False) as f:
    ui.login(f)
    title = f"UJI-{f.started:%H%M%S}"
    f.goto("/notes/new", marker="role=textbox[name='Judul']").fill(title)
    save = f.marker(f.page.get_by_role("button", name="Simpan"))
    img = f.shot("simpan", save)                       # sebelum klik
    with f.page.expect_response(lambda r: r.url.endswith("/api/notes") and r.request.method == "POST") as ri:
        save.click()
    f.step("Isi judul lalu klik **Simpan**", img=img, detail=f"POST {ri.value.status}")
    row = f.marker(f"text={title}")
    f.step("Catatan muncul di daftar", img=f.shot("daftar", row))
    rows = query(f"SELECT id, title FROM notes WHERE title = '{title}'")
    f.expect(len(rows) == 1, f"baris tidak tersimpan: {rows}")
    f.step("Baris tersimpan di database", rows=rows)
    # pulihkan data di sini, lewat UI, bila profilnya tidak disposable
```

- **Handle stabil**, urut prioritas: role + nama, label, `data-testid`, `id`/`name`, teks. Jangan memakai koordinat atau posisi CSS.
- **Jaringan:** amati respons yang diterima UI (`expect_response`). Jangan memanggil API untuk menggantikan klik.
- **Tunggu keadaan, bukan waktu.** Jangan memakai sleep tetap.
- `f.console_errors` berisi error console dan exception halaman.

## API

```python
with Flow("orders-api", "Membuat pesanan", web=False) as f:
    r = f.http("POST", "/orders", {"sku": "A1", "qty": 2})
    f.expect(r.status == 201, f"status {r.status}")
    f.step("POST /orders membuat pesanan", detail=f"status={r.status}", code=r.evidence)
```
Uji juga jalur tanpa login, tanpa izin, dan input tidak valid.

## CLI dan TUI

```python
r = f.run(["./bin/notes", "add", "--title", title])
f.step("Tambah catatan lewat CLI", detail=f"exit={r.status}", code=r.evidence)

with Tui("./bin/notes") as t:
    t.marker("Catatan baru")
    t.keys("n"); t.type(title); t.keys("Enter")
    t.marker(title)
    f.step("Tambah catatan lewat TUI", code=t.evidence())
```
Arahkan folder data dan `HOME` ke folder sementara lewat `env` agar data user tidak tersentuh.

## Mobile dan desktop

Belum ada helper bawaan. Pakai harness milik repo (Maestro, Detox, Appium, XCUITest, ...) dan panggil dari flow dengan `f.run` agar format buktinya sama. Tanpa harness, Android bisa dijalankan lewat `adb` (`input`, `uiautomator dump`, `screencap`) pada emulator yang tampil. Electron bisa memakai Playwright atau CDP. Bila tidak ada cara yang layak, sepakati dulu dengan user. Jangan menggantinya dengan panggilan API.
