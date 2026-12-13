// 只保存当前图鉴与档案之间的临时位置，筛选条件和页码保存在 URL。
let bookmark

export function remember_card(to, from) {
  const card = document.getElementById('card-' + to.params.id)
  if (!card) return
  bookmark = {
    path: from.fullPath, card: card.id, top: window.scrollY,
    rect: card.getBoundingClientRect(),
  }
}

export function catalogue_path() {
  return bookmark?.path || '/'
}

export function forget_card() {
  bookmark = undefined
}

export function restore_card(path) {
  const saved = bookmark
  forget_card()
  if (saved?.path !== path) return
  const card = document.getElementById(saved.card)
  if (!card) {
    document.querySelector('.results-heading')?.scrollIntoView()
    return
  }
  window.scrollTo(0, saved.top)
  card.focus({ preventScroll: true })
  const rect = card.getBoundingClientRect()
  if (rect.bottom < 80 || rect.top >= window.innerHeight) card.scrollIntoView({ block: 'center' })
  card.classList.add('rediscovered')
}

export function unfold_profile(profile) {
  const start = bookmark?.rect
  if (!start || !profile || matchMedia('(prefers-reduced-motion: reduce)').matches) return
  bookmark.rect = null
  // 仅展开金边，文字、立绘和表格始终按原比例呈现。
  const end = profile.getBoundingClientRect()
  const frame = document.createElement('div')
  frame.className = 'unfold'
  profile.append(frame)
  const motion = frame.animate([
    { transform: `translate(${start.x - end.x}px, ${start.y - end.y}px) scale(${start.width / end.width}, ${start.height / end.height})` },
    { transform: 'none', opacity: 1, offset: .78 },
    { transform: 'none', opacity: 0 },
  ], { duration: 280, easing: 'cubic-bezier(.18,.7,.28,1)' })
  motion.onfinish = motion.oncancel = () => frame.remove()
}
