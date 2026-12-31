<template>
    <div class="overflow-x-auto rounded-lg border border-border">
        <table class="w-full text-left text-sm">
            <thead class="bg-primary text-primary-foreground">
                <tr><th v-for="k in ['Role', 'Tugas', 'Data yang terlihat', 'Modul']" :key="k" class="px-3 py-2 font-semibold">{{ k }}</th></tr>
            </thead>
            <tbody>
                <tr v-for="(r, id) in terlibat" :key="id" :class="['border-t border-border align-top', id === peran && 'bg-primary/5']">
                    <td class="px-3 py-2.5 font-medium text-foreground">{{ namaPeran[id] }}<Badge v-if="id === peran" class="mt-1 block w-fit">Peran Anda</Badge></td>
                    <td class="px-3 py-2.5 text-foreground">{{ r.tugas }}</td>
                    <td class="px-3 py-2.5 text-muted-foreground">{{ r.data }}</td>
                    <td class="px-3 py-2.5 text-muted-foreground">{{ r.modul.map((m) => modul[m]).join(', ') || 'Hanya melihat' }}</td>
                </tr>
            </tbody>
        </table>
    </div>
</template>

<script setup>
import { Badge } from '@/components/ui/badge'

defineProps({
    terlibat: { type: Object, required: true }, // PERAN_TERLIBAT
    namaPeran: { type: Object, required: true }, // PERAN
    modul: { type: Object, required: true }, // MODUL
    peran: { type: String, default: null },
})
</script>
