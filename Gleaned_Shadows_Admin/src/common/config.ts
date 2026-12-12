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

export const TOKEN_KEY = 'gs_admin_token'
export const ADMIN_KEY = 'gs_admin_info'
