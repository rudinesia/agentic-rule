#!/usr/bin/env node
// Mengambil screenshot panduan 1440×900, menyamarkan data, dan mengukur penanda.
//
//   node potret.mjs <layar.mjs> --keluaran <folder gambar> [--only id1,id2] [--headed]
//
// Jalankan dari folder yang memiliki node_modules/playwright (atau @playwright/test). Hasil: <gambar>.webp di folder
// keluaran, dan penanda.json di samping layar.mjs. Gagal satu layar tidak menghentikan layar lain; gambar lama tetap utuh.
//
// Contoh layar.mjs:
//
//   export default {
//       base: 'http://localhost:8807',
//       channel: 'chrome',                                  // opsional: pakai Chrome terpasang
//       async masuk(page, peran) {                          // sekali per peran; password dari environment
//           await page.goto('/login')
//           await page.getByLabel('Email').fill(`${peran}@contoh.test`)
//           await page.getByLabel('Password').fill(process.env.PANDUAN_PASSWORD)
//           await page.getByRole('button', { name: 'Masuk' }).click()
//           await page.waitForURL('**/dashboard')
//       },
//       samaran: {
//           nama: ['NAMA YANG TIDAK ADA DI JSON'],          // tambahan nama yang harus diganti
//           abaikan: ['Superadmin'],                        // nilai yang salah dikenali sebagai nama orang
//           sembunyikan: ['img[alt="Foto pegawai"]'],       // disembunyikan, tempatnya tetap
//       },
//       layar: [{
//           gambar: 'nominatif-index', peran: 'skpd', url: '/nominatif',
//           siap: async (page) => { await page.getByRole('table').waitFor() },   // buka menu/dialog, gulir, dst.
//           penanda: [                                      // urut sesuai langkah; null = langkah tanpa penanda
//               (page) => page.getByRole('link', { name: 'Nominatif Usulan' }),
//               null,
//           ],
//       }],
//   }
import { mkdir, readFile, rename, writeFile } from 'node:fs/promises'
import { createRequire } from 'node:module'
import path from 'node:path'
import { pathToFileURL } from 'node:url'

const W = 1440
const H = 900
const JARAK = 4 // px di luar elemen
const BATAS_KB = 450

const keluar = (pesan) => { console.error(pesan); process.exit(2) }
const argumen = process.argv.slice(2)
const opsi = (nama) => { const i = argumen.indexOf(nama); return i < 0 ? undefined : argumen[i + 1] }
const berkas = argumen[0]
const folder = opsi('--keluaran')
if (!berkas || berkas.startsWith('--') || !folder) keluar('Pemakaian: node potret.mjs <layar.mjs> --keluaran <folder> [--only id1,id2] [--headed]')

const { default: konfig } = await import(pathToFileURL(path.resolve(berkas)))
// Pengaman: jangan pernah memotret server asli.
if (!['localhost', '127.0.0.1'].includes(new URL(konfig.base).hostname)) keluar(`base ${konfig.base} ditolak: hanya localhost.`)

const only = opsi('--only')?.split(',')
const tidakAda = (only ?? []).filter((id) => !konfig.layar.some((l) => l.gambar === id))
if (tidakAda.length) keluar(`Layar tidak ada di konfigurasi: ${tidakAda.join(', ')}`)
const daftar = konfig.layar.filter((l) => !only || only.includes(l.gambar))

const require = createRequire(path.join(process.cwd(), 'potret.cjs'))
const muat = () => {
    for (const paket of ['playwright', '@playwright/test', 'playwright-core']) {
        try { return require(paket) } catch { /* coba paket berikutnya */ }
    }
    return keluar('Playwright tidak ditemukan. Jalankan dari folder yang memiliki node_modules/playwright.')
}
const { chromium } = muat()

// ── Penyamaran ─────────────────────────────────────────────────────
const KUNCI_NAMA = /^(nama|name)[_-]?(lengkap|pegawai|kandidat|pejabat|penandatangan|user|pengusul|verifikator|pemohon|atasan|asn)$|^(pegawai|user|employee)[_-]?(nama|name)$/i
const KUNCI_ORANG = /^(nip|nik|email|nip_baru|id_pegawai)$/i // `nama`/`name` hanya dianggap orang bila seobjek dengan salah satunya
const { nama: namaTambahan = [], abaikan = [], sembunyikan = [] } = konfig.samaran ?? {}
const bukanNama = new Set(abaikan.map((s) => s.toLowerCase()))
const terkumpul = new Set(namaTambahan)

