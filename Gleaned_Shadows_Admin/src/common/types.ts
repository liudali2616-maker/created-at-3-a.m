export interface AdminInfo {
	id: string
	username: string
	nickname: string
	role: string
}

export interface LoginResult {
	token: string
	admin: AdminInfo
}

export interface Novel {
	id: string
	title: string
	authorName: string
	coverUrl: string
	summary: string
	categoryId: string
	tags: string[]
	status: string
	wordCount: number
	chapterCount: number
	viewCount: number
	bookshelfCount: number
	latestChapterId: string | null
	latestChapterSeq: number | null
	latestChapterTitle: string | null
	publishedAt: string | null
	createdAt: string
	updatedAt: string
}

export interface Chapter {
	id: string
	novelId: string
	volumeId: string | null
	seq: number
	title: string
	wordCount: number
	createdAt: string
	updatedAt: string
}

export interface Volume {
	id: string
	novelId: string
	seq: number
	title: string
	chapterCount: number
	createdAt: string
	updatedAt: string
}

export interface ChapterDetail extends Chapter {
	content: string
}

export interface Category {
	id: string
	name: string
	sort: number
	status: number
	novelCount: number
}

export interface Member {
	id: string
	nickname: string
	avatarUrl: string
	status: number
	lastLoginAt: string | null
	createdAt: string
}

export interface PageResult<T> {
	page: number
	size: number
	total: number
	pages: number
	records: T[]
}

export interface ImportChapterPreview {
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
	chapters: ImportChapterPreview[]
}

export interface ImportConfirmResult {
	novelId: string
	chapterCount: number
	totalWords: number
	status: string
}

export interface StatsOverview {
	novelTotal: number
	publishedTotal: number
	chapterTotal: number
	viewTotal: number
	recentImports: RecentImport[]
	hotNovels: HotNovel[]
}

export interface RecentImport {
	id: string
	fileName: string
	status: string
	totalChapters: number
	createdAt: string
}

export interface HotNovel {
	id: string
	title: string
	authorName: string
	viewCount: number
	bookshelfCount: number
}
