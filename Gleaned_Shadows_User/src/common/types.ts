export interface MemberInfo {
	id: string
	nickname: string
	avatarUrl: string
}

export interface LoginResult {
	token: string
	member: MemberInfo
}

export interface Category {
	id: string
	name: string
	sort: number
	status: number
	novelCount: number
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

export interface PageResult<T> {
	page: number
	size: number
	total: number
	pages: number
	records: T[]
}

export interface HomeData {
	categories: Category[]
	featured: Novel[]
	latest: Novel[]
	hot: Novel[]
}

export interface ReaderSettings {
	fontSize: number
	theme: string
	quality: number
	// scroll 上下滚动；page 左右翻页
	mode: string
}

export interface ReadingProgress {
	novelId: string
	chapterId: string
	chapterSeq: number
	chapterTitle: string
	updatedAt: number
}
