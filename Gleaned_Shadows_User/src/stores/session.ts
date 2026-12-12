import { reactive } from 'vue'
import {
	clearAuth,
	getMember,
	getToken,
	request,
	saveAuth,
	saveMember,
	setUnauthorizedHandler
} from '../common/api'
import type { LoginResult, MemberInfo } from '../common/types'

export const session = reactive({
	token: getToken(),
	member: getMember() as MemberInfo | null
})

// 任何接口返回 401 时同步清空内存登录态，保证「我的」「书架」等页面一致
setUnauthorizedHandler(() => {
	session.token = ''
	session.member = null
})

export function isLoggedIn(): boolean {
	return session.token.length > 0
}

/**
 * 拉取最新成员资料并回写登录态；返回是否仍处于登录状态。
 * token 失效时请求层会触发登出，调用方据此提示用户。
 */
export async function refreshProfile(): Promise<boolean> {
	if (session.token.length === 0) {
		return false
	}
	try {
		const member = await request<MemberInfo>('GET', '/api/v1/auth/me')
		session.member = member
		saveMember(member)
	} catch (error) {
		// 401 已在请求层清空登录态，其他错误保持原状
	}
	return session.token.length > 0
}

export async function wechatLogin(code: string): Promise<void> {
	const result = await request<LoginResult>('POST', '/api/v1/auth/wechat/login', { code })
	saveAuth(result.token, result.member)
	session.token = result.token
	session.member = result.member
	await mergeLocalProgress()
}

/**
 * 登录后把游客阶段的本地进度合并到云端（同一本书以本地为准上报一次）。
 */
async function mergeLocalProgress() {
	const info = uni.getStorageInfoSync()
	const keys = info.keys == null ? [] : info.keys
	const progressKeys = keys.filter((key: string) => key.indexOf('gs_progress_') === 0)
	for (const key of progressKeys) {
		const progress: any = uni.getStorageSync(key)
		if (progress == null || typeof progress !== 'object') {
			continue
		}
		if (typeof progress.novelId !== 'string' || typeof progress.chapterId !== 'string') {
			continue
		}
		try {
			await request<any>('POST', '/api/v1/bookshelf/progress', {
				novelId: progress.novelId,
				chapterId: progress.chapterId
			})
		} catch (error) {
			// 单本失败不影响登录
		}
	}
}

export function logout() {
	clearAuth()
	session.token = ''
	session.member = null
}
