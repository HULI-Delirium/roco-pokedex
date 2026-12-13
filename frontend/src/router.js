import { createRouter, createWebHistory } from 'vue-router'

import { remember_card, forget_card } from './catalogue'
import SpriteList from './views/SpriteList.vue'
import SpriteDetail from './views/SpriteDetail.vue'
import EggSolve from './views/EggSolve.vue'
import MoveSearch from './views/MoveSearch.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'sprites', component: SpriteList },
    { path: '/sprites/:id(\\d+)', name: 'sprite', component: SpriteDetail, props: true },
    { path: '/egg', name: 'egg', component: EggSolve },
    { path: '/moves', name: 'moves', component: MoveSearch },
    { path: '/research', name: 'research', component: () => import('./views/Research.vue') },
  ],
  scrollBehavior(to, from) {
    if (to.path === from.path) return false
    return { top: 0 }
  },
})

router.afterEach((to, from, failure) => {
  if (failure) return
  if (from.name === 'sprites' && to.name === 'sprite') remember_card(to, from)
  else if (from.name !== 'sprite' || !['sprite', 'sprites'].includes(to.name)) forget_card()
})

export default router
