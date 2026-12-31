#!/usr/bin/env node
// Memeriksa data panduan (format templates/panduan.js) dan gambarnya.
//
//   node cek-panduan.mjs <panduan.js> <folder gambar>
//
// GAGAL = harus diperbaiki (exit 1). PERIKSA = baca kalimatnya, bisa jadi memang benar.
import { readdir, readFile } from 'node:fs/promises'
import path from 'node:path'
import { pathToFileURL } from 'node:url'

const [berkas, folder] = process.argv.slice(2)
if (!berkas || !folder) { console.error('Pemakaian: node cek-panduan.mjs <panduan.js> <folder gambar>'); process.exit(2) }

const { BAGIAN, PERAN, KELOMPOK, VERSI_GAMBAR, MODUL = {}, ALUR = {}, PERAN_TERLIBAT = {} } = await import(pathToFileURL(path.resolve(berkas)))
const gagal = []
const periksa = []

function ukuranWebp(b) {
    if (b.toString('latin1', 0, 4) !== 'RIFF' || b.toString('latin1', 8, 12) !== 'WEBP') return null
    const jenis = b.toString('latin1', 12, 16)
    if (jenis === 'VP8X') return [b.readUIntLE(24, 3) + 1, b.readUIntLE(27, 3) + 1]
    if (jenis === 'VP8L') { const n = b.readUInt32LE(21); return [(n & 0x3fff) + 1, ((n >>> 14) & 0x3fff) + 1] }
    return [b.readUInt16LE(26) & 0x3fff, b.readUInt16LE(28) & 0x3fff]
}

const KATA = [
    [/\bdi (atas|bawah)(?! (nama|kolom|tombol|judul|pilihan|menu|layar))\b/i, 'rujukan arah'],
    [/\b(silakan|silahkan|mohon|harap)\b/i, 'kata basa-basi'],
    [/\b(submit|input|upload|download|field|dropdown|checkbox|modal|popup|record|database|endpoint|error|user)\b/i, 'istilah teknis'],
]
function teks(lokasi, isi) {
    if (!isi) return
    if (/(?<!\d)(?!99)\d{18}(?!\d)/.test(isi)) gagal.push(`${lokasi}: berisi angka 18 digit yang menyerupai NIP`)
    if ((isi.match(/\*\*/g) ?? []).length % 2) gagal.push(`${lokasi}: tanda ** tidak berpasangan`)
    for (const [, n] of isi.matchAll(/\[\[tahap:(\w+)\]\]/g)) if (!tahap.includes(n)) gagal.push(`${lokasi}: merujuk Tahap ${n} yang tidak ada`)
    const tanpaLabel = isi.replace(/\*\*.+?\*\*/g, '') // label UI boleh memakai kata apa pun
    for (const [pola, sebab] of KATA) { const m = tanpaLabel.match(pola); if (m) periksa.push(`${lokasi}: "${m[0]}" (${sebab})`) }
}

const tahap = BAGIAN.map((b) => String(b.tahap))
const dipakai = new Set()
const ganda = (arr) => arr.filter((x, i) => arr.indexOf(x) !== i)
ganda(tahap).forEach((t) => gagal.push(`Tahap ${t} dipakai lebih dari sekali`))
ganda(BAGIAN.map((b) => b.id)).forEach((id) => gagal.push(`id ${id} dipakai lebih dari sekali`))
if (!/^\d{4}-\d{2}-\d{2}/.test(VERSI_GAMBAR)) gagal.push('VERSI_GAMBAR belum diisi tanggal')

const cekPeran = (lokasi, untuk) => Array.isArray(untuk) && untuk.filter((p) => !(p in PERAN)).forEach((p) => gagal.push(`${lokasi}: peran "${p}" tidak ada di PERAN`))

