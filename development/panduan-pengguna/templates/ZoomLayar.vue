<template>
    <Dialog v-model:open="terbuka">
        <DialogContent v-if="item" class="h-[calc(100vh-2rem)] max-w-[calc(100vw-2rem)] grid-rows-[auto_1fr_auto] gap-0 p-0 sm:max-w-[calc(100vw-2rem)]">
            <DialogHeader class="flex-row items-center justify-between gap-3 border-b border-border px-4 py-3 pr-12">
                <DialogTitle class="text-sm">Tahap {{ item.tahap }} · {{ item.layar.judul }}</DialogTitle>
                <DialogDescription class="sr-only">{{ item.layar.alt }}</DialogDescription>
                <div class="flex items-center gap-1.5">
                    <Button v-for="z in ZOOM" :key="z.id" type="button" size="sm" :variant="zoom === z.id ? 'default' : 'outline'" @click="zoom = z.id">{{ z.label }}</Button>
                </div>
            </DialogHeader>

            <div class="relative overflow-auto bg-muted p-3">
                <div :style="lebarGambar" class="mx-auto">
                    <Gambar :layar="item.layar" :langkah="item.langkah" eager />
                </div>
                <Button type="button" variant="outline" size="icon" class="fixed left-6 top-1/2 z-10 h-10 w-10 -translate-y-1/2 bg-white shadow-md disabled:opacity-30" aria-label="Layar sebelumnya" :disabled="indeks === 0" @click="geser(-1)">
                    <ChevronLeft class="h-5 w-5" />
                </Button>
                <Button type="button" variant="outline" size="icon" class="fixed right-6 top-1/2 z-10 h-10 w-10 -translate-y-1/2 bg-white shadow-md disabled:opacity-30" aria-label="Layar berikutnya" :disabled="indeks === daftar.length - 1" @click="geser(1)">
                    <ChevronRight class="h-5 w-5" />
                </Button>
            </div>

            <div class="border-t border-border px-4 py-2.5">
                <ol class="flex flex-wrap gap-x-6 gap-y-1 text-sm">
                    <li v-for="s in item.langkah" :key="s.no" class="flex items-center gap-2">
                        <span class="pan-nomor">{{ s.no }}</span><span v-html="s.html" />
                    </li>
                </ol>
                <p class="mt-2 text-xs text-muted-foreground">Layar {{ indeks + 1 }} dari {{ daftar.length }} · gunakan tombol panah ← → di keyboard untuk pindah layar</p>
            </div>
        </DialogContent>
    </Dialog>
</template>

<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { ChevronLeft, ChevronRight } from 'lucide-vue-next'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import Gambar from './GambarBertanda.js'

const props = defineProps({
    daftar: { type: Array, required: true }, // semua layar yang tampil, urut: [{ tahap, layar, langkah }]
})
const indeks = defineModel('indeks', { type: Number, default: null }) // null = tertutup

const ZOOM = [{ id: 'pas', label: 'Pas layar' }, { id: '100', label: '100%' }]
const zoom = ref('pas')

const terbuka = computed({
    get: () => indeks.value !== null,
    set: (v) => { if (!v) indeks.value = null },
})
const item = computed(() => props.daftar[indeks.value] ?? null)
// Pas layar dibatasi lebar dan tinggi window (gambar 16:10); 100% = 1440 px, ukuran layar asli.
const lebarGambar = computed(() => (zoom.value === '100' ? { width: '1440px' } : { width: 'min(100%, calc((100vh - 14rem) * 1.6))' }))

function geser(arah) {
    const baru = indeks.value + arah
    if (baru >= 0 && baru < props.daftar.length) indeks.value = baru
}

function tombol(e) {
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
        e.preventDefault()
        geser(e.key === 'ArrowLeft' ? -1 : 1)
    }
}

watch(terbuka, (buka) => {
    if (buka) window.addEventListener('keydown', tombol)
    else window.removeEventListener('keydown', tombol)
})
onBeforeUnmount(() => window.removeEventListener('keydown', tombol))
</script>
