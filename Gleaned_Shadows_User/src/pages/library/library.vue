<template>
	<view class="gs-page" :style="[PAGE_TOP_STYLE, themeStyle]">
		<view class="gs-shell">
			<view class="page-head">
				<text class="page-title gs-serif">书库</text>
				<text class="page-sub">在别人的故事里，找到自己的夜</text>
			</view>

			<view class="search-entry" @click="goSearch">
				<text class="search-icon">⌕</text>
				<text class="search-placeholder">搜索书名、作者</text>
			</view>

			<scroll-view class="chip-scroll" scroll-x="true" :show-scrollbar="false">
				<view class="chip-row">
					<view :class="categoryId.length === 0 ? 'gs-chip gs-chip-active' : 'gs-chip'" @click="selectCategory('')">
						<text :class="categoryId.length === 0 ? 'gs-chip-text gs-chip-active-text' : 'gs-chip-text'">全部</text>
					</view>
					<view v-for="item in categories" :key="item.id" :class="categoryId === item.id ? 'gs-chip gs-chip-active chip-gap' : 'gs-chip chip-gap'" @click="selectCategory(item.id)">
						<text :class="categoryId === item.id ? 'gs-chip-text gs-chip-active-text' : 'gs-chip-text'">{{ item.name }}</text>
					</view>
				</view>
			</scroll-view>

			<view class="sort-row">
				<view :class="sort === 'latest' ? 'sort-item sort-item-active' : 'sort-item'" @click="selectSort('latest')">
					<text :class="sort === 'latest' ? 'sort-text sort-text-active' : 'sort-text'">最新</text>
				</view>
				<view :class="sort === 'hot' ? 'sort-item sort-item-active' : 'sort-item'" @click="selectSort('hot')">
					<text :class="sort === 'hot' ? 'sort-text sort-text-active' : 'sort-text'">最热</text>
				</view>
				<view class="gs-flex1"></view>
				<text class="total-text">共 {{ total }} 本</text>
			</view>

			<view v-if="loading" class="gs-mt8">
				<gs-skeleton :count="3"></gs-skeleton>
			</view>

			<view v-else-if="errorText.length > 0" class="gs-empty">
				<text class="gs-empty-title">没能取到书</text>
				<text class="gs-empty-text">{{ errorText }}</text>
				<view class="gs-btn gs-btn-sm gs-mt16" @click="reload">
					<text class="retry-text">重试</text>
				</view>
			</view>

			<view v-else-if="novels.length === 0" class="gs-empty">
				<text class="gs-empty-title">没有找到作品</text>
				<text class="gs-empty-text">换个分类或稍后再来看看</text>
				<view class="gs-btn gs-btn-sm gs-mt16" @click="clearFilters">
					<text class="retry-text">清除筛选</text>
				</view>
			</view>

			<template v-else>
				<view class="grid">
					<view v-for="item in novels" :key="item.id" class="grid-item" @click="openNovel(item)">
						<gs-book-cover :title="item.title" :author="item.authorName" :cover-url="item.coverUrl" size="md"></gs-book-cover>
						<text class="book-title">{{ item.title }}</text>
						<text class="book-author">{{ item.authorName }}</text>
						<text class="book-meta">{{ item.chapterCount }} 章 · {{ formatNumber(item.viewCount) }} 读</text>
					</view>
				</view>

				<view class="load-more">
					<text v-if="loadingMore" class="load-text">正在翻页…</text>
					<text v-else-if="page >= pages" class="load-text">没有更多了</text>
					<text v-else class="load-text" @click="loadMore">加载更多</text>
				</view>
			</template>
		</view>
	</view>
</template>

