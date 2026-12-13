// 仅决定插画，不改变主属性、属性顺序或筛选规则。
const by_type = {
  1: 'grass', 2: 'grass', 11: 'grass',
  4: 'water', 7: 'water',
  3: 'rock', 6: 'rock', 12: 'rock',
  8: 'wind', 9: 'wind', 13: 'wind',
  10: 'moon', 15: 'moon', 16: 'moon',
  5: 'crystal', 14: 'crystal', 17: 'crystal', 18: 'crystal',
}

export const habitat = id => by_type[id] || 'grass'
