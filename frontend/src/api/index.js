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
