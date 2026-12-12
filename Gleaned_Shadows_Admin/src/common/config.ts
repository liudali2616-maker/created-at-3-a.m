// dev / pre / prod 地址由对应 .env.[mode] 的 VITE_API_BASE_URL 提供，缺省回退当前线上。
const env = (import.meta as any).env ?? {}
export const BASE_URL = env.VITE_API_BASE_URL || 'https://3am.liudali.icu'

export const TOKEN_KEY = 'gs_admin_token'
export const ADMIN_KEY = 'gs_admin_info'
