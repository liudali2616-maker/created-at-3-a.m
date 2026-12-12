<template>
	<view class="gs-page" :style="[PAGE_TOP_STYLE, themeStyle]">
		<view class="gs-shell">
			<view class="header">
				<view class="brand-col">
					<text class="brand gs-serif">页间拾影</text>
					<text class="brand-sub">GLEANED SHADOWS</text>
				</view>
				<view class="search-entry" @click="goSearch">
					<text class="search-icon">⌕</text>
					<text class="search-placeholder">搜索书名、作者</text>
				</view>
			</view>

			<view class="quote-card">
				<text class="quote-mark">“</text>
				<text class="quote-text gs-serif">{{ quote }}</text>
				<text class="quote-from">— 今日寄语</text>
			</view>

			<view v-if="loading">
				<gs-skeleton :count="3"></gs-skeleton>
			</view>

			<view v-else-if="errorText.length > 0" class="gs-empty">
				<text class="gs-empty-title">页面走神了</text>
				<text class="gs-empty-text">{{ errorText }}</text>
				<view class="gs-btn gs-btn-sm gs-mt16" @click="load">
					<text class="retry-text">重新加载</text>
				</view>
			</view>

			<template v-else>
				<view v-if="featured.length > 0" class="section">
					<view class="section-head">
						<text class="gs-section-title gs-serif">精选</text>
						<text class="section-more" @click="goLibrary('')">全部作品 ›</text>
					</view>
					<view class="feature-card" @click="openNovel(featured[0])">
						<gs-book-cover :title="featured[0].title" :author="featured[0].authorName" :cover-url="featured[0].coverUrl" size="lg"></gs-book-cover>
						<view class="feature-info">
							<text class="feature-tag">夜深了，读点什么</text>
							<text class="feature-title gs-serif">{{ featured[0].title }}</text>
							<text class="feature-author">{{ featured[0].authorName }}</text>
							<text class="feature-summary">{{ featured[0].summary }}</text>
							<text class="feature-meta">{{ featured[0].chapterCount }} 章 · {{ formatWords(featured[0].wordCount) }}</text>
						</view>
					</view>
				</view>

				<view v-if="categories.length > 0" class="section">
					<view class="section-head">
						<text class="gs-section-title gs-serif">分类</text>
					</view>
					<view class="category-grid">
						<view v-for="item in categories" :key="item.id" class="category-item" @click="goLibrary(item.id)">
							<text class="category-name">{{ item.name }}</text>
							<text class="category-count">{{ item.novelCount }} 本</text>
						</view>
					</view>
				</view>

				<view v-if="latest.length > 0" class="section">
					<view class="section-head">
						<text class="gs-section-title gs-serif">最近上架</text>
					</view>
					<scroll-view class="latest-scroll" scroll-x="true" :show-scrollbar="false">
						<view class="latest-row">
							<view v-for="item in latest" :key="item.id" class="latest-item" @click="openNovel(item)">
								<gs-book-cover :title="item.title" :author="item.authorName" :cover-url="item.coverUrl" size="md"></gs-book-cover>
								<text class="latest-title">{{ item.title }}</text>
								<text class="latest-author">{{ item.authorName }}</text>
							</view>
						</view>
					</scroll-view>
				</view>

				<view v-if="hot.length > 0" class="section">
					<view class="section-head">
						<text class="gs-section-title gs-serif">热门在读</text>
					</view>
					<view class="hot-list">
						<view v-for="(item, index) in hot" :key="item.id" class="hot-row" @click="openNovel(item)">
							<text :class="index < 3 ? 'hot-rank hot-rank-top' : 'hot-rank'">{{ index + 1 }}</text>
							<gs-book-cover :title="item.title" :author="item.authorName" :cover-url="item.coverUrl" size="sm"></gs-book-cover>
							<view class="hot-info">
								<text class="hot-title">{{ item.title }}</text>
								<text class="hot-author">{{ item.authorName }}</text>
								<text class="hot-meta">{{ formatNumber(item.viewCount) }} 阅读 · {{ item.chapterCount }} 章</text>
							</view>
							<text class="hot-arrow">›</text>
						</view>
					</view>
				</view>

				<gs-empty v-if="isEmpty" title="书架还空着" text="第一本故事正在路上，先去书库逛逛吧" action-text="去书库" @action="goLibrary('')"></gs-empty>
			</template>

			<view class="footer">
				<text class="footer-text">页间拾影 · 在故事里等到天亮</text>
			</view>
		</view>
	</view>
