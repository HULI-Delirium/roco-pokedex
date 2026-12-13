<script setup>
import { computed, ref, watch, toRefs } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getMatrix, getTypes, getSprite, effectiveness, getCounters } from '../api'
import { counterDraft, filter_body, category, lesson } from '../searchFilters'
import { use_query } from '../analysis'
import SpritePicker from './SpritePicker.vue'
import SearchFilters from './SearchFilters.vue'
import Portrait from './Portrait.vue'
import TypeChip from './TypeChip.vue'
import CompareButton from './CompareButton.vue'
import LabPager from './LabPager.vue'
import TypeMatrix from './TypeMatrix.vue'
import SnapshotAtlas from './SnapshotAtlas.vue'

const route = useRoute()
const router = useRouter()
const { data:matrix, error, retry } = use_query(()=>true,getMatrix)
const { data:types, error:typeError, retry:retry_types } = use_query(()=>matrix.value?.rule?.id,getTypes)
const target = computed(()=> Number(route.query.target || 0))
const { data:sprite, error:targetError } = use_query(()=>matrix.value?.rule && target.value ? target.value : null,getSprite)
const attack = computed(()=> Number(route.query.atk || 2))
const defense = computed(()=> sprite.value?.types[0]?.id || Number(route.query.def || 5))
const second = computed(()=> target.value ? sprite.value?.types[1]?.id : Number(route.query.second) || undefined)
const args = computed(()=> !types.value || (target.value && !sprite.value) ? null : {
  attack_type_id:attack.value,defense_type_id:defense.value,second_type_id:second.value,
})
const {data:calculation,error:calcError} = use_query(args,effectiveness)
const effect = computed(()=>calculation.value?.effects[0])
function update(query) {
  router.replace({query:{...route.query,...query}})
}
function set_defense(def,other) {
  update({def,second: Number(other)===Number(def)?undefined:other || undefined,target:undefined})
}
function pick(a,d) {
  update({atk:a,def:d,second:undefined,target:undefined})
}
const { restrictions, limited, submitted:request } = toRefs(counterDraft)
const eligible = computed(() => {
  if (!effect.value || !request.value || request.value.target_id !== target.value) return null
  if (limited.value && request.value.attack_type_id !== attack.value) return null
  return request.value
})
const {data:counters,loading,error:searchError} = use_query(eligible,getCounters)
watch([restrictions,limited],()=>{request.value=null},{deep:true})
function search(page) {
  request.value={...filter_body(restrictions.value),target_id:target.value,
    attack_type_id:limited.value?attack.value:null,page,size:12}
}
const results=ref(null)
watch(counters, value=>{ if(value && value.page>1) results.value?.scrollIntoView() },{flush:'post'})
const name = id => types.value.find(t=>t.id===id)?.name
</script>
<template>
  <SnapshotAtlas v-if="matrix && !matrix.rule" />
  <section v-else class="panel matchups">
    <div class="lab-tools">
      <h2>属性研究</h2>
      <small v-if="matrix">图鉴快照 {{ matrix.snapshot }}</small>
      <b v-if="matrix?.rule">{{ matrix.rule.version_label }} · {{ matrix.rule.verified_at }}</b>
    </div>
    <button v-if="error || typeError" class="error" @click="typeError ? retry_types() : retry()">{{ error || typeError }} · 重试</button>
    <p v-else-if="!matrix">正在核对规则版本…</p>
    <template v-else-if="types">
      <div class="lab-tools calculator">
        <label>攻击技能属性
          <select aria-label="攻击技能属性" :value="attack" @change="update({atk:$event.target.value})">
            <option v-for="t in types" :key="t.id" :value="t.id">{{ t.name }}</option>
          </select>
        </label>
        <label>防守属性
          <select aria-label="防守主属性" :value="defense" @change="set_defense($event.target.value,second)">
            <option v-for="t in types" :key="t.id" :value="t.id">{{ t.name }}</option>
          </select>
        </label>
        <label>副属性
          <select aria-label="防守副属性" :value="second || ''" @change="set_defense(defense,$event.target.value)">
            <option value="">无</option><option v-for="t in types.filter(t=>t.id!==defense)" :key="t.id" :value="t.id">{{ t.name }}</option>
          </select>
        </label>
        <SpritePicker placeholder="选择目标精灵，自动带入防守属性" @pick="update({target:$event.id,def:undefined,second:undefined})"/>
      </div>
      <p class="error" v-if="calcError || targetError">{{ calcError || targetError }}</p>
      <div v-if="effect" class="notice" aria-live="polite">
        <RouterLink v-if="sprite" :to="'/sprites/'+sprite.id">{{ sprite.display_name }} · </RouterLink>
        {{ name(attack) }} → {{ name(defense) }} ×{{ effect.primary }}
        <template v-if="second">、{{ name(attack) }} → {{ name(second) }} ×{{ effect.secondary }}</template>
        <strong>{{ effect.group }} ×{{ effect.multiplier }}</strong>
      </div>
      <p v-if="!target" class="muted">选择目标精灵后，可进一步按实际可学的攻击技能反查候选。</p>
      <form v-if="sprite && effect" @submit.prevent="search(1)">
        <SearchFilters v-model="restrictions"/>
        <label><input type="checkbox" v-model="limited"/> 仅限{{ name(attack) }}系攻击技能</label>
        <button class="btn" type="submit" :disabled="loading">{{ loading?'正在反查…':'查找进攻候选' }}</button>
        <p class="muted">只计算物攻和魔攻技能的基础属性关系。排除随天气改变系别的天光，结果不预测胜负。</p>
      </form>
    </template>
  </section>
  <p v-if="searchError" class="state error">{{ searchError }}</p>
  <section class="panel counters" v-if="counters" ref="results">
    <h2>进攻候选 · {{ counters.total }} 只</h2>
    <details v-for="s in counters.items" :key="s.id">
      <summary><Portrait :slug="s.name" :name="s.display_name" :size="48"/>{{ s.display_name }}
        <b>最高 ×{{ s.best_multiplier }} · {{ s.skill_count }} 项技能 ▾</b>
      </summary>
      <div class="lab-tools">
        <RouterLink :to="'/sprites/'+s.id">进入档案</RouterLink>
        <TypeChip v-for="t in s.types" :key="t.id" :type="t"/>
        <CompareButton :id="s.id"/>
      </div>
      <p v-for="m in s.skills" :key="m.move_id">
        <RouterLink :to="{path:'/moves',query:{kw:m.name,move:m.move_id}}"><b>{{ m.name }} #{{ m.move_id }}</b></RouterLink> · {{ name(m.type_id) }}系{{ category[m.category] }}
        · ×{{ m.multiplier }} · {{ m.power==null?'条件威力':'威力 '+m.power }} · {{ m.sources.map(lesson).join('、') }}
        <small v-if="m.condition">{{ m.condition }}</small>
      </p>
    </details>
    <LabPager :page="counters.page" :size="counters.size" :total="counters.total" @page="search"/>
  </section>
  <TypeMatrix v-if="matrix?.rule && types && effect" :types="types" :cells="matrix.cells" :attack="attack" :defense="defense" @select="pick"/>
</template>
<style scoped>
.matchups b { color:#785423; font-size:14px; }
.calculator { margin:16px 0; }
.notice { border-radius:14px; padding:14px; background:linear-gradient(110deg,#f1f3ff,#fff2d5); color:#4c4a79; margin-top:14px; }
.notice strong { display:inline-block; margin-left:12px; color:#90521c; }
.btn { margin:6px 12px; }
.muted { font-size:13px; margin-top:10px; }
.counters { margin-top:16px; scroll-margin-top:90px; }
.counters h2 { margin:0 0 12px; }
summary { display:flex; align-items:center; flex-wrap:wrap; gap:10px; padding:8px; border-top:1px dashed var(--line); cursor:pointer; }
summary b { margin-left:auto; color:#685493; }
details p { font-size:14px; margin:12px 0; }
details small { display:block; color:var(--muted); }
</style>
