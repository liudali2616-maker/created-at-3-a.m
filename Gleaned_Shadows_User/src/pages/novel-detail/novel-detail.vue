<template>
	<view class="gs-page detail-page" :style="[PAGE_TOP_STYLE, themeStyle]">
		<view class="ambient-bg"></view>
		<view class="gs-shell detail-shell">
			<view class="top-bar">
				<view class="back" @click="back">
					<text class="back-icon">‹</text>
				</view>
				<text class="top-title">作品详情</text>
				<view class="back"></view>
			</view>

			<view v-if="loading" class="gs-mt16">
				<gs-skeleton :count="2"></gs-skeleton>
			</view>

			<view v-else-if="errorText.length > 0" class="gs-empty">
				<text class="gs-empty-title">作品走丢了</text>
				<text class="gs-empty-text">{{ errorText }}</text>
				<view class="gs-btn gs-btn-sm gs-mt16" @click="load">
					<text class="retry-text">重试</text>
				</view>
			</view>

			<template v-else-if="novel != null">
				<view class="hero">
					<gs-book-cover :title="novel.title" :author="novel.authorName" :cover-url="novel.coverUrl" size="lg"></gs-book-cover>
					<view class="hero-info">
						<text class="novel-title gs-serif">{{ novel.title }}</text>
						<text class="novel-author">{{ novel.authorName }}</text>
						<view class="tag-row">
							<view class="tag">
								<text class="tag-text">{{ categoryName }}</text>
							</view>
							<view v-for="tag in novel.tags" :key="tag" class="tag tag-ghost">
								<text class="tag-text tag-ghost-text">{{ tag }}</text>
							</view>
						</view>
					</view>
				</view>

				<view class="stats-strip">
					<view class="stat-cell">
						<text class="stat-val">{{ formatWords(novel.wordCount) }}</text>
						<text class="stat-lbl">总字数</text>
					</view>
					<view class="stat-sep"></view>
					<view class="stat-cell">
						<text class="stat-val">{{ novel.chapterCount }} 章</text>
						<text class="stat-lbl">已更新</text>
					</view>
					<view class="stat-sep"></view>
					<view class="stat-cell">
						<text class="stat-val">{{ formatNumber(novel.viewCount) }}</text>
						<text class="stat-lbl">人阅读</text>
					</view>
				</view>

				<view class="section">
					<text class="gs-section-title gs-serif">简介</text>
					<view class="summary-card">
						<text class="summary-text">{{ novel.summary.length > 0 ? novel.summary : '作者还没有写下简介，翻开正文看看吧。' }}</text>
					</view>
				</view>

				<view class="section">
					<view class="section-head">
						<text class="gs-section-title gs-serif">目录</text>
						<text class="section-more">共 {{ chapters.length }} 章</text>
					</view>
					<view v-if="chapters.length === 0" class="empty-tip">
						<text class="empty-tip-text">暂无章节</text>
					</view>
					<view v-else-if="hasVolumes" class="volume-list">
						<view v-for="group in catalogGroups" :key="group.key" class="volume-block">
							<view class="volume-head" @click="toggleVolume(group.key)">
								<text class="volume-seq">{{ group.volume == null ? '·' : '卷 ' + group.volume.seq }}</text>
								<text class="volume-title">{{ group.volume == null ? '未分卷' : group.volume.title }}</text>
								<text class="volume-count">{{ group.chapters.length }} 章</text>
								<text class="volume-arrow">{{ isExpanded(group.key) ? '收起' : '展开' }}</text>
							</view>
							<view v-if="isExpanded(group.key)" class="chapter-list volume-chapters">
								<view v-for="chapter in group.chapters" :key="chapter.id" class="chapter-row" @click="openChapter(chapter)">
									<text class="chapter-seq">{{ chapter.seq }}</text>
									<text class="chapter-title">{{ chapter.title }}</text>
									<text class="chapter-words">{{ chapter.wordCount }} 字</text>
								</view>
							</view>
						</view>
					</view>
					<view v-else class="chapter-list">
						<view v-for="chapter in visibleChapters" :key="chapter.id" class="chapter-row" @click="openChapter(chapter)">
							<text class="chapter-seq">{{ chapter.seq }}</text>
							<text class="chapter-title">{{ chapter.title }}</text>
							<text class="chapter-words">{{ chapter.wordCount }} 字</text>
						</view>
						<view v-if="chapters.length > 6" class="chapter-more" @click="showAll = !showAll">
							<text class="chapter-more-text">{{ showAll ? '收起目录' : '展开全部 ' + chapters.length + ' 章' }}</text>
						</view>
					</view>
				</view>

				<view v-if="recommendations.length > 0" class="section">
					<text class="gs-section-title gs-serif">相似推荐</text>
					<view class="reco-list">
						<view v-for="item in recommendations" :key="item.id" class="reco-row" @click="openNovel(item)">
							<gs-book-cover :title="item.title" :author="item.authorName" :cover-url="item.coverUrl" size="sm"></gs-book-cover>
							<view class="reco-info">
								<text class="reco-title">{{ item.title }}</text>
								<text class="reco-author">{{ item.authorName }}</text>
								<text class="reco-summary">{{ item.summary }}</text>
							</view>
						</view>
					</view>
				</view>
			</template>
		</view>

		<view v-if="novel != null" class="sticky-bar" :style="themeStyle">
			<view class="sticky-inner">
				<view :class="inShelf ? 'shelf-btn shelf-btn-active' : 'shelf-btn'" @click="addToShelf">
					<text :class="inShelf ? 'shelf-btn-text shelf-btn-text-active' : 'shelf-btn-text'">{{ inShelf ? '已在书架' : '+ 加入书架' }}</text>
				</view>
				<view class="read-btn" @click="read">
					<text class="read-btn-text">{{ progress == null ? '开始阅读' : '续读 第 ' + progress.chapterSeq + ' 章' }}</text>
				</view>
			</view>
		</view>

		<gs-login-sheet :visible="loginVisible" @close="loginVisible = false" @success="onLoginSuccess"></gs-login-sheet>
	</view>
