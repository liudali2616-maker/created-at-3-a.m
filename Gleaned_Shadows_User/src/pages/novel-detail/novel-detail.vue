<template>
	<view class="gs-page detail-page" :style="[PAGE_TOP_STYLE, themeStyle]">
		<view class="gs-shell">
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
						<text class="novel-stats">{{ novel.chapterCount }} 章 · {{ formatWords(novel.wordCount) }} · {{ formatNumber(novel.viewCount) }} 阅读</text>
					</view>
				</view>

				<view class="action-row">
					<view class="gs-btn gs-btn-primary action-main" @click="read">
						<text class="action-primary-text">{{ progress == null ? '开始阅读' : '续读 第' + progress.chapterSeq + ' 章' }}</text>
					</view>
					<view class="gs-btn action-shelf" @click="addToShelf">
						<text class="action-shelf-text">{{ inShelf ? '已在书架' : '加入书架' }}</text>
					</view>
				</view>

				<view class="section">
					<text class="gs-section-title gs-serif">简介</text>
					<text class="summary-text">{{ novel.summary.length > 0 ? novel.summary : '作者还没有写下简介，翻开正文看看吧。' }}</text>
				</view>

				<view class="section">
					<view class="section-head">
						<text class="gs-section-title gs-serif">目录</text>
						<text class="section-more">{{ chapters.length }} 章</text>
					</view>
					<view v-if="chapters.length === 0" class="empty-tip">
						<text class="empty-tip-text">暂无章节</text>
					</view>
					<view v-else class="chapter-list">
						<view v-for="chapter in visibleChapters" :key="chapter.id" class="chapter-row" @click="openChapter(chapter)">
							<text class="chapter-seq">{{ chapter.seq }}</text>
							<text class="chapter-title">{{ chapter.title }}</text>
							<text class="chapter-words">{{ chapter.wordCount }} 字</text>
						</view>
						<view v-if="chapters.length > 6" class="chapter-row chapter-more" @click="showAll = !showAll">
							<text class="chapter-more-text">{{ showAll ? '收起目录' : '查看全部 ' + chapters.length + ' 章' }}</text>
						</view>
					</view>
				</view>

				<view v-if="recommendations.length > 0" class="section">
					<text class="gs-section-title gs-serif">也许你会喜欢</text>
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

		<gs-login-sheet :visible="loginVisible" @close="loginVisible = false" @success="onLoginSuccess"></gs-login-sheet>
	</view>
</template>

<script setup lang="ts">
	import { computed, ref } from 'vue'
	import { onLoad } from '@dcloudio/uni-app'
	import gsBookCover from '../../components/gs-book-cover/gs-book-cover.vue'
	import gsEmpty from '../../components/gs-empty/gs-empty.vue'
	import gsLoginSheet from '../../components/gs-login-sheet/gs-login-sheet.vue'
	import gsSkeleton from '../../components/gs-skeleton/gs-skeleton.vue'
	import { isLoggedIn, request } from '../../common/api'
	import { formatNumber, formatWords } from '../../common/format'
	import { loadProgress } from '../../common/storage'
	import { PAGE_TOP_STYLE } from '../../common/layout'
	import { themeStyle } from '../../stores/theme'
	import type { Category, Chapter, Novel, PageResult, ReadingProgress } from '../../common/types'

	const novelId = ref('')
	const novel = ref<Novel | null>(null)
	const chapters = ref<Chapter[]>([])
	const categories = ref<Category[]>([])
	const recommendations = ref<Novel[]>([])
	const progress = ref<ReadingProgress | null>(null)
	const loading = ref(true)
	const errorText = ref('')
	const loginVisible = ref(false)
	const showAll = ref(false)

	const inShelf = ref(false)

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
				uni.showToast({ title: '已加入书架', icon: 'none' })
			})
			.catch((error: any) => {
				uni.showToast({ title: error.message, icon: 'none' })
			})
	}

	function onLoginSuccess() {
		loginVisible.value = false
		syncShelfStatus()
	}

	function openNovel(item: Novel) {
		uni.navigateTo({ url: '/pages/novel-detail/novel-detail?id=' + item.id })
	}

	function back() {
		uni.navigateBack({
			fail: () => {
				uni.switchTab({ url: '/pages/home/home' })
			}
		})
	}
</script>

