<script setup>
import { computed, ref, watch } from 'vue'

const props = defineProps({
  slug: { type: String, required: true },
  name: { type: String, default: '' },
  size: { type: Number, default: 64 },
})

const failed = ref(false)
watch(() => props.slug, () => { failed.value = false })

const src = computed(() => `/portraits/${props.slug}.webp`)
const initial = computed(() => (props.name || props.slug || '?').slice(0, 1))
const style = computed(() => ({ width: `${props.size}px`, height: `${props.size}px`, flexBasis: `${props.size}px` }))
</script>

<template>
  <img
    v-if="!failed"
    class="portrait"
    :style="style"
    :src="src"
    :alt="name"
    loading="lazy"
    @error="failed = true"
  />
  <div v-else class="portrait portrait-fallback" :style="style">{{ initial }}</div>
</template>
