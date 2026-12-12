<template>
	<view class="gs-page" :style="[PAGE_TOP_STYLE, themeStyle]">
		<view class="gs-shell">
			<view class="search-bar" :style="CAPSULE_AVOID_STYLE">
				<view class="back" @click="back">
					<text class="back-icon">‹</text>
				</view>
				<view class="input-wrap">
					<text class="search-icon">⌕</text>
					<input class="search-input" v-model="keyword" placeholder="搜索书名、作者" placeholder-class="input-placeholder" confirm-type="search" @input="onInput" @confirm="doSearch" />
				</view>
				<text class="search-btn" @click="doSearch">搜索</text>
			</view>

			<view v-if="!searched" class="gs-mt24">
				<text class="gs-section-title gs-serif">大家都在搜</text>
				<view class="hot-words">
					<view v-for="word in hotWords" :key="word" class="hot-word" @click="pickWord(word)">
						<text class="hot-word-text">{{ word }}</text>
					</view>
				</view>
				<view class="tip-card gs-mt24">
					<text class="tip-text">输入 1–30 个字，可以搜书名、作者或故事关键词。</text>
				</view>
			</view>

			<view v-else-if="loading" class="gs-mt16">
				<gs-skeleton :count="3"></gs-skeleton>
			</view>

			<view v-else-if="errorText.length > 0" class="gs-empty">
				<text class="gs-empty-title">搜索失败了</text>
				<text class="gs-empty-text">{{ errorText }}</text>
				<view class="gs-btn gs-btn-sm gs-mt16" @click="doSearch">
					<text class="retry-text">重试</text>
				</view>
			</view>

			<view v-else-if="results.length === 0" class="gs-empty">
				<text class="gs-empty-title">没有找到「{{ keyword.trim() }}」</text>
				<text class="gs-empty-text">换个关键词，或者去书库随便翻翻</text>
				<view class="gs-btn gs-btn-sm gs-mt16" @click="goLibrary">
					<text class="retry-text">去书库</text>
				</view>
			</view>

			<view v-else class="result-list">
				<text class="result-count">找到 {{ total }} 本</text>
				<view v-for="item in results" :key="item.id" class="result-row" @click="openNovel(item)">
					<gs-book-cover :title="item.title" :author="item.authorName" :cover-url="item.coverUrl" size="sm"></gs-book-cover>
					<view class="result-info">
						<text class="result-title">{{ item.title }}</text>
						<text class="result-author">{{ item.authorName }}</text>
						<text class="result-summary">{{ item.summary }}</text>
						<text class="result-meta">{{ item.chapterCount }} 章 · {{ formatWords(item.wordCount) }}</text>
					</view>
				</view>
			</view>
		</view>
	</view>
</template>

<script setup lang="ts">
	import { ref } from 'vue'
	import { onLoad } from '@dcloudio/uni-app'
	import gsBookCover from '../../components/gs-book-cover/gs-book-cover.vue'
	import gsSkeleton from '../../components/gs-skeleton/gs-skeleton.vue'
	import { request } from '../../common/api'
	import { formatWords } from '../../common/format'
	import { CAPSULE_AVOID_STYLE, PAGE_TOP_STYLE } from '../../common/layout'
	import { themeStyle } from '../../stores/theme'
	import type { Novel, PageResult } from '../../common/types'

	const keyword = ref('')
	const results = ref<Novel[]>([])
	const total = ref(0)
	const searched = ref(false)
	const loading = ref(false)
	const errorText = ref('')
	const hotWords = ['悬疑', '雨夜', '书店', '失踪', '城市', '旧照片', '推理', '治愈']

	let debounceTimer: any = null

	onLoad(() => {
	})

	function onInput() {
		if (debounceTimer != null) {
			clearTimeout(debounceTimer)
		}
		debounceTimer = setTimeout(() => {
			if (keyword.value.trim().length > 0) {
				doSearch()
			} else {
				searched.value = false
				results.value = []
				errorText.value = ''
			}
		}, 300)
	}

	function pickWord(word: string) {
		keyword.value = word
		doSearch()
	}

	function doSearch() {
		const safe = keyword.value.trim()
		if (safe.length === 0) {
			uni.showToast({ title: '请输入关键词', icon: 'none' })
			return
		}
		if (safe.length > 30) {
			uni.showToast({ title: '关键词最多 30 字', icon: 'none' })
			return
		}
		searched.value = true
		loading.value = true
		errorText.value = ''
		request<PageResult<Novel>>('GET', '/api/v1/novels?page=1&size=20&keyword=' + encodeURIComponent(safe))
			.then((result) => {
				results.value = result.records
				total.value = result.total
			})
			.catch((error: any) => {
				errorText.value = error.message
			})
			.finally(() => {
				loading.value = false
			})
	}

	function back() {
		uni.navigateBack({
			fail: () => {
				uni.switchTab({ url: '/pages/home/home' })
			}
		})
	}

	function goLibrary() {
		uni.switchTab({ url: '/pages/library/library' })
	}

	function openNovel(novel: Novel) {
		uni.navigateTo({ url: '/pages/novel-detail/novel-detail?id=' + novel.id })
	}
