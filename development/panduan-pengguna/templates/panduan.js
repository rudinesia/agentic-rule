// Satu-satunya sumber teks Panduan Pengguna. `untuk` memakai nilai prop `peran` dari controller.
// Penanda = persen dari gambar 1440×900, disalin dari penanda.json hasil potret.mjs; null = langkah tanpa sorotan.
// Label UI ditulis persis seperti di aplikasi dan diapit **tebal**. {nama} diganti nilai dari server.

export const FOLDER_GAMBAR = '/images/panduan'
// Naikkan setiap kali gambar diganti, supaya browser tidak memakai cache lama.
export const VERSI_GAMBAR = 'YYYY-MM-DD'

export const PERAN = { skpd: 'Admin SKPD', verifikator: 'Verifikator BKPSDM', admin: 'Admin BKPSDM', pimpinan: 'Pimpinan' }

const PENGUSUL = ['skpd', 'admin']

// Setiap modul wajib punya ALUR[id] dan satu bagian `jenis: 'alur', alur: id`.
export const MODUL = { usulan: 'Usulan' }

// Bagian "Role yang terlibat": satu baris per role di PERAN, dari permission di kode.
export const PERAN_TERLIBAT = {
    skpd: { tugas: 'Mengusulkan pegawai dan mengisi Surat Pengantar.', data: 'SKPD sendiri', modul: ['usulan'] },
    admin: { tugas: 'Mengusulkan pegawai untuk SKPD mana pun dan mencetak SK.', data: 'Semua SKPD', modul: ['usulan'] },
    verifikator: { tugas: 'Memeriksa usulan dan memutuskan hasilnya.', data: 'Semua SKPD', modul: ['usulan'] },
    pimpinan: { tugas: 'Melihat rekap.', data: 'Semua SKPD', modul: [] },
}

/** @typedef {{judul:string, teks?:string, tahap?:number|string, peran?:string[], luar?:boolean, status?:string}} Kotak */
// `global`: satu kotak per modul (`luar` = aplikasi lain). Lainnya: satu lajur per pelaku di dalam modul.
export const ALUR = {
    global: {
        kotak: [
            { tahap: 4, judul: 'Usulan', teks: 'Mengusulkan, memverifikasi, dan menerbitkan SK.', peran: ['skpd', 'admin', 'verifikator'] },
            { judul: 'E-Personal', teks: 'Riwayat pegawai bertambah otomatis.', luar: true },
        ],
    },
    usulan: {
        lajur: [
            { judul: 'Pengusul', peran: PENGUSUL, kotak: [{ tahap: 5, judul: 'Buat usulan', teks: 'Memilih pegawai yang diusulkan.', status: 'Sedang Diproses' }] },
            { judul: 'Verifikator BKPSDM', peran: ['verifikator'], kotak: [{ judul: 'Verifikasi', teks: 'Memeriksa dan memutuskan usulan.', status: 'Disetujui' }] },
        ],
        catatan: 'Usulan yang belum memenuhi syarat kembali ke pengusul untuk diperbaiki, lalu diverifikasi ulang.',
    },
}

export const KELOMPOK = [
    { judul: 'Pahami', tahap: [1, 2, 3] },
    { judul: 'Modul Usulan', tahap: [4, 5] },
]

/** @typedef {{x:number,y:number,w?:number,h?:number}} Penanda tanpa w/h = hanya lingkaran nomor */
/** @typedef {{teks:string, untuk?:string[], penanda?:Penanda|null}} Langkah */
/** @typedef {{gambar:string, judul:string, alt:string, untuk?:string[], langkah:Langkah[]}} Layar */
/** @typedef {{id:string, tahap:number|string, judul:string, untuk:string[]|'semua', jenis?:'alur'|'peran'|'syarat'|'status', alur?:string,
 *            ringkasan?:string, tautan?:string, layar?:Layar[], penting?:string, hasil?:string}} Bagian */

/** @type {Bagian[]} Contoh; ganti seluruhnya. */
export const BAGIAN = [
    { id: 'alur', tahap: 1, judul: 'Alur aplikasi', untuk: 'semua', jenis: 'alur', alur: 'global' },
    { id: 'peran', tahap: 2, judul: 'Role yang terlibat', untuk: 'semua', jenis: 'peran' },
    { id: 'syarat', tahap: 3, judul: 'Siapa, Apa, Syarat', untuk: 'semua', jenis: 'syarat' },
    { id: 'alur-usulan', tahap: 4, judul: 'Alur modul Usulan', untuk: ['skpd', 'admin', 'verifikator'], jenis: 'alur', alur: 'usulan' },
    {
        id: 'buat-usulan', tahap: 5, judul: 'Membuat usulan', untuk: PENGUSUL, tautan: 'nominatif',
        ringkasan: 'Anda memilih pegawai yang akan diusulkan (1 sampai {maks} orang).',
        layar: [
            {
                gambar: 'nominatif-index', judul: 'Nominatif Usulan',
                alt: 'Halaman Nominatif Usulan berisi daftar usulan dan tombol Buat Baru',
                langkah: [
                    { teks: 'Di menu samping, klik **Nominatif Usulan**.', penanda: { x: 0.6, y: 24.1, w: 15.4, h: 4.6 } },
                    { teks: 'Di pojok kanan atas halaman, klik **Buat Baru**.', penanda: { x: 89.4, y: 8.1, w: 9.1, h: 5.1 } },
                ],
            },
        ],
        penting: 'Usulan yang SK-nya sudah dicetak tidak bisa diubah.',
        hasil: 'Usulan tampil di daftar dengan status **Sedang Diproses**.',
    },
]

// Bagian, layar, dan langkah untuk satu peran. `semua` = lihat semua bagian (super-admin). Layar tanpa langkah dibuang.
export function bagianUntuk(peran, semua = false) {
    const cocok = (untuk) => semua || !untuk || untuk === 'semua' || (peran !== null && untuk.includes(peran))

    return BAGIAN.filter((b) => cocok(b.untuk)).map((b) => (!b.layar ? b : {
        ...b,
        layar: b.layar
            .filter((l) => cocok(l.untuk))
            .map((l) => ({ ...l, langkah: l.langkah.filter((s) => cocok(s.untuk)) }))
            .filter((l) => l.langkah.length),
    }))
}

// Teks → HTML aman untuk v-html: escape, **tebal**, {nama}, dan [[tahap:n]] (tombol bila tahapnya tampil, selain itu teks).
// Klik tombolnya ditangkap lewat delegasi pada [data-tahap]; bandingkan sebagai String karena tahap bisa '3a'.
const escapeHtml = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
export const formatTeks = (teks, { nilai = {}, tahapTampil = [] } = {}) => escapeHtml(String(teks ?? ''))
    .replace(/\{(\w+)\}/g, (asli, k) => (k in nilai ? escapeHtml(String(nilai[k])) : asli))
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\[\[tahap:(\w+)\]\]/g, (_, n) => (tahapTampil.map(String).includes(n)
        ? `<button type="button" class="font-medium text-primary underline" data-tahap="${n}">Tahap ${n}</button>`
        : `Tahap ${n}`))

// Nomor langkah berlanjut antar layar dalam satu bagian, dihitung setelah penyaringan peran.
export function langkahBernomor(b, indeksLayar, format = formatTeks) {
    const awal = b.layar.slice(0, indeksLayar).reduce((n, l) => n + l.langkah.length, 0)
    return b.layar[indeksLayar].langkah.map((s, i) => ({ no: awal + i + 1, html: format(s.teks), penanda: s.penanda }))
}