<script setup lang="ts">
	import { ref } from 'vue'
	import { onLoad, onReachBottom, onShow } from '@dcloudio/uni-app'
	import gsBookCover from '../../components/gs-book-cover/gs-book-cover.vue'
	import gsSkeleton from '../../components/gs-skeleton/gs-skeleton.vue'
	import { request } from '../../common/api'
	import { formatNumber } from '../../common/format'
	import { PAGE_TOP_STYLE } from '../../common/layout'
	import { themeStyle } from '../../stores/theme'
	import type { Category, Novel, PageResult } from '../../common/types'

	const categories = ref<Category[]>([])
	const novels = ref<Novel[]>([])
	const categoryId = ref('')
	const sort = ref('latest')
	const page = ref(1)
	const pages = ref(1)
	const total = ref(0)
	const loading = ref(true)
	const loadingMore = ref(false)
	const errorText = ref('')
	const initialized = ref(false)

	onLoad(() => {
		loadCategories()
	})

	onShow(() => {
		const filter = uni.getStorageSync('gs_library_filter')
		if (typeof filter === 'string' && filter !== categoryId.value) {
			uni.removeStorageSync('gs_library_filter')
			categoryId.value = filter
			reload()
			return
		}
		uni.removeStorageSync('gs_library_filter')
		if (!initialized.value) {
			initialized.value = true
			reload()
		}
	})

	onReachBottom(() => {
		if (!loading.value && !loadingMore.value && page.value < pages.value) {
			loadMore()
		}
	})

	function loadCategories() {
		request<Category[]>('GET', '/api/v1/categories')
			.then((list) => {
				categories.value = list
			})
			.catch(() => {
			})
	}

	function reload() {
		page.value = 1
		pages.value = 1
		loading.value = true
		errorText.value = ''
		fetchPage(1).finally(() => {
			loading.value = false
		})
	}

	function loadMore() {
		loadingMore.value = true
		fetchPage(page.value + 1).finally(() => {
			loadingMore.value = false
		})
	}

	function fetchPage(target: number): Promise<void> {
		let url = '/api/v1/novels?page=' + target + '&size=10&sort=' + sort.value
		if (categoryId.value.length > 0) {
			url = url + '&categoryId=' + categoryId.value
		}
		return request<PageResult<Novel>>('GET', url)
			.then((result) => {
				page.value = result.page
				pages.value = result.pages
				total.value = result.total
				novels.value = target === 1 ? result.records : novels.value.concat(result.records)
			})
			.catch((error: any) => {
				errorText.value = error.message
			})
	}

	function selectCategory(id: string) {
		if (categoryId.value === id) {
			return
		}
		categoryId.value = id
		reload()
	}

	function selectSort(value: string) {
		if (sort.value === value) {
			return
		}
		sort.value = value
		reload()
	}

	function clearFilters() {
		categoryId.value = ''
		sort.value = 'latest'
		reload()
	}

	function goSearch() {
		uni.navigateTo({ url: '/pages/search/search' })
	}

	function openNovel(novel: Novel) {
		uni.navigateTo({ url: '/pages/novel-detail/novel-detail?id=' + novel.id })
	}

	defineExpose({})
</script>

<style>
	.page-head {
		padding: 20px 0 16px;
		flex-direction: column;
	}

	/* #ifdef MP-WEIXIN */
	/* 小程序标题已让出状态栏，这里收紧上间距，与首页品牌对齐 */
	.page-head {
		padding: 6px 0 16px;
	}
	/* #endif */

	.page-title {
		font-size: 26px;
		font-weight: 700;
		color: var(--gs-text);
		letter-spacing: 2px;
	}

	.page-sub {
		font-size: 11px;
		color: var(--gs-muted);
		margin-top: 6px;
		letter-spacing: 1px;
	}

	.search-entry {
		flex-direction: row;
		align-items: center;
		height: 38px;
		padding: 0 14px;
		border-radius: 19px;
		background-color: var(--gs-surface);
		border: 1px solid rgba(var(--gs-text-rgb), 0.12);
	}

	.search-icon {
		font-size: 15px;
		color: var(--gs-sub);
		margin-right: 6px;
	}

	.search-placeholder {
		font-size: 12px;
		color: var(--gs-muted);
	}

	.chip-scroll {
		width: 100%;
		white-space: nowrap;
		margin-top: 16px;
	}

	.chip-row {
		flex-direction: row;
	}

	.chip-gap {
		margin-left: 8px;
	}

	.sort-row {
		flex-direction: row;
		align-items: center;
		margin-top: 16px;
		margin-bottom: 4px;
	}

	.sort-item {
		padding: 4px 0;
		margin-right: 18px;
		border-bottom: 2px solid transparent;
	}

	.sort-item-active {
		border-bottom-color: var(--gs-accent);
	}

	.sort-text {
		font-size: 13px;
		color: var(--gs-muted);
	}

	.sort-text-active {
		color: var(--gs-text);
		font-weight: 600;
	}

	.total-text {
		font-size: 10px;
		color: var(--gs-muted);
	}

	.grid {
		flex-direction: row;
		flex-wrap: wrap;
		justify-content: space-between;
		margin-top: 10px;
	}

	.grid-item {
		width: 48%;
		margin-bottom: 20px;
		flex-direction: column;
	}

	.grid-item :deep(.cover) {
		width: 100%;
		height: 200px;
	}

	.book-title {
		font-size: 14px;
		color: var(--gs-text);
		margin-top: 8px;
		overflow: hidden;
		white-space: nowrap;
		text-overflow: ellipsis;
	}

	.book-author {
		font-size: 10px;
		color: var(--gs-sub);
		margin-top: 3px;
	}

	.book-meta {
		font-size: 10px;
		color: var(--gs-muted);
		margin-top: 3px;
	}

	.load-more {
		align-items: center;
		padding: 18px 0;
	}

	.load-text {
		font-size: 11px;
		color: var(--gs-muted);
	}

	.retry-text {
		font-size: 12px;
		color: var(--gs-text);
	}
</style>