</script>

<style>
	.search-bar {
		flex-direction: row;
		align-items: center;
		padding: 14px 0 6px;
	}

	.back {
		width: 30px;
		height: 34px;
		justify-content: center;
	}

	.back-icon {
		font-size: 26px;
		color: var(--gs-text);
		line-height: 30px;
	}

	.input-wrap {
		flex: 1;
		flex-direction: row;
		align-items: center;
		height: 36px;
		border-radius: 18px;
		background-color: var(--gs-surface);
		border: 1px solid rgba(var(--gs-text-rgb), 0.14);
		padding: 0 12px;
	}

	.search-icon {
		font-size: 15px;
		color: var(--gs-sub);
		margin-right: 6px;
	}

	.search-input {
		flex: 1;
		height: 34px;
		font-size: 13px;
		color: var(--gs-text);
	}

	.input-placeholder {
		color: var(--gs-muted);
	}

	.search-btn {
		font-size: 13px;
		color: var(--gs-accent);
		margin-left: 12px;
		font-weight: 600;
	}

	.hot-words {
		flex-direction: row;
		flex-wrap: wrap;
		margin-top: 14px;
	}

	.hot-word {
		padding: 7px 14px;
		border-radius: 16px;
		background-color: var(--gs-surface);
		border: 1px solid rgba(var(--gs-text-rgb), 0.12);
		margin-right: 10px;
		margin-bottom: 10px;
	}

	.hot-word-text {
		font-size: 12px;
		color: var(--gs-sub);
	}

	.tip-card {
		background-color: rgba(var(--gs-accent-rgb), 0.08);
		border: 1px solid rgba(var(--gs-accent-rgb), 0.22);
		border-radius: 12px;
		padding: 14px;
	}

	.tip-text {
		font-size: 11px;
		line-height: 18px;
		color: var(--gs-accent);
	}

	.result-list {
		flex-direction: column;
		margin-top: 16px;
	}

	.result-count {
		font-size: 10px;
		color: var(--gs-muted);
		margin-bottom: 8px;
	}

	.result-row {
		flex-direction: row;
		padding: 12px 0;
		border-bottom: 1px solid rgba(var(--gs-text-rgb), 0.08);
	}

	.result-info {
		flex: 1;
		flex-direction: column;
		margin-left: 14px;
	}

	.result-title {
		font-size: 15px;
		color: var(--gs-text);
		font-weight: 600;
	}

	.result-author {
		font-size: 10px;
		color: var(--gs-sub);
		margin-top: 4px;
	}

	.result-summary {
		font-size: 11px;
		line-height: 17px;
		color: var(--gs-muted);
		margin-top: 6px;
		max-height: 34px;
		overflow: hidden;
	}

	.result-meta {
		font-size: 10px;
		color: var(--gs-accent);
		margin-top: 6px;
	}

	.retry-text {
		font-size: 12px;
		color: var(--gs-text);
	}
</style>