for (const b of BAGIAN) {
    const t = `Tahap ${b.tahap}`
    if (!KELOMPOK.some((k) => k.tahap.map(String).includes(String(b.tahap)))) gagal.push(`${t}: tidak masuk KELOMPOK, jadi tidak tampil di Daftar Isi`)
    cekPeran(t, b.untuk)
    for (const k of ['ringkasan', 'penting', 'hasil']) teks(`${t} ${k}`, b[k])
    for (const l of b.layar ?? []) {
        const lokasi = `${t} ${l.gambar}`
        dipakai.add(l.gambar)
        cekPeran(lokasi, l.untuk)
        if (!l.alt) gagal.push(`${lokasi}: alt kosong`)
        if (l.langkah.filter((s) => s.penanda).length > 5) periksa.push(`${lokasi}: lebih dari 5 penanda, pertimbangkan dipecah`)
        l.langkah.forEach((s, i) => {
            const di = `${lokasi} langkah ${i + 1}`
            cekPeran(di, s.untuk)
            teks(di, s.teks)
            if (!s.penanda) return
            const { x, y, w = 0, h = 0 } = s.penanda
            if (![x, y, w, h].every(Number.isFinite) || x < 0 || y < 0 || x + w > 100.1 || y + h > 100.1) gagal.push(`${di}: penanda di luar gambar`)
        })
    }
}

// Isi wajib: alur global, role yang terlibat, dan alur tiap modul.
const wajibSemua = (b, nama) => { if (!b) gagal.push(`${nama}: belum ada`); else if (b.untuk !== 'semua') gagal.push(`${nama}: harus tampil untuk semua role`) }
wajibSemua(BAGIAN.find((b) => b.jenis === 'alur' && b.alur === 'global'), 'Diagram alur aplikasi (global)')
wajibSemua(BAGIAN.find((b) => b.jenis === 'peran'), 'Bagian role yang terlibat')
if (!Object.keys(MODUL).length) gagal.push('MODUL kosong: daftar modul dan alurnya belum ada')
for (const id of ['global', ...Object.keys(MODUL)]) {
    const a = ALUR[id]
    const isi = [...(a?.kotak ?? []), ...(a?.lajur ?? []).flatMap((l) => l.kotak)]
    if (!isi.length) { gagal.push(`ALUR.${id}: belum ada`); continue }
    if (id !== 'global' && !BAGIAN.some((b) => b.jenis === 'alur' && b.alur === id)) gagal.push(`Modul ${id}: tidak ada tahap yang menampilkan alurnya`)
    a.lajur?.forEach((l) => cekPeran(`ALUR.${id} ${l.judul}`, l.peran))
    for (const k of isi) {
        cekPeran(`ALUR.${id} ${k.judul}`, k.peran)
        teks(`ALUR.${id} ${k.judul}`, k.teks)
        if (k.tahap !== undefined && !tahap.includes(String(k.tahap))) gagal.push(`ALUR.${id} ${k.judul}: merujuk Tahap ${k.tahap} yang tidak ada`)
    }
    teks(`ALUR.${id} catatan`, a.catatan)
}
for (const p of Object.keys(PERAN)) {
    const r = PERAN_TERLIBAT[p]
    if (!r?.tugas || !r?.data) { gagal.push(`PERAN_TERLIBAT.${p}: tugas atau data belum diisi`); continue }
    teks(`PERAN_TERLIBAT.${p}`, r.tugas)
    r.modul.filter((m) => !(m in MODUL)).forEach((m) => gagal.push(`PERAN_TERLIBAT.${p}: modul "${m}" tidak ada di MODUL`))
}

const file = (await readdir(folder)).filter((f) => f.endsWith('.webp'))
for (const g of dipakai) {
    if (!file.includes(`${g}.webp`)) { gagal.push(`${g}.webp tidak ada`); continue }
    const isi = await readFile(path.join(folder, `${g}.webp`))
    const ukuran = ukuranWebp(isi)
    if (ukuran?.join('x') !== '1440x900') gagal.push(`${g}.webp berukuran ${ukuran?.join('x') ?? 'tidak terbaca'}, seharusnya 1440x900`)
    if (isi.length > 450 * 1024) gagal.push(`${g}.webp ${Math.round(isi.length / 1024)} KB, batas 450 KB`)
}
file.filter((f) => !dipakai.has(f.slice(0, -5))).forEach((f) => periksa.push(`${f} tidak dipakai`))

periksa.forEach((p) => console.log(`PERIKSA ${p}`))
gagal.forEach((g) => console.log(`GAGAL   ${g}`))
console.log(`${BAGIAN.length} tahap, ${dipakai.size} gambar: ${gagal.length} gagal, ${periksa.length} perlu diperiksa`)
process.exit(gagal.length ? 1 : 0)