<style>
	.detail-page {
		padding-bottom: 40px;
	}

	.top-bar {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		padding: 14px 0 6px;
	}

	/* #ifdef MP-WEIXIN */
	/* 小程序顶栏已让出状态栏，返回键与胶囊同一行 */
	.top-bar {
		padding: 2px 0 6px;
	}
	/* #endif */

	.back {
		width: 30px;
		height: 32px;
		justify-content: center;
	}

	.back-icon {
		font-size: 26px;
		color: var(--gs-text);
		line-height: 30px;
	}

	.top-title {
		font-size: 14px;
		color: var(--gs-text);
	}

	.hero {
		flex-direction: row;
		margin-top: 18px;
	}

	.hero-info {
		flex: 1;
		flex-direction: column;
		padding-left: 18px;
	}

	.novel-title {
		font-size: 23px;
		font-weight: 700;
		color: var(--gs-text);
		line-height: 32px;
	}

	.novel-author {
		font-size: 12px;
		color: var(--gs-sub);
		margin-top: 8px;
	}

	.tag-row {
		flex-direction: row;
		flex-wrap: wrap;
		margin-top: 12px;
	}

	.tag {
		padding: 4px 10px;
		border-radius: 10px;
		background-color: rgba(var(--gs-accent-rgb), 0.16);
		margin-right: 8px;
		margin-bottom: 6px;
	}

	.tag-ghost {
		background-color: transparent;
		border: 1px solid rgba(var(--gs-text-rgb), 0.16);
	}

	.tag-text {
		font-size: 10px;
		color: var(--gs-accent);
	}

	.tag-ghost-text {
		color: var(--gs-sub);
	}

	.novel-stats {
		font-size: 10px;
		color: var(--gs-muted);
		margin-top: 8px;
	}

	.action-row {
		flex-direction: row;
		margin-top: 24px;
	}

	.action-main {
		flex: 1;
	}

	.action-primary-text {
		font-size: 14px;
		font-weight: 600;
		color: var(--gs-accent-text);
	}

	.action-shelf {
		width: 112px;
		margin-left: 12px;
	}

	.action-shelf-text {
		font-size: 13px;
		color: var(--gs-text);
	}

	.section {
		margin-top: 28px;
		flex-direction: column;
	}

	.section-head {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
	}

	.section-more {
		font-size: 10px;
		color: var(--gs-muted);
	}

	.summary-text {
		font-size: 13px;
		line-height: 22px;
		color: var(--gs-sub);
		margin-top: 12px;
	}

	.empty-tip {
		padding: 20px 0;
		align-items: center;
	}

	.empty-tip-text {
		font-size: 12px;
		color: var(--gs-muted);
	}

	.chapter-list {
		flex-direction: column;
		margin-top: 10px;
	}

	.chapter-row {
		flex-direction: row;
		align-items: center;
		padding: 13px 0;
		border-bottom: 1px solid rgba(var(--gs-text-rgb), 0.08);
	}

	.chapter-seq {
		width: 30px;
		font-size: 11px;
		color: var(--gs-muted);
	}

	.chapter-title {
		flex: 1;
		font-size: 13px;
		color: var(--gs-text);
		overflow: hidden;
		white-space: nowrap;
		text-overflow: ellipsis;
	}

	.chapter-words {
		font-size: 10px;
		color: var(--gs-muted);
	}

	.chapter-more {
		justify-content: center;
	}

	.chapter-more-text {
		font-size: 12px;
		color: var(--gs-accent);
	}

	.reco-list {
		flex-direction: column;
		margin-top: 8px;
	}

	.reco-row {
		flex-direction: row;
		padding: 12px 0;
		border-bottom: 1px solid rgba(var(--gs-text-rgb), 0.08);
	}

	.reco-info {
		flex: 1;
		flex-direction: column;
		margin-left: 12px;
	}

	.reco-title {
		font-size: 14px;
		color: var(--gs-text);
	}

	.reco-author {
		font-size: 10px;
		color: var(--gs-sub);
		margin-top: 3px;
	}

	.reco-summary {
		font-size: 11px;
		line-height: 17px;
		color: var(--gs-muted);
		margin-top: 6px;
		max-height: 34px;
		overflow: hidden;
	}

	.retry-text {
		font-size: 12px;
		color: var(--gs-text);
	}
</style>
