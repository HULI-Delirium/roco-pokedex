<script setup>
defineProps({ page: Number, size: Number, total: Number })
defineEmits(['page'])
</script>
<template>
  <nav class="pager" v-if="total > size || page > 1" aria-label="结果分页">
    <button :disabled="page <= 1" @click="$emit('page',Math.min(Math.ceil(total/size)||1,page-1))">上一页</button>
    <span>{{ page }} / {{ Math.ceil(total/size) || 1 }}</span>
    <button :disabled="page*size >= total" @click="$emit('page',page+1)">下一页</button>
  </nav>
</template>
