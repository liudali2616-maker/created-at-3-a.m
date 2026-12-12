import { BASE_URL, MEMBER_KEY, MEMBER_TOKEN_KEY } from './config'
import { ApiError } from './api-error'
import type { MemberInfo } from './types'

interface ApiResult<T> {
	code: number
	message: string
	data: T
	traceId: string
}

export function getToken(): string {
	const token = uni.getStorageSync(MEMBER_TOKEN_KEY)
	return typeof token === 'string' ? token : ''
}

export function getMember(): MemberInfo | null {
	const member = uni.getStorageSync(MEMBER_KEY)
	return member == null ? null : member as MemberInfo
}

export function saveAuth(token: string, member: MemberInfo) {
	uni.setStorageSync(MEMBER_TOKEN_KEY, token)
	uni.setStorageSync(MEMBER_KEY, member)
}

/**
 * 刷新本地缓存的成员资料（昵称、头像等）。
 */
export function saveMember(member: MemberInfo) {
	uni.setStorageSync(MEMBER_KEY, member)
}

export function clearAuth() {
	uni.removeStorageSync(MEMBER_TOKEN_KEY)
	uni.removeStorageSync(MEMBER_KEY)
}

let unauthorizedHandler: (() => void) | null = null

/**
 * 注册登录失效回调：请求层遇到 401 时同步内存中的登录态，避免各页面状态不一致。
 */
export function setUnauthorizedHandler(handler: () => void) {
	unauthorizedHandler = handler
}

export function isLoggedIn(): boolean {
	return getToken().length > 0
}

export function request<T>(method: string, path: string, data: any = null): Promise<T> {
	return new Promise<T>((resolve, reject) => {
		const header: any = {
			'Content-Type': 'application/json'
		}
		const token = getToken()
		if (token.length > 0) {
			header['Authorization'] = 'Bearer ' + token
		}
		uni.request({
			url: BASE_URL + path,
			method: method as any,
			header: header,
			data: data,
			success: (res: any) => {
				if (res.statusCode === 401) {
					clearAuth()
					if (unauthorizedHandler != null) {
						unauthorizedHandler()
					}
					reject(new ApiError('登录已过期，请重新登录', 401, null))
					return
				}
				const body = res.data as ApiResult<T>
				if (body != null && body.code === 0) {
					resolve(body.data)
					return
				}
				const message = body == null ? '请求失败' : body.message
				const code = body == null ? res.statusCode : body.code
				reject(new ApiError(message, code, body == null ? null : body.data))
			},
			fail: (err: any) => {
				reject(new ApiError(err.errMsg == null ? '网络错误' : err.errMsg, -1, null))
			}
		})
	})
}
