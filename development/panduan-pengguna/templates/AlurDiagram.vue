<template>
    <div class="space-y-3">
        <!-- Global: satu kotak per modul, urut menurut proses -->
        <ol v-if="alur.kotak" class="flex flex-wrap items-stretch gap-y-3">
            <li v-for="(k, i) in alur.kotak" :key="k.judul" class="flex items-stretch">
                <component :is="bisaDibuka(k) ? 'button' : 'div'" :type="bisaDibuka(k) ? 'button' : undefined"
                    :class="['flex w-44 flex-col rounded-lg border p-3 text-left text-sm', k.luar ? 'border-dashed border-muted-foreground bg-muted' : disorot(k) ? 'border-primary/40 bg-primary/5' : 'border-border bg-card', bisaDibuka(k) && 'cursor-pointer hover:bg-muted']"
                    @click="bisaDibuka(k) && emit('pilih', k.tahap)">
                    <span v-if="k.luar" class="text-xs text-muted-foreground">Aplikasi lain</span>
                    <span class="flex items-center gap-2 font-medium text-foreground">
                        <span v-if="k.tahap" :class="NOMOR">{{ k.tahap }}</span>{{ k.judul }}
                    </span>
                    <span v-if="k.teks" class="mt-1 text-xs text-muted-foreground">{{ k.teks }}</span>
                    <span v-if="k.peran" class="mt-auto flex flex-wrap gap-1 pt-3">
                        <Badge v-for="p in k.peran" :key="p" :variant="p === peran ? 'default' : 'outline'" class="whitespace-normal">{{ namaPeran[p] }}</Badge>
                    </span>
                </component>
                <ArrowRight v-if="i < alur.kotak.length - 1" class="mx-1.5 h-4 w-4 shrink-0 self-center text-muted-foreground" aria-hidden="true" />
            </li>
        </ol>

        <!-- Modul: satu lajur per pelaku -->
        <div v-else class="grid gap-3" :style="{ gridTemplateColumns: `repeat(${alur.lajur.length}, minmax(0, 1fr))` }">
            <section v-for="l in alur.lajur" :key="l.judul" :class="['rounded-lg border p-3', disorot(l) ? 'border-primary/40 bg-primary/5' : 'border-border bg-card']">
                <header class="mb-3 flex items-start justify-between gap-2">
                    <h4 class="text-xs font-semibold uppercase tracking-wide text-muted-foreground">{{ l.judul }}</h4>
                    <Badge v-if="disorot(l)" class="shrink-0">Peran Anda</Badge>
                </header>
                <ol>
                    <li v-for="(k, i) in l.kotak" :key="k.judul">
                        <component :is="bisaDibuka(k) ? 'button' : 'div'" :type="bisaDibuka(k) ? 'button' : undefined"
                            :class="['flex w-full items-start gap-2 rounded-md border border-border bg-background p-2.5 text-left text-sm', bisaDibuka(k) && 'cursor-pointer hover:bg-muted']"
                            @click="bisaDibuka(k) && emit('pilih', k.tahap)">
                            <span v-if="k.tahap" :class="NOMOR">{{ k.tahap }}</span>
                            <span class="min-w-0">
                                <span class="block font-medium text-foreground">{{ k.judul }}</span>
                                <span v-if="k.teks" class="mt-0.5 block text-xs text-muted-foreground">{{ k.teks }}</span>
                                <span v-if="k.status" class="mt-1.5 block text-xs text-foreground">Status: <strong>{{ k.status }}</strong></span>
                            </span>
                        </component>
                        <ArrowDown v-if="i < l.kotak.length - 1" class="mx-auto my-2 h-4 w-4 text-muted-foreground" aria-hidden="true" />
                    </li>
                </ol>
            </section>
        </div>

        <p v-if="alur.catatan" class="flex items-start gap-2 rounded-lg border border-dashed border-border p-3 text-sm text-muted-foreground">
            <Undo2 v-if="alur.lajur" class="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" /><span>{{ alur.catatan }}</span>
        </p>
    </div>
</template>

<script setup>
import { ArrowDown, ArrowRight, Undo2 } from 'lucide-vue-next'
import { Badge } from '@/components/ui/badge'

const props = defineProps({
    alur: { type: Object, required: true }, // ALUR.global ({ kotak }) atau ALUR[modul] ({ lajur })
    peran: { type: String, default: null },
    namaPeran: { type: Object, required: true }, // PERAN
    tahapTampil: { type: Array, required: true }, // kosong saat cetak: kotak tidak bisa diklik
})
const emit = defineEmits(['pilih'])

const NOMOR = 'flex h-5 min-w-5 shrink-0 items-center justify-center rounded-full bg-primary px-1 text-[11px] font-bold text-primary-foreground'
const disorot = (k) => props.peran !== null && !!k.peran?.includes(props.peran)
const bisaDibuka = (k) => k.tahap !== undefined && props.tahapTampil.includes(k.tahap)
</script>
