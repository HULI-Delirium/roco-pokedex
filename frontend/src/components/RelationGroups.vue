<script setup>
import TypeChip from './TypeChip.vue'
import { symbols } from '../relations'
defineProps({ groups: Array, selected: Number, compact: Boolean })
defineEmits(['choose'])
</script>
<template>
  <div class="relations">
    <template v-for="group in groups" :key="group.key">
      <div class="group" :data-kind="group.key" v-if="!compact || group.key !== 'neutral'">
        <b><span aria-hidden="true">{{ symbols[group.key] }}</span> {{ group.title }}</b>
        <div>
          <span class="muted" v-if="!group.items.length">无</span>
          <button v-for="t in group.items" :key="t.id" type="button"
            :aria-pressed="selected === undefined ? undefined : selected === t.id"
            :aria-label="group.title + ' · ' + t.name" @click="$emit('choose',t.id)">
            <TypeChip :type="t"/>
          </button>
        </div>
      </div>
    </template>
  </div>
</template>
<style scoped>
.group { display:flex; gap:12px; align-items:baseline; font-size:14px; padding:5px 0; }
.group b { min-width:5em; color:#536881; font-weight:600; }
.group b span { display:inline-block; width:1em; text-align:center; }
.group[data-kind=weak] b { color:#ae4829; }
.group[data-kind=resist] b { color:#136750; }
.group div { display:flex; flex-wrap:wrap; gap:4px 7px; }
button { border-radius:10px; min-height:34px; }
button :deep(.type-chip) { padding:5px 11px; font-size:14px; }
button[aria-pressed=true] { box-shadow:0 0 0 2px #6557aa; }
button:hover { box-shadow:0 0 0 2px #d99f32; }
@media(max-width:560px) {
  .group { gap:6px; font-size:13px; }
  .group div { gap:4px; }
  button :deep(.type-chip) { padding:5px 7px; }
}
</style>
