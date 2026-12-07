// 开发环境直连本机后端（9200）；生产构建走同源 Nginx 反代（空 BASE_URL）。
// 微信小程序构建时请将 BASE_URL 改为已配置的合法域名。
const env = (import.meta as any).env ?? {}
export const BASE_URL = env.DEV ? 'http://localhost:9200' : ''
export const MEMBER_TOKEN_KEY = 'gs_member_token'
export const MEMBER_KEY = 'gs_member_info'
export const READER_SETTINGS_KEY = 'gs_reader_settings'
export const PROGRESS_PREFIX = 'gs_progress_'
export const MOCK_LOGIN = true
