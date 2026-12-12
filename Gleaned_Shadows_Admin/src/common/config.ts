export type AppEnv = 'dev' | 'pre' | 'prod'

// dev / pre / prod 三套后端配置，构建产物中会完整保留。
export const ENV_CONFIG: Record<AppEnv, { baseUrl: string }> = {
	dev: { baseUrl: 'https://3am.liudali.icu' },
	pre: { baseUrl: 'https://3am.liudali.icu' },
	prod: { baseUrl: 'https://3am.liudali.icu' }
}

const env = (import.meta as any).env ?? {}
const APP_ENV: AppEnv =
	env.VITE_APP_ENV === 'dev' || env.VITE_APP_ENV === 'pre' ? env.VITE_APP_ENV : 'prod'

export { APP_ENV }
export const BASE_URL = ENV_CONFIG[APP_ENV].baseUrl

export const TOKEN_KEY = 'gs_admin_token'
export const ADMIN_KEY = 'gs_admin_info'