</template>

<script setup lang="ts">
	import { computed, ref } from 'vue'
	import { onLoad } from '@dcloudio/uni-app'
	import gsBookCover from '../../components/gs-book-cover/gs-book-cover.vue'
	import gsEmpty from '../../components/gs-empty/gs-empty.vue'
	import gsSkeleton from '../../components/gs-skeleton/gs-skeleton.vue'
	import { request } from '../../common/api'
	import { formatNumber, formatWords } from '../../common/format'
	import { PAGE_TOP_STYLE } from '../../common/layout'
	import { themeStyle } from '../../stores/theme'
	import type { Category, HomeData, Novel } from '../../common/types'

	const loading = ref(true)
	const errorText = ref('')
	const categories = ref<Category[]>([])
	const featured = ref<Novel[]>([])
	const latest = ref<Novel[]>([])
	const hot = ref<Novel[]>([])

	const quote = ref('有些故事，只有在深夜才肯开口。')

	const isEmpty = computed(() => {
		return categories.value.length === 0 && latest.value.length === 0 && hot.value.length === 0
	})

	onLoad(() => {
		load()
	})

	function load() {
		loading.value = true
		errorText.value = ''
		request<HomeData>('GET', '/api/v1/home')
			.then((data) => {
				categories.value = data.categories == null ? [] : data.categories
				featured.value = data.featured == null ? [] : data.featured
				latest.value = data.latest == null ? [] : data.latest
				hot.value = data.hot == null ? [] : data.hot
			})
			.catch((error: any) => {
				errorText.value = error.message
			})
			.finally(() => {
				loading.value = false
			})
	}

	function goSearch() {
		uni.navigateTo({ url: '/pages/search/search' })
	}

	function goLibrary(categoryId: string) {
		uni.setStorageSync('gs_library_filter', categoryId)
		uni.switchTab({ url: '/pages/library/library' })
	}

	function openNovel(novel: Novel) {
		uni.navigateTo({ url: '/pages/novel-detail/novel-detail?id=' + novel.id })
	}
</script>

