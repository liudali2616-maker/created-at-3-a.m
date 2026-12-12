// dev / pre / prod 地址由对应 .env.[mode] 的 VITE_API_BASE_URL 提供，缺省回退当前线上。
// 微信小程序需在公众平台把该地址加入 request 合法域名。
const env = (import.meta as any).env ?? {}
export const BASE_URL = env.VITE_API_BASE_URL || 'https://3am.liudali.icu'
export const MEMBER_TOKEN_KEY = 'gs_member_token'
export const MEMBER_KEY = 'gs_member_info'
export const READER_SETTINGS_KEY = 'gs_reader_settings'
export const PROGRESS_PREFIX = 'gs_progress_'
export const MOCK_LOGIN = true
