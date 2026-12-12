export type AppEnv = 'dev' | 'pre' | 'prod'

const env = (import.meta as any).env ?? {}

// dev / pre / prod 三套后端配置，构建产物中会完整保留。
export const ENV_CONFIG: Record<AppEnv, { baseUrl: string }> = {
	dev: { baseUrl: env.VITE_API_BASE_URL_DEV || 'https://3am.liudali.icu' },
	pre: { baseUrl: env.VITE_API_BASE_URL_PRE || 'https://3am.liudali.icu' },
	prod: { baseUrl: env.VITE_API_BASE_URL_PROD || 'https://3am.liudali.icu' }
}

const APP_ENV: AppEnv =
	env.VITE_APP_ENV === 'dev' || env.VITE_APP_ENV === 'pre' ? env.VITE_APP_ENV : 'prod'

export { APP_ENV }
export const BASE_URL = ENV_CONFIG[APP_ENV].baseUrl

export const MEMBER_TOKEN_KEY = 'gs_member_token'
export const MEMBER_KEY = 'gs_member_info'
export const READER_SETTINGS_KEY = 'gs_reader_settings'
export const PROGRESS_PREFIX = 'gs_progress_'
export const MOCK_LOGIN = true
