<script setup>
import { stats, use_query } from '../analysis'
import { getTypes } from '../api'
import TypeChip from './TypeChip.vue'
const values = defineModel({ required:true })
const {data:types, error, retry} = use_query(() => true,getTypes)
</script>
<template>
  <div class="lab-tools constraints">
    <label>学习方式
      <select v-model="values.learn_scope">
        <option value="all">全部方式</option><option value="native">本身可学</option>
        <option value="level">升级学习</option><option value="stone">技能石</option><option value="pool">等级未知的技能池</option>
      </select>
    </label>
    <label>形态
      <select v-model="values.leader_scope">
        <option value="all">全部形态</option><option value="normal">非首领</option><option value="leader">首领</option>
      </select>
    </label>
    <details>
      <summary>属性与种族值筛选 {{ values.type_ids.length ? '· 已选 ' + values.type_ids.length + ' 种属性' : '' }}</summary>
      <div class="element-filter">
        <label v-for="t in types" :key="t.id"><input v-model="values.type_ids" type="checkbox" :value="t.id"
          :disabled="values.type_ids.length>=2 && !values.type_ids.includes(t.id)"/><TypeChip :type="t"/></label>
        <button v-if="error" type="button" @click="retry">{{ error }} · 重试</button>
      </div>
      <label>精灵属性 <select v-model="values.type_mode"><option value="any">任一命中</option><option value="all">全部命中</option></select></label>
      <label>总和下限 <input type="number" min="0" max="65535" v-model.number="values.stat_min"/></label>
      <label>总和上限 <input type="number" min="0" max="65535" v-model.number="values.stat_max"/></label>
      <div>
        <label v-for="[key,label] in stats" :key="key">{{ label }} ≥ <input type="number" min="0" max="65535" v-model.number="values.stat_floors[key]"/></label>
      </div>
      <small>最多选择两种属性。设置任何数值条件时排除种族值暂缺的精灵。</small>
    </details>
  </div>
</template>
<style scoped>
.constraints { margin:15px 0; }
details { flex:1 0 100%; min-width:0; }
summary { color:var(--accent); cursor:pointer; }
label { display:inline-flex; align-items:center; gap:4px; margin:4px 10px 4px 0; }
input[type=number] { width:78px; }
.element-filter { display:flex; flex-wrap:wrap; margin:8px 0; }
</style>
