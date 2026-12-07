import { isLoggedIn, request } from '../common/api'
import { saveProgress } from '../common/storage'
import type { ReadingProgress } from '../common/types'

let pending: ReadingProgress | null = null
let timer: any = null

/**
 * 记录阅读进度：游客只写本地；登录用户 3 秒节流上报。
 */
export function recordProgress(progress: ReadingProgress) {
	saveProgress(progress)
	if (!isLoggedIn()) {
		return
	}
	pending = progress
	if (timer != null) {
		return
	}
	timer = setTimeout(flush, 3000)
}

/**
 * 退出阅读器时立即上报一次（如果已登录）。
 */
export function flushProgress() {
	flush()
}

function flush() {
	if (timer != null) {
		clearTimeout(timer)
		timer = null
	}
	const target = pending
	pending = null
	if (target == null || !isLoggedIn()) {
		return
	}
	request<any>('POST', '/api/v1/bookshelf/progress', {
		novelId: target.novelId,
		chapterId: target.chapterId
	}).catch(() => {
		// 进度上报失败不打扰阅读
	})
}