function kumpulkan(isi) {
    if (Array.isArray(isi)) return isi.forEach(kumpulkan)
    if (!isi || typeof isi !== 'object') return
    const orang = Object.keys(isi).some((k) => KUNCI_ORANG.test(k))
    for (const [k, v] of Object.entries(isi)) {
        if (typeof v === 'object') kumpulkan(v)
        else if (typeof v === 'string' && (KUNCI_NAMA.test(k) || (orang && /^(nama|name)$/i.test(k)))) {
            const s = v.trim()
            if (s.length >= 4 && /[a-z]/i.test(s) && !bukanNama.has(s.toLowerCase())) terkumpul.add(s)
        }
    }
}

// Dijalankan di browser. Mengembalikan data yang masih tersisa setelah penyamaran (harus kosong).
function samarkan({ nama, sembunyikan }) {
    const DEPAN = ['Andi', 'Budi', 'Citra', 'Dewi', 'Eko', 'Fitri', 'Gilang', 'Hana', 'Indra', 'Joko', 'Kartika', 'Lestari', 'Maya', 'Nanda', 'Oki', 'Putri', 'Rama', 'Sari', 'Tono', 'Wulan']
    const hash = (s) => [...s.toLowerCase()].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7)
    const palsu = (s) => {
        const h = hash(s)
        const hasil = `${DEPAN[h % DEPAN.length]} ${String.fromCharCode(65 + (Math.floor(h / 20) % 26))}. Contoh`
        return s === s.toUpperCase() ? hasil.toUpperCase() : hasil
    }
    const angka = (s) => { // panjang dan spasi tetap, awalan 99
        const isi = `99${String(hash(s)).padStart(10, '0')}${String(hash(`${s}x`)).padStart(10, '0')}`
        let i = 0
        return s.replace(/\d/g, () => isi[i++])
    }
    const NIP = /(?<!\d)(?!99)(\d{8} ?\d{6} ?\d ?\d{3}|\d{16})(?!\d)/g
    const EMAIL = /[\w.+-]+@(?!contoh\.go\.id)[\w-]+(\.[\w-]+)+/g
    const TELEPON = /(?<!\d)(\+62|0)8(?!0{8})\d{8,11}(?!\d)/g
    const urut = [...nama].sort((a, b) => b.length - a.length)
    const polaNama = urut.length
        ? new RegExp(`(?<![\\p{L}\\d])(${urut.map((s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/\s+/g, '\\s+')).join('|')})(?![\\p{L}\\d])`, 'giu')
        : null
    const ganti = (s) => {
        const t = polaNama ? s.replace(polaNama, palsu) : s
        return t.replace(NIP, angka).replace(EMAIL, 'contoh@contoh.go.id').replace(TELEPON, '080000000000')
    }

    document.querySelectorAll(sembunyikan.join(',') || 'x-kosong').forEach((el) => { el.style.visibility = 'hidden' })

    const jalan = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
    while (jalan.nextNode()) {
        const n = jalan.currentNode
        if (/^(SCRIPT|STYLE)$/.test(n.parentElement?.tagName)) continue
        const t = ganti(n.data)
        if (t !== n.data) n.data = t
    }
    const isian = [...document.querySelectorAll('input, textarea')]
    for (const el of isian) {
        const t = ganti(el.value)
        if (t !== el.value) el.value = t
        if (el.placeholder) el.placeholder = ganti(el.placeholder)
    }

    // innerText menggabungkan teks yang terpecah di beberapa elemen, jadi menangkap yang lolos dari penggantian per node.
    const semua = [document.body.innerText, ...isian.map((el) => el.value)].join('\n')
    return [polaNama, NIP, EMAIL, TELEPON].flatMap((p) => (p ? semua.match(p) ?? [] : []))
}

// ── Potret ─────────────────────────────────────────────────────────
const persen = (v, total) => Math.round((v / total) * 1000) / 10

async function ukur(page, cari, no) {
    if (!cari) return null
    const kotak = await cari(page).first().boundingBox({ timeout: 5000 }).catch(() => null)
    if (!kotak) throw new Error(`penanda ${no}: elemen tidak ditemukan atau tidak terlihat`)
    if (kotak.x < 0 || kotak.y < 0 || kotak.x + kotak.width > W || kotak.y + kotak.height > H) throw new Error(`penanda ${no}: elemen di luar layar, gulir dulu di siap()`)
    const x = Math.max(0, kotak.x - JARAK)
    const y = Math.max(0, kotak.y - JARAK)
    return {
        x: persen(x, W),
        y: persen(y, H),
        w: persen(Math.min(W, kotak.x + kotak.width + JARAK) - x, W),
        h: persen(Math.min(H, kotak.y + kotak.height + JARAK) - y, H),
    }
}

