import { BASE_URL } from './config'
import { getToken, request } from './api'
import { ApiError } from './api-error'
import type { Category, Chapter, ChapterDetail, Novel, PageResult, Volume } from './types'

export interface NovelForm {
	title: string
	authorName: string
	coverUrl: string
	summary: string
	categoryId: string | null
	tags: string[]
}

export interface ChapterForm {
	title: string
	content: string
	// 0 表示移出卷（未分卷），null 表示不修改归属
	volumeId: string | number | null
}

export interface ImportPreviewChapter {
	tempId: string
	title: string
	wordCount: number
	preview: string
}

export interface ImportPreview {
	fileKey: string
	fileName: string
	fileSize: number
	encoding: string
	totalChars: number
	chapterCount: number
	averageChapterChars: number
	warnings: string[]
	chapters: ImportPreviewChapter[]
}

export interface ImportConfirmBody {
	fileKey: string
	novelId: null
	title: string
	authorName: string
	coverUrl: string
	summary: string
	categoryId: string | null
	tags: string[]
	publish: boolean
}

export function listMyNovels(page: number, size: number, keyword: string, status: string): Promise<PageResult<Novel>> {
	let url = '/api/v1/creator/novels?page=' + page + '&size=' + size
	if (keyword.length > 0) {
		url += '&keyword=' + encodeURIComponent(keyword)
	}
	if (status.length > 0) {
		url += '&status=' + status
	}
	return request<PageResult<Novel>>('GET', url)
}

export function getMyNovel(id: string): Promise<Novel> {
	return request<Novel>('GET', '/api/v1/creator/novels/' + id)
}

export function createMyNovel(form: NovelForm): Promise<Novel> {
	return request<Novel>('POST', '/api/v1/creator/novels', form)
}

export function updateMyNovel(id: string, form: NovelForm): Promise<Novel> {
	return request<Novel>('PUT', '/api/v1/creator/novels/' + id, form)
}

export function deleteMyNovel(id: string): Promise<void> {
	return request<void>('DELETE', '/api/v1/creator/novels/' + id)
}

export function publishMyNovel(id: string): Promise<Novel> {
	return request<Novel>('POST', '/api/v1/creator/novels/' + id + '/publish')
}

export function offlineMyNovel(id: string): Promise<Novel> {
	return request<Novel>('POST', '/api/v1/creator/novels/' + id + '/offline')
}

export function listMyChapters(novelId: string): Promise<Chapter[]> {
	return request<Chapter[]>('GET', '/api/v1/creator/novels/' + novelId + '/chapters')
}

export function getMyChapter(novelId: string, chapterId: string): Promise<ChapterDetail> {
	return request<ChapterDetail>('GET', '/api/v1/creator/novels/' + novelId + '/chapters/' + chapterId)
}

export function createMyChapter(novelId: string, form: ChapterForm): Promise<ChapterDetail> {
	return request<ChapterDetail>('POST', '/api/v1/creator/novels/' + novelId + '/chapters', form)
}

export function updateMyChapter(novelId: string, chapterId: string, form: ChapterForm): Promise<ChapterDetail> {
	return request<ChapterDetail>('PUT', '/api/v1/creator/novels/' + novelId + '/chapters/' + chapterId, form)
}

export function deleteMyChapter(novelId: string, chapterId: string): Promise<void> {
	return request<void>('DELETE', '/api/v1/creator/novels/' + novelId + '/chapters/' + chapterId)
}

export function reorderMyChapters(novelId: string, ids: string[]): Promise<void> {
	return request<void>('PUT', '/api/v1/creator/novels/' + novelId + '/chapters/order', { ids })
}

export function moveMyChapter(novelId: string, chapterId: string, direction: string): Promise<void> {
	return request<void>('POST', '/api/v1/creator/novels/' + novelId + '/chapters/' + chapterId + '/move', { direction })
}

export function listMyVolumes(novelId: string): Promise<Volume[]> {
	return request<Volume[]>('GET', '/api/v1/creator/novels/' + novelId + '/volumes')
}

export function createMyVolume(novelId: string, title: string): Promise<Volume> {
	return request<Volume>('POST', '/api/v1/creator/novels/' + novelId + '/volumes', { title })
}

export function renameMyVolume(novelId: string, volumeId: string, title: string): Promise<Volume> {
	return request<Volume>('PUT', '/api/v1/creator/novels/' + novelId + '/volumes/' + volumeId, { title })
}

export function deleteMyVolume(novelId: string, volumeId: string): Promise<void> {
	return request<void>('DELETE', '/api/v1/creator/novels/' + novelId + '/volumes/' + volumeId)
}

export function listCategories(): Promise<Category[]> {
	return request<Category[]>('GET', '/api/v1/categories')
}

/**
 * 上传 TXT / Markdown 做导入预览，成功后拿到 fileKey 与章节清单。
 */
export function uploadForPreview(filePath: string): Promise<ImportPreview> {
	return new Promise<ImportPreview>((resolve, reject) => {
		uni.uploadFile({
			url: BASE_URL + '/api/v1/creator/novels/import/preview',
			filePath: filePath,
			name: 'file',
			header: {
				'Authorization': 'Bearer ' + getToken()
			},
			success: (res: any) => {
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
					resolve(body.data as ImportPreview)
					return
				}
				reject(new ApiError(body == null ? '上传失败' : body.message, body == null ? res.statusCode : body.code, null))
			},
			fail: (err: any) => {
				reject(new ApiError(err.errMsg == null ? '上传失败' : err.errMsg, -1, null))
			}
		})
	})
}

export function confirmImport(body: ImportConfirmBody): Promise<{ novelId: string; chapterCount: number; totalWords: number }> {
	return request('POST', '/api/v1/creator/novels/import/confirm', body)
}

/**
 * 上传封面图，返回相对地址（如 /api/v1/covers/xxx.jpg），展示时用 resolveAssetUrl 补全。
 */
export function uploadCover(filePath: string): Promise<string> {
	return new Promise<string>((resolve, reject) => {
		uni.uploadFile({
			url: BASE_URL + '/api/v1/creator/covers',
			filePath: filePath,
			name: 'file',
			header: {
				'Authorization': 'Bearer ' + getToken()
			},
			success: (res: any) => {
				let body: any = res.data
				if (typeof body === 'string') {
					try {
						body = JSON.parse(body)
					} catch (e) {
						reject(new ApiError('上传响应解析失败', -1, null))
						return
					}
				}
				if (body != null && body.code === 0 && body.data != null) {
					resolve(body.data.url as string)
					return
				}
				reject(new ApiError(body == null ? '封面上传失败' : body.message, body == null ? res.statusCode : body.code, null))
			},
			fail: (err: any) => {
				reject(new ApiError(err.errMsg == null ? '封面上传失败' : err.errMsg, -1, null))
			}
		})
	})
}

export function statusText(status: string): string {
	if (status === 'PUBLISHED') {
		return '已发布'
	}
	if (status === 'OFFLINE') {
		return '已下线'
	}
	return '草稿'
}

export function statusClass(status: string): string {
	if (status === 'PUBLISHED') {
		return 'cr-badge cr-badge-green'
	}
	if (status === 'OFFLINE') {
		return 'cr-badge cr-badge-gray'
	}
	return 'cr-badge cr-badge-gold'
}
