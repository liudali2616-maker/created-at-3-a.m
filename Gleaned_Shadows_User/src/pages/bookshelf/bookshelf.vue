<template>
	<view class="gs-page" :style="[PAGE_TOP_STYLE, themeStyle]">
		<view class="gs-shell">
			<view class="page-head">
				<text class="page-title gs-serif">书架</text>
				<text class="page-sub">把喜欢的故事，留在夜里</text>
			</view>

			<view v-if="!loggedIn" class="guest-card">
				<view class="guest-emblem">
					<text class="guest-emblem-text gs-serif">拾</text>
				</view>
				<text class="guest-eyebrow">READER · 书架</text>
				<text class="guest-title gs-serif">把喜欢的故事，留在夜里</text>
				<text class="guest-desc">登录后收藏与阅读进度会自动同步，换一台设备也能接着读。</text>
				<view class="guest-benefits">
					<view class="guest-benefit">
						<view class="guest-dot"></view>
						<text class="guest-benefit-text">收藏的作品不会丢</text>
					</view>
					<view class="guest-benefit">
						<view class="guest-dot"></view>
						<text class="guest-benefit-text">阅读进度云端同步</text>
					</view>
					<view class="guest-benefit">
						<view class="guest-dot"></view>
						<text class="guest-benefit-text">回到上次读到的那一页</text>
					</view>
				</view>
				<view class="guest-login" @click="loginVisible = true">
					<text class="guest-login-text">微信一键登录</text>
				</view>
				<view class="guest-link" @click="goLibrary">
					<text class="guest-link-text">先随便逛逛 ›</text>
				</view>
			</view>

			<template v-else>
				<view v-if="loading" class="gs-mt8">
					<gs-skeleton :count="3"></gs-skeleton>
				</view>

				<view v-else-if="errorText.length > 0" class="gs-empty">
					<text class="gs-empty-title">书架暂时打不开</text>
					<text class="gs-empty-text">{{ errorText }}</text>
					<view class="gs-btn gs-btn-sm gs-mt16" @click="load">
						<text class="retry-text">重试</text>
					</view>
				</view>

				<view v-else-if="items.length === 0" class="gs-empty">
					<text class="gs-empty-title">书架还空着</text>
					<text class="gs-empty-text">把喜欢的作品加入书架，夜里接着读</text>
					<view class="gs-btn gs-btn-sm gs-mt16" @click="goLibrary">
						<text class="retry-text">去书库</text>
					</view>
				</view>

				<view v-else class="shelf-list">
					<view v-for="item in items" :key="item.novel.id" class="shelf-row" @click="openNovel(item)">
						<gs-book-cover :title="item.novel.title" :author="item.novel.authorName" :cover-url="item.novel.coverUrl" size="md"></gs-book-cover>
						<view class="shelf-info">
							<text class="shelf-title">{{ item.novel.title }}</text>
							<text class="shelf-author">{{ item.novel.authorName }}</text>
							<text class="shelf-progress">{{ item.progressText }}</text>
							<view class="shelf-track">
								<view class="shelf-fill" :style="{ width: item.percent + '%' }"></view>
							</view>
							<view class="shelf-actions">
								<text class="shelf-read" @click.stop="read(item)">继续阅读</text>
								<text class="shelf-remove" @click.stop="remove(item)">移出</text>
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
	import { onShow } from '@dcloudio/uni-app'
	import gsBookCover from '../../components/gs-book-cover/gs-book-cover.vue'
	import gsLoginSheet from '../../components/gs-login-sheet/gs-login-sheet.vue'
	import gsSkeleton from '../../components/gs-skeleton/gs-skeleton.vue'
	import { request } from '../../common/api'
	import { loadProgress } from '../../common/storage'
	import { PAGE_TOP_STYLE } from '../../common/layout'
	import { themeStyle } from '../../stores/theme'
	import { session } from '../../stores/session'
	import type { Novel } from '../../common/types'

	interface ShelfItem {
		novel: Novel
		progressText: string
		percent: number
		chapterId: string
	}

	const items = ref<ShelfItem[]>([])
	const loading = ref(false)
	const errorText = ref('')
	const loginVisible = ref(false)

	const loggedIn = computed(() => session.token.length > 0)

	onShow(() => {
		if (loggedIn.value) {
			load()
			return
		}
		// 未登录或会话已失效：清掉残留的书架数据，保证与「我的」登录态一致
		items.value = []
		errorText.value = ''
	})

	function load() {
		loading.value = true
		errorText.value = ''
		request<any[]>('GET', '/api/v1/bookshelf')
			.then((list) => {
				items.value = list.map((raw: any) => {
					const novel = raw.novel as Novel
					const progress = loadProgress(novel.id)
					const readSeq = raw.lastChapterSeq == null ? 0 : raw.lastChapterSeq
					const percent = novel.chapterCount === 0 ? 0 : Math.round((readSeq / novel.chapterCount) * 100)
					return {
						novel: novel,
						chapterId: raw.lastChapterId == null ? '' : raw.lastChapterId,
						progressText: readSeq === 0 ? '尚未开始' : '读到第 ' + readSeq + ' 章',
						percent: percent
					}
				})
			})
			.catch((error: any) => {
				errorText.value = error.message
			})
			.finally(() => {
				loading.value = false
			})
	}

	function onLoginSuccess() {
		loginVisible.value = false
		load()
	}

	function openNovel(item: ShelfItem) {
		uni.navigateTo({ url: '/pages/novel-detail/novel-detail?id=' + item.novel.id })
	}

	function read(item: ShelfItem) {
		if (item.chapterId.length > 0) {
			uni.navigateTo({ url: '/pages/reader/reader?novelId=' + item.novel.id + '&chapterId=' + item.chapterId })
			return
		}
		openNovel(item)
	}

	function remove(item: ShelfItem) {
		uni.showModal({
			title: '移出书架',
			content: '确定把《' + item.novel.title + '》移出书架吗？',
			success: (res: any) => {
				if (!res.confirm) {
					return
				}
				request<any>('DELETE', '/api/v1/bookshelf/' + item.novel.id)
					.then(() => {
						items.value = items.value.filter((current: ShelfItem) => current.novel.id !== item.novel.id)
					})
					.catch((error: any) => {
						uni.showToast({ title: error.message, icon: 'none' })
					})
			}
		})
	}

	function goLibrary() {
		uni.switchTab({ url: '/pages/library/library' })
	}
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

	.guest-card {
		background-color: var(--gs-surface);
		background-image: linear-gradient(165deg, var(--gs-surface) 0%, var(--gs-bg) 100%);
		border: 1px solid rgba(var(--gs-accent-rgb), 0.22);
		border-radius: 18px;
		padding: 32px 24px 24px;
		flex-direction: column;
		align-items: center;
		margin-top: 12px;
	}

	.guest-emblem {
		width: 56px;
		height: 56px;
		border-radius: 28px;
		border: 1px solid rgba(var(--gs-accent-rgb), 0.45);
		background-color: rgba(var(--gs-accent-rgb), 0.1);
		align-items: center;
		justify-content: center;
	}

	.guest-emblem-text {
		font-size: 22px;
		color: var(--gs-accent);
	}

	.guest-eyebrow {
		font-size: 9px;
		letter-spacing: 3px;
		color: rgba(var(--gs-accent-rgb), 0.8);
		margin-top: 18px;
	}

	.guest-title {
		font-size: 18px;
		font-weight: 700;
		color: var(--gs-text);
		letter-spacing: 1px;
		text-align: center;
		margin-top: 10px;
	}

	.guest-desc {
		font-size: 12px;
		line-height: 20px;
		color: var(--gs-sub);
		margin-top: 10px;
		text-align: center;
	}

	.guest-benefits {
		width: 100%;
		flex-direction: column;
		margin-top: 20px;
		padding-top: 18px;
		border-top: 1px solid rgba(var(--gs-text-rgb), 0.08);
	}

	.guest-benefit {
		flex-direction: row;
		align-items: center;
		margin-bottom: 10px;
	}

	.guest-dot {
		width: 4px;
		height: 4px;
		border-radius: 2px;
		background-color: var(--gs-accent);
		margin-right: 10px;
	}

	.guest-benefit-text {
		font-size: 12px;
		color: var(--gs-sub);
	}

	.guest-login {
		width: 100%;
		height: 46px;
		border-radius: 23px;
		align-items: center;
		justify-content: center;
		margin-top: 22px;
		background-color: var(--gs-accent);
		background-image: linear-gradient(135deg, rgba(255, 255, 255, 0.24) 0%, rgba(255, 255, 255, 0) 48%, rgba(0, 0, 0, 0.12) 100%);
		box-shadow: 0 10px 22px rgba(var(--gs-accent-rgb), 0.16);
	}

	.guest-login-text {
		font-size: 15px;
		font-weight: 600;
		color: var(--gs-accent-text);
		letter-spacing: 2px;
	}

	.guest-link {
		margin-top: 14px;
		padding: 6px;
	}

	.guest-link-text {
		font-size: 11px;
		color: var(--gs-muted);
		letter-spacing: 1px;
	}

	.shelf-list {
		flex-direction: column;
		margin-top: 8px;
	}

	.shelf-row {
		flex-direction: row;
		padding: 14px 0;
		border-bottom: 1px solid rgba(var(--gs-text-rgb), 0.08);
	}

	.shelf-info {
		flex: 1;
		flex-direction: column;
		margin-left: 14px;
	}

	.shelf-title {
		font-size: 15px;
		font-weight: 600;
		color: var(--gs-text);
	}

	.shelf-author {
		font-size: 10px;
		color: var(--gs-sub);
		margin-top: 4px;
	}

	.shelf-progress {
		font-size: 10px;
		color: var(--gs-accent);
		margin-top: 8px;
	}

	.shelf-track {
		height: 3px;
		border-radius: 2px;
		background-color: rgba(var(--gs-text-rgb), 0.12);
		margin-top: 8px;
	}

	.shelf-fill {
		height: 3px;
		border-radius: 2px;
		background-color: var(--gs-accent);
	}

	.shelf-actions {
		flex-direction: row;
		align-items: center;
		margin-top: 12px;
	}

	.shelf-read {
		font-size: 12px;
		color: var(--gs-accent);
		margin-right: 16px;
	}

	.shelf-remove {
		font-size: 11px;
		color: var(--gs-muted);
	}

	.retry-text {
		font-size: 12px;
		color: var(--gs-text);
	}
</style>