</template>

<script setup lang="ts">
	import { computed, ref } from 'vue'
	import { onLoad } from '@dcloudio/uni-app'
	import gsBookCover from '../../components/gs-book-cover/gs-book-cover.vue'
	import gsLoginSheet from '../../components/gs-login-sheet/gs-login-sheet.vue'
	import gsSkeleton from '../../components/gs-skeleton/gs-skeleton.vue'
	import { isLoggedIn, request } from '../../common/api'
	import { formatNumber, formatWords } from '../../common/format'
	import { loadProgress } from '../../common/storage'
	import { PAGE_TOP_STYLE } from '../../common/layout'
	import { themeStyle } from '../../stores/theme'
	import type { Category, Chapter, Novel, PageResult, ReadingProgress, Volume } from '../../common/types'

	interface CatalogGroup {
		key: string
		volume: Volume | null
		chapters: Chapter[]
	}

	const novelId = ref('')
	const novel = ref<Novel | null>(null)
	const chapters = ref<Chapter[]>([])
	const volumes = ref<Volume[]>([])
	const categories = ref<Category[]>([])
	const recommendations = ref<Novel[]>([])
	const progress = ref<ReadingProgress | null>(null)
	const loading = ref(true)
	const errorText = ref('')
	const loginVisible = ref(false)
	const showAll = ref(false)
	const inShelf = ref(false)
	const expandedVolumes = ref<Record<string, boolean>>({})

	const hasVolumes = computed(() => volumes.value.length > 0)

	const catalogGroups = computed<CatalogGroup[]>(() => {
		if (volumes.value.length === 0) {
			return [{ key: 'all', volume: null, chapters: chapters.value }]
		}
		const groups: CatalogGroup[] = volumes.value.map((volume) => ({
			key: volume.id,
			volume: volume,
			chapters: chapters.value.filter((chapter) => chapter.volumeId === volume.id)
		}))
		const loose = chapters.value.filter((chapter) => chapter.volumeId == null)
		if (loose.length > 0) {
			groups.push({ key: 'loose', volume: null, chapters: loose })
		}
		return groups
	})

	function isExpanded(key: string): boolean {
		return expandedVolumes.value[key] === true
	}

	function toggleVolume(key: string) {
		expandedVolumes.value[key] = !isExpanded(key)
	}

	const categoryName = computed(() => {
		if (novel.value == null) {
			return '未分类'
		}
		const found = categories.value.find((item: Category) => item.id === novel.value!.categoryId)
		return found == null ? '未分类' : found.name
	})

	const visibleChapters = computed(() => {
		return showAll.value ? chapters.value : chapters.value.slice(0, 6)
	})

	onLoad((options: any) => {
		novelId.value = options == null || options.id == null ? '' : String(options.id)
		if (novelId.value.length === 0) {
			errorText.value = '缺少作品参数'
			loading.value = false
			return
		}
		progress.value = loadProgress(novelId.value)
		syncShelfStatus()
		load()
	})

	function load() {
		loading.value = true
		errorText.value = ''
		request<Novel>('GET', '/api/v1/novels/' + novelId.value)
			.then((data) => {
				novel.value = data
				return request<Chapter[]>('GET', '/api/v1/novels/' + novelId.value + '/chapters')
			})
			.then((list) => {
				chapters.value = list
				return request<Volume[]>('GET', '/api/v1/novels/' + novelId.value + '/volumes')
					.catch(() => [] as Volume[])
			})
			.then((list) => {
				volumes.value = list
				const expanded: Record<string, boolean> = {}
				if (list.length > 0) {
					expanded[list[0].id] = true
				}
				expandedVolumes.value = expanded
			})
			.catch((error: any) => {
				errorText.value = error.message
			})
			.finally(() => {
				loading.value = false
			})
		request<Category[]>('GET', '/api/v1/categories')
			.then((list) => {
				categories.value = list
			})
			.catch(() => {
			})
		request<PageResult<Novel>>('GET', '/api/v1/novels?page=1&size=5&sort=hot')
			.then((result) => {
				recommendations.value = result.records.filter((item: Novel) => item.id !== novelId.value).slice(0, 3)
			})
			.catch(() => {
			})
	}

	function read() {
		if (chapters.value.length === 0) {
			uni.showToast({ title: '暂无章节', icon: 'none' })
			return
		}
		const target = progress.value != null ? progress.value.chapterId : chapters.value[0].id
		openReader(target)
	}

	function openChapter(chapter: Chapter) {
		openReader(chapter.id)
	}

	function openReader(chapterId: string) {
		uni.navigateTo({ url: '/pages/reader/reader?novelId=' + novelId.value + '&chapterId=' + chapterId })
	}

	function syncShelfStatus() {
		if (!isLoggedIn()) {
			inShelf.value = false
			return
		}
		request<any>('GET', '/api/v1/bookshelf/' + novelId.value + '/status')
			.then((data) => {
				inShelf.value = data.inShelf === true
			})
			.catch(() => {
			})
	}

	function addToShelf() {
		if (!isLoggedIn()) {
			loginVisible.value = true
			return
		}
		if (inShelf.value) {
			request<any>('DELETE', '/api/v1/bookshelf/' + novelId.value)
				.then(() => {
					inShelf.value = false
					uni.showToast({ title: '已移出书架', icon: 'none' })
				})
				.catch((error: any) => {
					uni.showToast({ title: error.message, icon: 'none' })
				})
			return
		}
		request<any>('POST', '/api/v1/bookshelf/' + novelId.value)
			.then(() => {
				inShelf.value = true
				uni.showToast({ title: '已加入书架', icon: 'success' })
			})
			.catch((error: any) => {
				uni.showToast({ title: error.message, icon: 'none' })
			})
	}

	function onLoginSuccess() {
		loginVisible.value = false
		syncShelfStatus()
		addToShelf()
	}

	function openNovel(item: Novel) {
		uni.navigateTo({ url: '/pages/novel-detail/novel-detail?id=' + item.id })
	}

	function back() {
		const pages = getCurrentPages()
		if (pages.length > 1) {
			uni.navigateBack()
		} else {
			uni.switchTab({ url: '/pages/home/home' })
		}
	}
