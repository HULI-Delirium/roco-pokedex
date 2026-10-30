import { createRouter, createWebHistory } from 'vue-router'

import SpriteList from './views/SpriteList.vue'
import SpriteDetail from './views/SpriteDetail.vue'
import EggSolve from './views/EggSolve.vue'
import MoveSearch from './views/MoveSearch.vue'

export default createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'sprites', component: SpriteList },
    { path: '/sprites/:id(\\d+)', name: 'sprite', component: SpriteDetail, props: true },
    { path: '/egg', name: 'egg', component: EggSolve },
    { path: '/moves', name: 'moves', component: MoveSearch },
  ],
  scrollBehavior: () => ({ top: 0 }),
})
