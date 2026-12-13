<script setup>
import { computed, ref, watch } from 'vue'
import { listMoves, searchCombination } from '../api'
import { use_query } from '../analysis'
import { combo as form, category, filters, filter_body, lesson } from '../searchFilters'
import SearchFilters from './SearchFilters.vue'
import CompareButton from './CompareButton.vue'
import Portrait from './Portrait.vue'
import TypeChip from './TypeChip.vue'
import LabPager from './LabPager.vue'

const term = ref('')
const search = ref(null)
const result = ref(null)
const page = ref(1)
watch([term,page], ([text],_,cleanup) => {
  search.value = null
  if (text.trim()) {
    const timer = setTimeout(() => { search.value = { keyword:text.trim(),page:page.value,size:8 } },180)
    cleanup(()=>clearTimeout(timer))
  }
})
watch(term,()=>{page.value=1})
const { data:moves, error:searchError } = use_query(search,listMoves)
const choice = computed(() => [...form.include,...form.exclude].map(m=>m.id))
const {data,loading,error,retry} = use_query(()=>form.submitted,searchCombination)
watch(()=>[form.include,form.exclude,form.mode,form.k,form.filters],()=>{
  form.submitted=null
  if (form.k>form.include.length) form.k=Math.max(1,form.include.length)
},{deep:true})
function submit(n) {
  form.submitted = {
    include_move_ids:form.include.map(m=>m.id),exclude_move_ids:form.exclude.map(m=>m.id),
    match_mode:form.include.length?form.mode:'all',
    min_matches:form.include.length && form.mode==='at_least'?form.k:null,
    ...filter_body(form.filters),page:n,size:24,
  }
  term.value=''
}
function reset() {
  Object.assign(form,{include:[],exclude:[],mode:'all',k:1,filters:filters(),submitted:null})
  term.value=''
}
watch(data, value=>{ if(value && value.page>1) result.value?.scrollIntoView() }, {flush:'post'})
</script>

<template>
  <section class="panel combination">
    <h2>组合反查</h2>
    <p class="muted">包含和排除各可选 8 项，使用相同的学习方式。可学习的技能不一定能同时装备。</p>
    <div class="toolbar">
      <input v-model="term" type="search" aria-label="搜索组合技能" placeholder="输入技能名称，如 偷袭"/>
      <button @click="reset">重置条件</button>
    </div>
    <p class="error" v-if="searchError">{{ searchError }}</p>
    <div v-if="moves" class="choices">
      <p v-if="!moves.total">没有匹配的技能</p>
      <div class="choice" v-for="m in moves.items" :key="m.id">
        <b>{{ m.name }}</b><TypeChip :type="m.type"/><span>{{ category[m.category] }} · #{{ m.id }}</span>
        <button v-for="(label,key) in { include:'＋ 包含',exclude:'－ 排除' }" :key="key" :disabled="choice.includes(m.id) || form[key].length>=8"
          @click="form[key].push(m);term=''">{{ label }}</button>
      </div>
      <LabPager :page="page" :total="moves.total" :size="8" @page="page=$event"/>
    </div>
    <div v-for="(label,key) in {include:'包含技能',exclude:'排除技能'}" :key="key" class="bookmarks" :class="key">
      <b>{{ label }}</b>
      <small v-if="!form[key].length">未指定</small>
      <button v-for="(m,i) in form[key]" :key="m.id" @click="form[key].splice(i,1)">
        {{ m.name }} <small>#{{ m.id }}</small> ×
      </button>
    </div>
    <form @submit.prevent="submit(1)">
      <div class="lab-tools" v-if="form.include.length">
        <label v-for="(label,key) in {all:'全部命中',any:'任意命中',at_least:'至少命中'}" :key="key">
          <input type="radio" v-model="form.mode" :value="key"/> {{ label }}
        </label>
        <select aria-label="至少命中数" v-if="form.mode==='at_least'" v-model="form.k">
          <option v-for="n in form.include.length" :key="n" :value="n">{{ n }} 项</option>
        </select>
      </div>
      <SearchFilters v-model="form.filters"/>
      <button class="btn" type="submit" :disabled="!choice.length || loading">{{ loading?'正在查询…':'查找精灵' }}</button>
    </form>
  </section>
  <div v-if="error" class="state error">{{ error }} <button @click="retry">重试</button></div>
  <section v-if="data" class="evidence" ref="result">
    <h2 aria-live="polite">符合条件 · {{ data.total }} 只</h2>
    <article class="panel" v-for="s in data.items" :key="s.id">
      <RouterLink :to="'/sprites/'+s.id"><Portrait :slug="s.name" :name="s.display_name" :size="58"/>{{ s.display_name }}</RouterLink>
      <span class="type-row"><TypeChip v-for="t in s.types" :type="t" :key="t.id"/></span>
      <small>总和 {{ s.stat_total || '暂缺' }}</small>
      <b>{{ s.skills.length ? '命中 '+s.hits+' / '+s.skills.length : '已排除指定技能' }}</b>
      <CompareButton :id="s.id"/>
      <div class="proof" v-if="s.skills.length">
        <span v-for="m in s.skills" :key="m.move_id" :class="{miss:!m.sources.length}">
          <RouterLink :to="{path:'/moves',query:{kw:m.name,move:m.move_id}}">{{ m.name }} #{{ m.move_id }}</RouterLink>
          · {{ m.sources.map(lesson).join('、') || '未命中' }}
        </span>
      </div>
    </article>
    <LabPager :page="data.page" :size="data.size" :total="data.total" @page="submit"/>
  </section>
</template>
<style scoped>
h2 { color:#494c86; }
.combination h2 { margin-top:0; }
.toolbar { margin-top:16px; }
.toolbar input { min-width:130px; }
.choice, .bookmarks, .evidence article, .proof { display:flex; flex-wrap:wrap; gap:12px; align-items:center; }
.choice { padding:9px; border-bottom:1px dashed var(--line); }
.choice span { font-size:13px; color:var(--muted); }
.choice button:first-of-type { margin-left:auto; }
.choice button:enabled { color:#51539b; font-weight:bold; }
.choices { max-height:320px; overflow:auto; padding:8px; background:#f6f5ff; border-radius:16px; }
.bookmarks { margin:12px 0; min-height:44px; }
.bookmarks button, .proof span { font-size:14px; padding:6px 10px; background:#f0f0ff; color:#484780; border-radius:6px 12px 12px 6px; border-left:3px solid #8484c5; }
.wind .bookmarks button { animation:stamp .22s ease-out both; }
.exclude button { color:#884625; background:#fff1e7; border-color:#e8aa67; }
.evidence { scroll-margin-top:94px; }
.evidence article { margin-bottom:10px; padding:14px 20px; }
.evidence article > a { display:flex; align-items:center; gap:10px; font-weight:bold; }
.evidence b { margin-left:auto; color:#4a4f8d; }
.proof { width:100%; }
.proof span { background:#e7f6ee; color:#236742; border-color:#83c7a3; font-size:13px; }
.proof .miss { background:#f2f4f8; color:#546781; border-color:#c6d1e1; }
</style>
