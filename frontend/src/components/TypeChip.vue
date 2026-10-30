<script setup>
import { computed } from 'vue'
import { typeColor } from '../typeColors'

const props = defineProps({ type: { type: Object, required: true } })
const color = computed(() => typeColor(props.type.id))
</script>

<template>
  <span class="type-chip" :style="{ background: color }">{{ type.name }}</span>
</template>
