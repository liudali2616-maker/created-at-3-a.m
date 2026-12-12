import { ADMIN_KEY, BASE_URL, TOKEN_KEY } from './config'
import { ApiError } from './api-error'
import type { AdminInfo } from './types'

interface ApiResult<T> {
	code: number
	message: string
	data: T
	traceId: string
}

export function getToken(): string {
	const token = uni.getStorageSync(TOKEN_KEY)
	return typeof token === 'string' ? token : ''
}

export function saveAuth(token: string, admin: AdminInfo) {
	uni.setStorageSync(TOKEN_KEY, token)
	uni.setStorageSync(ADMIN_KEY, admin)
}

export function getAdmin(): AdminInfo | null {
	const admin = uni.getStorageSync(ADMIN_KEY)
	return admin == null ? null : admin as AdminInfo
}

export function clearAuth() {
	uni.removeStorageSync(TOKEN_KEY)
	uni.removeStorageSync(ADMIN_KEY)
}

export function requireLogin(): boolean {
	if (getToken().length === 0) {
		uni.redirectTo({ url: '/pages/login/login' })
		return false
	}
	return true
}

export function logout() {
	clearAuth()
	uni.redirectTo({ url: '/pages/login/login' })
}

function authHeader(): any {
	const header: any = {
		'Content-Type': 'application/json'
	}
	const token = getToken()
	if (token.length > 0) {
		header['Authorization'] = 'Bearer ' + token
	}
	return header
}

function handleUnauthorized() {
	clearAuth()
	uni.redirectTo({ url: '/pages/login/login' })
}

export function request<T>(method: string, path: string, data: any = null): Promise<T> {
	return new Promise<T>((resolve, reject) => {
		uni.request({
			url: BASE_URL + path,
			method: method as any,
			header: authHeader(),
			data: data,
			success: (res: any) => {
				if (res.statusCode === 401) {
					handleUnauthorized()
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

export function upload<T>(path: string, filePath: string): Promise<T> {
	return new Promise<T>((resolve, reject) => {
		uni.uploadFile({
			url: BASE_URL + path,
			filePath: filePath,
			name: 'file',
			header: {
				'Authorization': 'Bearer ' + getToken()
			},
			success: (res: any) => {
				if (res.statusCode === 401) {
					handleUnauthorized()
					reject(new ApiError('登录已过期，请重新登录', 401, null))
					return
				}
				let body: any = res.data
				if (typeof body === 'string') {
					try {
						body = JSON.parse(body)
					} catch (e) {
						reject(new ApiError('上传响应解析失败', -1, null))
						return
					}
				}
				if (body != null && body.code === 0) {
					resolve(body.data as T)
					return
				}
				const message = body == null ? '上传失败' : body.message
				const code = body == null ? res.statusCode : body.code
				reject(new ApiError(message, code, body == null ? null : body.data))
			},
			fail: (err: any) => {
				reject(new ApiError(err.errMsg == null ? '上传失败' : err.errMsg, -1, null))
			}
		})
	})
}