// PNG → WebP lewat canvas browser, supaya tidak perlu library gambar. Mutu diturunkan sampai di bawah batas.
async function keWebp(context, png) {
    const page = await context.newPage()
    try {
        for (const mutu of [0.9, 0.8, 0.7]) {
            const url = await page.evaluate(async ({ src, mutu }) => {
                const img = new Image()
                img.src = src
                await img.decode()
                const kanvas = Object.assign(document.createElement('canvas'), { width: img.width, height: img.height })
                kanvas.getContext('2d').drawImage(img, 0, 0)
                return kanvas.toDataURL('image/webp', mutu)
            }, { src: `data:image/png;base64,${png.toString('base64')}`, mutu })
            const isi = Buffer.from(url.split(',')[1], 'base64')
            if (isi.length <= BATAS_KB * 1024) return isi
        }
        throw new Error(`gambar lebih dari ${BATAS_KB} KB pada mutu 70`)
    } finally {
        await page.close()
    }
}

await mkdir(folder, { recursive: true })
const berkasPenanda = path.join(path.dirname(path.resolve(berkas)), 'penanda.json')
const penanda = JSON.parse(await readFile(berkasPenanda, 'utf8').catch(() => '{}'))
const browser = await chromium.launch({ channel: konfig.channel, headless: !argumen.includes('--headed') })
const sesi = {}
let gagal = 0

for (const layar of daftar) {
    const context = await browser.newContext({ baseURL: konfig.base, viewport: { width: W, height: H }, deviceScaleFactor: 1, colorScheme: 'light', locale: 'id-ID', timezoneId: 'Asia/Jakarta', storageState: sesi[layar.peran] })
    try {
        const page = await context.newPage()
        const bacaan = []
        page.on('response', (r) => {
            if (r.headers()['content-type']?.includes('json')) bacaan.push(r.json().then(kumpulkan).catch(() => {}))
        })
        if (!sesi[layar.peran] && konfig.masuk) {
            await konfig.masuk(page, layar.peran)
            sesi[layar.peran] = await context.storageState()
        }

        await page.goto(layar.url, { waitUntil: 'load' })
        // Props halaman pertama Inertia: <script data-page> atau atribut data-page.
        const props = await page.evaluate(() => [...document.querySelectorAll('[data-page]')].map((el) => (el.tagName === 'SCRIPT' ? el.textContent : el.dataset.page)))
        props.forEach((s) => { try { kumpulkan(JSON.parse(s)) } catch { /* bukan JSON */ } })
        await layar.siap?.(page)
        await page.evaluate(() => document.fonts.ready)
        await page.waitForTimeout(400) // animasi dialog/menu selesai
        await Promise.all(bacaan)

        const sisa = await page.evaluate(samarkan, { nama: [...terkumpul], sembunyikan })
        if (sisa.length) throw new Error(`${sisa.length} data asli masih terlihat; tambahkan ke samaran.nama/sembunyikan atau pakai data contoh`)

        // Diukur setelah penyamaran, karena panjang teks ikut berubah.
        const hasil = []
        for (const [i, cari] of (layar.penanda ?? []).entries()) hasil.push(await ukur(page, cari, i + 1))

        const webp = await keWebp(context, await page.screenshot({ animations: 'disabled', caret: 'hide' }))
        const tujuan = path.join(folder, `${layar.gambar}.webp`)
        await writeFile(`${tujuan}.tmp`, webp)
        await rename(`${tujuan}.tmp`, tujuan)
        // Satu gambar bisa dipakai beberapa tahap: beri `id` supaya penandanya tidak saling menimpa.
        penanda[layar.id ?? layar.gambar] = hasil
        console.log(`ok    ${layar.gambar}.webp ${Math.round(webp.length / 1024)} KB, ${hasil.filter(Boolean).length} penanda`)
    } catch (e) {
        gagal++
        console.error(`GAGAL ${layar.gambar}: ${e.message.split('\n')[0]}`)
    } finally {
        await context.close()
    }
}

await browser.close()
await writeFile(berkasPenanda, `${JSON.stringify(penanda, null, 2)}\n`)
console.log(`${terkumpul.size} nama dikenali dan disamarkan. Tetap buka setiap gambar dan periksa dengan mata.`)
process.exit(gagal ? 1 : 0)
