<template>
	<view class="gs-page" :style="[PAGE_TOP_STYLE, themeStyle]">
		<view class="gs-shell">
			<view class="header">
				<view class="brand-col">
					<text class="brand gs-serif">页间拾影</text>
				</view>
				<view class="search-entry" @click="goSearch">
					<view class="search-lens"></view>
					<text class="search-placeholder">搜索书名、作者</text>
				</view>
			</view>

			<view v-if="loading" class="gs-mt12">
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
				<view v-if="featured.length > 0" class="hero-card" @click="openNovel(featured[0])">
					<view class="hero-glow"></view>
					<view class="hero-body">
						<gs-book-cover :title="featured[0].title" :author="featured[0].authorName" :cover-url="featured[0].coverUrl" size="lg"></gs-book-cover>
						<view class="hero-info">
							<view class="hero-pill">
								<text class="hero-pill-text">编辑精选</text>
							</view>
							<text class="hero-title gs-serif">{{ featured[0].title }}</text>
							<text class="hero-author">{{ featured[0].authorName }}</text>
							<text class="hero-summary">{{ featured[0].summary || '翻开第一页，进入这个故事。' }}</text>
							<view class="hero-bottom">
								<text class="hero-meta">{{ featured[0].chapterCount }} 章 · {{ formatWords(featured[0].wordCount) }}</text>
								<view class="hero-cta">
									<text class="hero-cta-text">阅读</text>
								</view>
							</view>
						</view>
					</view>
				</view>

				<view v-if="categories.length > 0" class="category-bar">
					<scroll-view class="cat-scroll" scroll-x="true" :show-scrollbar="false">
						<view class="cat-row">
							<view class="cat-pill cat-pill-all" @click="goLibrary('')">
								<text class="cat-pill-text">全部书库</text>
							</view>
							<view v-for="item in categories" :key="item.id" class="cat-pill" @click="goLibrary(item.id)">
								<text class="cat-pill-text">{{ item.name }}</text>
								<text class="cat-pill-count">{{ item.novelCount }}</text>
							</view>
						</view>
					</scroll-view>
				</view>

				<view v-if="latest.length > 0" class="section">
					<view class="section-head">
						<text class="gs-section-title gs-serif">最近上架</text>
						<text class="section-more" @click="goLibrary('')">全部作品 ›</text>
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
						<text class="section-more" @click="goLibrary('')">榜单 ›</text>
					</view>
					<view class="hot-list">
						<view v-for="(item, index) in hot" :key="item.id" class="hot-row" @click="openNovel(item)">
							<view :class="index < 3 ? 'hot-rank-badge hot-rank-top' : 'hot-rank-badge'">
								<text :class="index < 3 ? 'hot-rank-num hot-rank-num-top' : 'hot-rank-num'">{{ index + 1 }}</text>
							</view>
							<gs-book-cover :title="item.title" :author="item.authorName" :cover-url="item.coverUrl" size="sm"></gs-book-cover>
							<view class="hot-info">
								<text class="hot-title">{{ item.title }}</text>
								<text class="hot-author">{{ item.authorName }}</text>
								<text class="hot-meta">{{ formatNumber(item.viewCount) }} 阅读 · {{ item.chapterCount }} 章</text>
							</view>
						</view>
					</view>
				</view>

				<gs-empty v-if="isEmpty" title="书库还空着" text="第一本故事正在路上，稍后再来看看吧" action-text="去书库" @action="goLibrary('')"></gs-empty>
			</template>

			<view class="footer">
				<text class="footer-text">页间拾影 · 静心阅读每一页</text>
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
		padding: 16px 0 14px;
		gap: 14px;
	}

	.brand-col {
		flex-direction: column;
		flex-shrink: 0;
	}

	.brand {
		font-size: 22px;
		font-weight: 700;
		color: var(--gs-text);
		letter-spacing: 2px;
	}

	.search-entry {
		flex: 1;
		max-width: 240px;
		flex-direction: row;
		align-items: center;
		height: 36px;
		padding: 0 14px;
		border-radius: 18px;
		background-color: var(--gs-surface);
		box-shadow: 0 2px 10px -4px rgba(0, 0, 0, 0.07);
	}

	.search-lens {
		width: 11px;
		height: 11px;
		border-radius: 50%;
		border: 1.5px solid var(--gs-muted);
		margin-right: 8px;
		position: relative;
		flex-shrink: 0;
	}

	.search-lens::after {
		content: "";
		position: absolute;
		width: 5px;
		height: 1.5px;
		background-color: var(--gs-muted);
		right: -4px;
		bottom: -2px;
		transform: rotate(45deg);
	}

	.search-placeholder {
		font-size: 12.5px;
		color: var(--gs-muted);
	}

	/* #ifdef MP-WEIXIN */
	.header {
		padding: 4px 0 12px;
		flex-wrap: wrap;
	}

	.search-entry {
		width: 100%;
		max-width: none;
		margin-top: 10px;
		box-sizing: border-box;
	}
	/* #endif */

	.hero-card {
		position: relative;
		overflow: hidden;
		border-radius: 20px;
		background-color: var(--gs-surface);
		padding: 20px;
		margin-top: 4px;
		box-shadow: 0 12px 30px -12px rgba(28, 26, 23, 0.12);
	}

	.hero-glow {
		position: absolute;
		right: -40px;
		top: -50px;
		width: 180px;
		height: 180px;
		border-radius: 50%;
		background-color: rgba(var(--gs-accent-rgb), 0.12);
		filter: blur(36px);
	}

	.hero-body {
		position: relative;
		z-index: 2;
		flex-direction: row;
		align-items: stretch;
	}

	.hero-info {
		flex: 1;
		min-width: 0;
		margin-left: 16px;
		flex-direction: column;
		justify-content: space-between;
	}

	.hero-pill {
		align-self: flex-start;
		padding: 3px 9px;
		border-radius: 999px;
		background-color: rgba(var(--gs-accent-rgb), 0.14);
	}

	.hero-pill-text {
		font-size: 10.5px;
		font-weight: 600;
		color: var(--gs-accent);
		letter-spacing: 0.04em;
	}

	.hero-title {
		font-size: 19px;
		font-weight: 700;
		color: var(--gs-text);
		margin-top: 8px;
		line-height: 1.3;
		display: -webkit-box;
		-webkit-line-clamp: 2;
		-webkit-box-orient: vertical;
		overflow: hidden;
	}

	.hero-author {
		font-size: 12px;
		color: var(--gs-sub);
		margin-top: 4px;
	}

	.hero-summary {
		font-size: 12.5px;
		color: var(--gs-muted);
		line-height: 1.55;
		margin-top: 8px;
		display: -webkit-box;
		-webkit-line-clamp: 2;
		-webkit-box-orient: vertical;
		overflow: hidden;
	}

	.hero-bottom {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		margin-top: 12px;
	}

	.hero-meta {
		font-size: 11px;
		color: var(--gs-muted);
	}

	.hero-cta {
		height: 28px;
		padding: 0 14px;
		border-radius: 14px;
		background-color: var(--gs-accent);
		align-items: center;
		justify-content: center;
		flex-direction: row;
	}

	.hero-cta-text {
		font-size: 12px;
		font-weight: 600;
		color: var(--gs-accent-text);
	}

	.category-bar {
		margin-top: 20px;
	}

	.cat-scroll {
		width: 100%;
	}

	.cat-row {
		flex-direction: row;
		gap: 10px;
		padding-bottom: 4px;
	}

	.cat-pill {
		flex-shrink: 0;
		height: 34px;
		padding: 0 14px;
		border-radius: 17px;
		background-color: var(--gs-surface);
		flex-direction: row;
		align-items: center;
		gap: 6px;
		box-shadow: 0 2px 8px -4px rgba(0, 0, 0, 0.06);
	}

	.cat-pill-all {
		background-color: var(--gs-text);
	}

	.cat-pill-all .cat-pill-text {
		color: var(--gs-bg);
	}

	.cat-pill-text {
		font-size: 12.5px;
		font-weight: 500;
		color: var(--gs-text);
	}

	.cat-pill-count {
		font-size: 11px;
		color: var(--gs-muted);
	}

	.section {
		margin-top: 28px;
	}

	.section-head {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		margin-bottom: 14px;
	}

	.section-more {
		font-size: 12.5px;
		color: var(--gs-muted);
	}

	.latest-scroll {
		width: 100%;
	}

	.latest-row {
		flex-direction: row;
		gap: 14px;
		padding: 2px 2px 8px;
	}

	.latest-item {
		width: 102px;
		flex-shrink: 0;
		flex-direction: column;
	}

	.latest-title {
		font-size: 13px;
		font-weight: 600;
		color: var(--gs-text);
		margin-top: 9px;
		line-height: 1.35;
		display: -webkit-box;
		-webkit-line-clamp: 1;
		-webkit-box-orient: vertical;
		overflow: hidden;
	}

	.latest-author {
		font-size: 11px;
		color: var(--gs-muted);
		margin-top: 3px;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.hot-list {
		background-color: var(--gs-surface);
		border-radius: 18px;
		padding: 6px 16px;
		box-shadow: 0 6px 20px -10px rgba(0, 0, 0, 0.07);
	}

	.hot-row {
		flex-direction: row;
		align-items: center;
		padding: 14px 0;
		border-bottom: 1px solid rgba(var(--gs-text-rgb), 0.06);
	}

	.hot-row:last-child {
		border-bottom-width: 0;
	}

	.hot-rank-badge {
		width: 24px;
		height: 24px;
		border-radius: 7px;
		background-color: var(--gs-surface-2);
		align-items: center;
		justify-content: center;
		margin-right: 12px;
		flex-shrink: 0;
	}

	.hot-rank-top {
		background-color: rgba(var(--gs-accent-rgb), 0.16);
	}

	.hot-rank-num {
		font-size: 12px;
		font-weight: 700;
		color: var(--gs-muted);
	}

	.hot-rank-num-top {
		color: var(--gs-accent);
	}

	.hot-info {
		flex: 1;
		min-width: 0;
		margin-left: 14px;
		flex-direction: column;
	}

	.hot-title {
		font-size: 15px;
		font-weight: 600;
		color: var(--gs-text);
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.hot-author {
		font-size: 12px;
		color: var(--gs-sub);
		margin-top: 4px;
	}

	.hot-meta {
		font-size: 11px;
		color: var(--gs-muted);
		margin-top: 6px;
	}

	.footer {
		padding: 36px 0 18px;
		align-items: center;
	}

	.footer-text {
		font-size: 11.5px;
		color: var(--gs-faint);
		letter-spacing: 0.08em;
	}

	.retry-text {
		font-size: 12px;
		color: var(--gs-text);
	}
</style>