<style>
	.header {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		padding: 18px 0 14px;
	}

	.brand-col {
		flex-direction: column;
	}

	.brand {
		font-size: 24px;
		font-weight: 700;
		color: var(--gs-text);
		letter-spacing: 3px;
	}

	.brand-sub {
		font-size: 9px;
		letter-spacing: 3px;
		color: var(--gs-accent);
		margin-top: 3px;
	}

	.search-entry {
		flex-direction: row;
		align-items: center;
		height: 34px;
		padding: 0 14px;
		border-radius: 17px;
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

	/* #ifdef MP-WEIXIN */
	/* 小程序顶部：品牌与胶囊同行，搜索框独占一行，既不遮挡也不留大片空白 */
	.header {
		padding: 4px 0 12px;
		flex-wrap: wrap;
	}

	.search-entry {
		width: 100%;
		margin-top: 10px;
		box-sizing: border-box;
	}
	/* #endif */

	.quote-card {
		background-color: var(--gs-surface);
		border: 1px solid rgba(var(--gs-accent-rgb), 0.24);
		border-radius: 14px;
		padding: 18px 18px 14px;
		flex-direction: column;
		position: relative;
	}

	.quote-mark {
		font-size: 34px;
		line-height: 30px;
		color: rgba(var(--gs-accent-rgb), 0.45);
	}

	.quote-text {
		font-size: 15px;
		line-height: 24px;
		color: var(--gs-text);
		margin-top: 4px;
	}

	.quote-from {
		font-size: 10px;
		color: var(--gs-muted);
		margin-top: 12px;
		align-self: flex-end;
	}

	.section {
		margin-top: 26px;
	}

	.section-head {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		margin-bottom: 14px;
	}

	.section-more {
		font-size: 11px;
		color: var(--gs-sub);
	}

	.feature-card {
		flex-direction: row;
		background-color: var(--gs-surface);
		border: 1px solid rgba(var(--gs-text-rgb), 0.12);
		border-radius: 16px;
		padding: 16px;
	}

	.feature-info {
		flex: 1;
		flex-direction: column;
		padding-left: 16px;
	}

	.feature-tag {
		font-size: 10px;
		color: var(--gs-accent);
		letter-spacing: 1px;
	}

	.feature-title {
		font-size: 19px;
		font-weight: 700;
		color: var(--gs-text);
		margin-top: 8px;
	}

	.feature-author {
		font-size: 11px;
		color: var(--gs-sub);
		margin-top: 4px;
	}

	.feature-summary {
		font-size: 12px;
		line-height: 19px;
		color: var(--gs-sub);
		margin-top: 10px;
		max-height: 57px;
		overflow: hidden;
	}

	.feature-meta {
		font-size: 10px;
		color: var(--gs-accent);
		margin-top: 10px;
	}

	.category-grid {
		flex-direction: row;
		flex-wrap: wrap;
	}

	.category-item {
		width: 30%;
		margin-right: 3%;
		margin-bottom: 10px;
		background-color: var(--gs-surface);
		border: 1px solid rgba(var(--gs-text-rgb), 0.1);
		border-radius: 12px;
		padding: 12px;
		box-sizing: border-box;
		flex-direction: column;
	}

	.category-name {
		font-size: 13px;
		color: var(--gs-text);
	}

	.category-count {
		font-size: 10px;
		color: var(--gs-muted);
		margin-top: 4px;
	}

	.latest-scroll {
		width: 100%;
		white-space: nowrap;
	}

	.latest-row {
		flex-direction: row;
	}

	.latest-item {
		width: 108px;
		margin-right: 14px;
		flex-direction: column;
	}

	.latest-title {
		font-size: 12px;
		color: var(--gs-text);
		margin-top: 8px;
		overflow: hidden;
		white-space: nowrap;
		text-overflow: ellipsis;
	}

	.latest-author {
		font-size: 10px;
		color: var(--gs-muted);
		margin-top: 3px;
	}

	.hot-list {
		flex-direction: column;
	}

	.hot-row {
		flex-direction: row;
		align-items: center;
		padding: 12px 0;
		border-bottom: 1px solid rgba(var(--gs-text-rgb), 0.08);
	}

	.hot-rank {
		width: 22px;
		font-size: 13px;
		color: var(--gs-muted);
	}

	.hot-rank-top {
		color: var(--gs-accent);
		font-weight: 700;
	}

	.hot-info {
		flex: 1;
		flex-direction: column;
		margin-left: 12px;
	}

	.hot-title {
		font-size: 14px;
		color: var(--gs-text);
	}

	.hot-author {
		font-size: 10px;
		color: var(--gs-sub);
		margin-top: 4px;
	}

	.hot-meta {
		font-size: 10px;
		color: var(--gs-muted);
		margin-top: 4px;
	}

	.hot-arrow {
		font-size: 18px;
		color: var(--gs-muted);
	}

	.retry-text {
		font-size: 12px;
		color: var(--gs-text);
	}

	.footer {
		align-items: center;
		padding: 36px 0 12px;
	}

	.footer-text {
		font-size: 10px;
		color: var(--gs-faint);
		letter-spacing: 1px;
	}
</style>
