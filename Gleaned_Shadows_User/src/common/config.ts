export type AppEnv = 'dev' | 'pre' | 'prod'

declare const wx: any
const env = (import.meta as any).env ?? {}

// dev / pre / prod 三套后端配置，构建产物中会完整保留。
export const ENV_CONFIG: Record<AppEnv, { baseUrl: string }> = {
	dev: { baseUrl: env.VITE_API_BASE_URL_DEV || 'https://3am.liudali.icu' },
	pre: { baseUrl: env.VITE_API_BASE_URL_PRE || 'https://3am.liudali.icu' },
	prod: { baseUrl: env.VITE_API_BASE_URL_PROD || 'https://3am.liudali.icu' }
}

function resolveAppEnv(): AppEnv {
	let version: string | undefined

	// #ifdef MP-WEIXIN
	// develop=开发版，trial=体验版，release=正式版
	try {
		version = wx.getAccountInfoSync?.()?.miniProgram?.envVersion
	} catch (e) {
		version = undefined
	}
	// #endif

	if (version === 'trial') return 'pre'
	if (version === 'release') return 'prod'
	if (version === 'develop') return 'dev'

	// #ifndef MP-WEIXIN
	const mode = env.VITE_APP_ENV
	if (mode === 'dev' || mode === 'pre') return mode
	// #endif

	return 'prod'
}

const APP_ENV: AppEnv = resolveAppEnv()

export { APP_ENV }
export const BASE_URL = ENV_CONFIG[APP_ENV].baseUrl

/**
 * 后端返回的相对地址（如 /api/v1/covers/x.jpg）补全为完整地址，绝对地址原样返回。
 */
export function resolveAssetUrl(url: string): string {
	if (url == null || url.length === 0) {
		return ''
	}
	return url.charAt(0) === '/' ? BASE_URL + url : url
}

export const MEMBER_TOKEN_KEY = 'gs_member_token'
export const MEMBER_KEY = 'gs_member_info'
export const READER_SETTINGS_KEY = 'gs_reader_settings'
export const PROGRESS_PREFIX = 'gs_progress_'
export const MOCK_LOGIN = true
