<script setup>
defineProps({ name: { type: String, required: true } })
</script>

<template>
  <svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor"
    stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path v-if="name === 'book'" d="M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14M6 9h2m-2 4h2"/>
    <g v-else-if="name === 'egg'">
      <path d="M20 14a8 8 0 0 1-16 0C4 9 8 2 12 2s8 7 8 12Z"/>
      <path d="m5 12 4 2 3-4 3 4 4-2"/>
    </g>
    <path v-else-if="name === 'magic'" d="m3 18 12-12 3 3L6 21zm9-9 3 3M6 3v5M3.5 5.5h5M19 14v6m-3-3h6m-2-15v2m-1-1h2"/>
    <g v-else-if="name === 'search'">
      <circle cx="10.5" cy="10.5" r="7.5"/><path d="m16 16 5 5"/>
    </g>
    <path v-else-if="name === 'filter'" d="M2 7h5m4 0h11M2 17h11m4 0h5M11 7a2 2 0 1 1-4 0 2 2 0 0 1 4 0Zm6 10a2 2 0 1 1-4 0 2 2 0 0 1 4 0Z"/>
    <path v-else-if="name === 'reset'" d="M4 5v5h5M4 10a8.5 8.5 0 1 1 1 7"/>
    <path v-else-if="name === 'left'" d="m15 5-7 7 7 7"/>
    <path v-else-if="name === 'right'" d="m9 5 7 7-7 7"/>
    <path v-else-if="name === 'grid'" d="M3 3h7v7H3zm11 0h7v7h-7zM3 14h7v7H3zm11 0h7v7h-7z"/>
    <path v-else-if="name === 'stats'" d="M4 20v-6h3v6zm7 0V9h3v11zm7 0V4h3v16z" fill="currentColor" stroke="none"/>
    <path v-else-if="name === 'play'" fill="currentColor" stroke="none" d="M6 4a1.5 1.5 0 0 1 2.2-1.3l12 8a1.5 1.5 0 0 1 0 2.6l-12 8A1.5 1.5 0 0 1 6 20Z" />
    <path v-else-if="name === 'scope'" d="m7 8 11-5 3 7-12 3zm0 1-5 2 1.5 3 5-2M13 12v9m-5 0 5-7 5 7M18 2l4 9" />
    <path v-else-if="name === 'radar'" d="m12 2 9 5v10l-9 5-9-5V7Zm0 4 6 4-3 6-6 1-3-6Z" />
    <path v-else-if="name === 'matrix'" d="M3 3h7v7H3zm11 0h7v7h-7zM3 14h7v7H3zm11 4 3 3 5-7" />
    <path v-else-if="name === 'star'" fill="currentColor" stroke="none" d="M12 0C14 8 16 10 24 12 16 14 14 16 12 24 10 16 8 14 0 12 8 10 10 8 12 0Z"/>
  </svg>
</template>
