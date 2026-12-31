import { defineComponent, h, ref } from 'vue'
import { ImageOff } from 'lucide-vue-next'
import { FOLDER_GAMBAR, VERSI_GAMBAR } from './panduan.js'

// Gambar + penanda dalam satu kotak 16:10; posisi penanda berupa persen sehingga ikut skala di semua ukuran.
export default defineComponent({
    props: { layar: Object, langkah: Array, eager: Boolean },
    setup(p) {
        const gagal = ref(false)
        return () => h('div', { class: 'relative aspect-[16/10] w-full' }, [
            gagal.value
                ? h('div', { class: 'flex h-full w-full flex-col items-center justify-center gap-2 bg-muted p-6 text-center text-sm text-muted-foreground' }, [h(ImageOff, { class: 'h-6 w-6' }), p.layar.alt])
                : h('img', { src: `${FOLDER_GAMBAR}/${p.layar.gambar}.webp?v=${VERSI_GAMBAR}`, alt: p.layar.alt, loading: p.eager ? 'eager' : 'lazy', decoding: 'async', class: 'absolute inset-0 h-full w-full', onError: () => { gagal.value = true } }),
            ...(gagal.value ? [] : p.langkah.filter((s) => s.penanda).map((s) => {
                const { x, y, w, h: tinggi } = s.penanda
                const kotak = w && tinggi
                return h('div', { key: s.no, class: 'pan-penanda', style: { left: `${x}%`, top: `${y}%`, width: kotak ? `${w}%` : '0', height: kotak ? `${tinggi}%` : '0' } }, [
                    kotak ? h('span', { class: 'pan-penanda-kotak' }) : null,
                    // Kotak yang menempel di tepi: nomor digeser ke dalam supaya tidak terpotong.
                    h('span', { class: 'pan-nomor pan-penanda-nomor', style: { transform: `translate(${x < 2 ? '0' : '-50%'}, ${y < 3 ? '0' : '-50%'})` } }, String(s.no)),
                ])
            })),
        ])
    },
})
