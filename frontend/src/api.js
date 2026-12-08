import axios from 'axios'

const api = axios.create({ baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1' })
export const setToken = token => token ? localStorage.setItem('kahvecell_access_token', token) : localStorage.removeItem('kahvecell_access_token')
api.interceptors.request.use(config => { const token = localStorage.getItem('kahvecell_access_token'); if (token) config.headers.Authorization = `Bearer ${token}`; return config })
export default api
