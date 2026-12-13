<script>
const available = new Set(__PORTRAIT_SLUGS__)
</script>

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
    v-if="available.has(slug) && !failed"
    class="portrait"
    :style="style"
    :src="src"
    :alt="name"
    loading="lazy"
    @error="failed = true"
  />
  <div v-else class="portrait portrait-fallback" :style="style" role="img" :aria-label="name || slug">
    <svg viewBox="0 0 112 112" aria-hidden="true">
      <path fill="#447eb2" stroke="#ffedb1" stroke-width="2"
        d="M25 74 12 99l16-4 8 12 14-26M87 74l13 25-16-4-8 12-14-26" />
      <circle cx="56" cy="55" r="42" fill="#ffefb8" stroke="#c88c3a" stroke-width="1.5" />
      <circle cx="56" cy="55" r="38" fill="#fffdf2" stroke="#e2b055" />
      <circle cx="56" cy="55" r="34" fill="var(--haze, #e6f5ff)" stroke="#cfa459" stroke-dasharray="2 4" />
      <path fill="#ffcd5c" stroke="#ae7224" stroke-linejoin="round"
        d="M56 2 60 10 69 11 62 18 64 27 56 22 48 27 50 18 43 11 52 10Z" />
      <path fill="#dfa44e" d="M16 45Q17 54 23 55Q17 56 16 65Q15 56 9 55Q15 54 16 45
        M96 45Q97 54 103 55Q97 56 96 65Q95 56 89 55Q95 54 96 45" />
    </svg>
    <span>{{ initial }}</span>
  </div>
</template>
