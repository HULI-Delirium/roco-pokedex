import axios from 'axios'

export const http = axios.create({ baseURL: '/', timeout: 15000 })

http.interceptors.response.use(
  (resp) => resp.data,
  (err) => {
    const body = err.response?.data
    const e = new Error(body?.message || err.message || '请求失败')
    e.code = body?.code
    e.detail = body?.detail
    e.status = err.response?.status
    return Promise.reject(e)
  },
)

export const getTypes = () => http.get('/api/meta/types')
export const listSprites = (params) => http.get('/api/sprites', { params })
export const getSprite = (id) => http.get(`/api/sprites/${id}`)
export const listMoves = (params) => http.get('/api/moves', { params })
export const getLearners = (id) => http.get(`/api/moves/${id}/learners`)
export const solveEgg = (payload) => http.post('/api/egg/solve', payload)
export const findEggCandidates = (payload) => http.post('/api/egg/candidates', payload)

export const compareSprites = ids => http.get('/api/analysis/compare', { params: { ids }, paramsSerializer: { indexes: null } })

export const getRankings = params => http.get('/api/analysis/rankings', { params })

export const getTree = id => http.get(`/api/sprites/${id}/evolution-tree`)
export const getPath = params => http.get('/api/evolution/path', { params })

export const searchCombination = body => http.post('/api/moves/search-combination', body)

export const getSnapshot = () => http.get('/api/types/snapshot')
export const getMatrix = () => http.get('/api/types/matrix')
export const effectiveness = params => http.get('/api/types/effectiveness', { params })
export const getMatchups = id => http.get(`/api/sprites/${id}/matchups`)
export const getCounters = payload => http.post('/api/analysis/counters', payload)