</script>

<style>
	.detail-page {
		position: relative;
		padding-bottom: 108px;
	}

	.ambient-bg {
		position: absolute;
		left: 0;
		right: 0;
		top: 0;
		height: 260px;
		background-image: radial-gradient(360px 220px at 30% 10%, rgba(var(--gs-accent-rgb), 0.16), transparent 72%);
		pointer-events: none;
	}

	.detail-shell {
		position: relative;
		z-index: 2;
	}

	.top-bar {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		height: 44px;
	}

	.back {
		width: 36px;
		height: 36px;
		border-radius: 50%;
		align-items: center;
		justify-content: center;
	}

	.back-icon {
		font-size: 26px;
		line-height: 26px;
		color: var(--gs-text);
	}

	.top-title {
		font-size: 15px;
		font-weight: 600;
		color: var(--gs-text);
	}

	.hero {
		flex-direction: row;
		align-items: flex-start;
		margin-top: 14px;
	}

	.hero-info {
		flex: 1;
		min-width: 0;
		margin-left: 18px;
		padding-top: 4px;
		flex-direction: column;
	}

	.novel-title {
		font-size: 22px;
		font-weight: 700;
		color: var(--gs-text);
		line-height: 1.32;
	}

	.novel-author {
		font-size: 13.5px;
		color: var(--gs-sub);
		margin-top: 8px;
	}

	.tag-row {
		flex-direction: row;
		flex-wrap: wrap;
		gap: 8px;
		margin-top: 14px;
	}

	.tag {
		padding: 4px 10px;
		border-radius: 999px;
		background-color: rgba(var(--gs-accent-rgb), 0.14);
	}

	.tag-text {
		font-size: 11px;
		font-weight: 500;
		color: var(--gs-accent);
	}

	.tag-ghost {
		background-color: var(--gs-surface-2);
	}

	.tag-ghost-text {
		color: var(--gs-sub);
	}

	.stats-strip {
		margin-top: 22px;
		padding: 16px 12px;
		border-radius: 16px;
		background-color: var(--gs-surface);
		flex-direction: row;
		align-items: center;
		box-shadow: 0 6px 20px -10px rgba(0, 0, 0, 0.07);
	}

	.stat-cell {
		flex: 1;
		align-items: center;
		flex-direction: column;
	}

	.stat-val {
		font-size: 16px;
		font-weight: 700;
		color: var(--gs-text);
	}

	.stat-lbl {
		font-size: 11px;
		color: var(--gs-muted);
		margin-top: 3px;
	}

	.stat-sep {
		width: 1px;
		height: 24px;
		background-color: rgba(var(--gs-text-rgb), 0.08);
	}

	.section {
		margin-top: 26px;
	}

	.section-head {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		margin-bottom: 12px;
	}

	.section-more {
		font-size: 12px;
		color: var(--gs-muted);
	}

	.summary-card {
		margin-top: 12px;
		padding: 16px 18px;
		border-radius: 16px;
		background-color: var(--gs-surface);
		box-shadow: 0 4px 16px -8px rgba(0, 0, 0, 0.06);
	}

	.summary-text {
		font-size: 14px;
		line-height: 1.78;
		color: var(--gs-sub);
	}

	.empty-tip {
		padding: 24px 0;
		align-items: center;
	}

	.empty-tip-text {
		font-size: 13px;
		color: var(--gs-muted);
	}

	.chapter-list {
		background-color: var(--gs-surface);
		border-radius: 16px;
		padding: 4px 16px;
		box-shadow: 0 4px 16px -8px rgba(0, 0, 0, 0.06);
	}

	.volume-list {
		flex-direction: column;
		gap: 12px;
	}

	.volume-block {
		flex-direction: column;
	}

	.volume-head {
		flex-direction: row;
		align-items: center;
		padding: 12px 16px;
		border-radius: 14px;
		background-color: rgba(var(--gs-accent-rgb), 0.1);
	}

	.volume-seq {
		font-size: 11px;
		color: var(--gs-accent);
		margin-right: 10px;
	}

	.volume-title {
		flex: 1;
		font-size: 13.5px;
		font-weight: 600;
		color: var(--gs-text);
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.volume-count {
		font-size: 11.5px;
		color: var(--gs-muted);
		margin-right: 10px;
	}

	.volume-arrow {
		font-size: 11.5px;
		color: var(--gs-accent);
	}

	.volume-chapters {
		margin-top: 8px;
	}

	.chapter-row {
		flex-direction: row;
		align-items: center;
		padding: 13px 0;
		border-bottom: 1px solid rgba(var(--gs-text-rgb), 0.06);
	}

	.chapter-row:last-child {
		border-bottom-width: 0;
	}

	.chapter-seq {
		width: 28px;
		font-size: 12px;
		color: var(--gs-muted);
	}

	.chapter-title {
		flex: 1;
		font-size: 13.5px;
		color: var(--gs-text);
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.chapter-words {
		font-size: 11.5px;
		color: var(--gs-muted);
		margin-left: 8px;
	}

	.chapter-more {
		padding: 14px 0;
		align-items: center;
	}

	.chapter-more-text {
		font-size: 12.5px;
		font-weight: 500;
		color: var(--gs-accent);
	}

	.reco-list {
		margin-top: 12px;
		background-color: var(--gs-surface);
		border-radius: 16px;
		padding: 6px 16px;
		box-shadow: 0 4px 16px -8px rgba(0, 0, 0, 0.06);
	}

	.reco-row {
		flex-direction: row;
		align-items: center;
		padding: 12px 0;
		border-bottom: 1px solid rgba(var(--gs-text-rgb), 0.06);
	}

	.reco-row:last-child {
		border-bottom-width: 0;
	}

	.reco-info {
		flex: 1;
		min-width: 0;
		margin-left: 14px;
		flex-direction: column;
	}

	.reco-title {
		font-size: 14.5px;
		font-weight: 600;
		color: var(--gs-text);
	}

	.reco-author {
		font-size: 12px;
		color: var(--gs-sub);
		margin-top: 3px;
	}

	.reco-summary {
		font-size: 12px;
		color: var(--gs-muted);
		margin-top: 4px;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.sticky-bar {
		position: fixed;
		left: 0;
		right: 0;
		bottom: 0;
		z-index: 30;
		padding: 12px 20px calc(14px + env(safe-area-inset-bottom));
		background-color: var(--gs-surface);
		border-top: 1px solid rgba(var(--gs-text-rgb), 0.08);
		box-shadow: 0 -8px 24px -12px rgba(0, 0, 0, 0.1);
	}

	.sticky-inner {
		width: 100%;
		max-width: 560px;
		margin: 0 auto;
		flex-direction: row;
		align-items: center;
		gap: 12px;
	}

	.shelf-btn {
		height: 46px;
		padding: 0 20px;
		border-radius: 23px;
		background-color: var(--gs-surface-2);
		align-items: center;
		justify-content: center;
		flex-direction: row;
	}

	.shelf-btn-active {
		background-color: rgba(var(--gs-accent-rgb), 0.14);
	}

	.shelf-btn-text {
		font-size: 14px;
		font-weight: 600;
		color: var(--gs-text);
	}

	.shelf-btn-text-active {
		color: var(--gs-accent);
	}

	.read-btn {
		flex: 1;
		height: 46px;
		border-radius: 23px;
		background-color: var(--gs-accent);
		align-items: center;
		justify-content: center;
		flex-direction: row;
		box-shadow: 0 8px 18px -6px rgba(var(--gs-accent-rgb), 0.45);
	}

	.read-btn-text {
		font-size: 15px;
		font-weight: 600;
		color: var(--gs-accent-text);
	}

	.retry-text {
		font-size: 12px;
		color: var(--gs-text);
	}
</style>
