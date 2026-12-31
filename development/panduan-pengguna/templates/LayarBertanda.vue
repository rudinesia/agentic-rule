<template>
    <figure class="my-5">
        <figcaption class="mb-2 text-xs font-semibold uppercase tracking-wide text-muted-foreground">Layar {{ nomorLayar }} dari {{ jumlahLayar }} · {{ layar.judul }}</figcaption>

        <div :class="['grid gap-4', !cetak && 'lg:grid-cols-[1fr_16rem]']">
            <div v-if="cetak" class="overflow-hidden rounded-lg border border-border bg-muted">
                <Gambar :layar="layar" :langkah="langkah" eager />
            </div>
            <button v-else type="button" class="group relative block cursor-zoom-in overflow-hidden rounded-lg border border-border bg-muted text-left focus-visible:ring-2 focus-visible:ring-zinc-200" :aria-label="`Perbesar: ${layar.judul}`" @click="emit('perbesar')">
                <Gambar :layar="layar" :langkah="langkah" />
                <span class="absolute bottom-2 right-2 inline-flex items-center gap-1 rounded-md bg-white/90 px-2 py-1 text-xs font-medium text-foreground shadow ring-1 ring-black/10">
                    <Maximize2 class="h-3.5 w-3.5" /> Perbesar
                </span>
            </button>

            <ol class="space-y-3 text-sm text-foreground">
                <li v-for="s in langkah" :key="s.no" class="flex gap-3">
                    <span class="pan-nomor mt-0.5">{{ s.no }}</span>
                    <span class="leading-relaxed" v-html="s.html" />
                </li>
            </ol>
        </div>

    </figure>
</template>

<script setup>
import { Maximize2 } from 'lucide-vue-next'
import Gambar from './GambarBertanda.js'

defineProps({
    layar: { type: Object, required: true }, // { gambar, judul, alt }
    langkah: { type: Array, required: true }, // [{ no, html, penanda }] dari langkahBernomor()
    nomorLayar: { type: Number, required: true },
    jumlahLayar: { type: Number, required: true },
    cetak: { type: Boolean, default: false }, // tata letak tetap (tidak mengikuti lebar layar), tanpa tombol Perbesar
})
const emit = defineEmits(['perbesar'])
</script>

<style>
/* Magenta tidak dipakai di UI aplikasi mana pun; garis tiga lapis (hitam, putih, magenta) terbaca di latar putih, biru header, dan abu-abu tabel. */
.pan-nomor {
    --penanda: #c2007a;
    display: inline-flex;
    height: 1.75rem;
    width: 1.75rem;
    flex-shrink: 0;
    align-items: center;
    justify-content: center;
    border-radius: 9999px;
    background: var(--penanda);
    color: #fff;
    font-size: 0.8125rem;
    font-weight: 700;
    box-shadow: 0 0 0 2px #fff, 0 0 0 3.5px rgb(0 0 0 / 0.85);
}

.pan-penanda {
    position: absolute;
    pointer-events: none;
}

.pan-penanda-kotak {
    position: absolute;
    inset: 0;
    border: 3px solid #c2007a;
    border-radius: 4px;
    box-shadow: 0 0 0 2px #fff, 0 0 0 3.5px rgb(0 0 0 / 0.85), inset 0 0 0 2px #fff;
}

.pan-penanda-nomor {
    position: absolute;
    left: 0;
    top: 0;
}
</style>
