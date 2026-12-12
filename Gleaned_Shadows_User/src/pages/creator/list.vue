<template>
	<view class="gs-page cr-page" :style="themeStyle">
		<view class="gs-shell">
			<view class="cr-topbar">
				<view class="cr-toptext">
					<text class="cr-kicker">MY STORIES</text>
					<text class="cr-stat">{{ total }} 部作品 · 草稿仅自己可见</text>
				</view>
				<view class="cr-actions">
					<view class="cr-pill" @click="goImport">
						<text class="cr-pill-text">导入</text>
					</view>
					<view class="cr-pill cr-pill-primary" @click="goNew">
						<text class="cr-pill-text cr-pill-text-primary">新建</text>
					</view>
				</view>
			</view>

			<view v-if="!loggedIn" class="cr-panel cr-panel-empty">
				<view class="cr-empty">
					<view class="cr-mark">
						<text class="cr-mark-text gs-serif">页</text>
					</view>
					<text class="cr-empty-title gs-serif">登录后开始创作</text>
					<text class="cr-empty-desc">书架、进度与作品会跟随账号同步</text>
					<view class="cr-cta cr-cta-primary" @click="goMine">
						<text class="cr-cta-text cr-cta-text-primary">去登录</text>
					</view>
				</view>
			</view>

			<block v-else>
				<view class="cr-segment">
					<view
						v-for="(item, idx) in STATUS_OPTIONS"
						:key="item.value"
						:class="statusIndex === idx ? 'cr-seg cr-seg-active' : 'cr-seg'"
						@click="chooseStatus(idx)"
					>
						<text :class="statusIndex === idx ? 'cr-seg-text cr-seg-text-active' : 'cr-seg-text'">{{ item.label }}</text>
					</view>
				</view>

				<view class="cr-body">
					<view v-if="loading && novels.length === 0" class="cr-panel cr-panel-empty">
						<view class="cr-empty">
							<view class="cr-mark">
								<text class="cr-mark-text gs-serif">…</text>
							</view>
							<text class="cr-empty-desc">正在加载作品…</text>
						</view>
					</view>

					<view v-else-if="novels.length === 0" class="cr-panel cr-panel-empty">
					<view class="cr-empty">
						<view class="cr-mark">
							<text class="cr-mark-text gs-serif">页</text>
						</view>
						<text class="cr-empty-title gs-serif">还没有作品</text>
						<text class="cr-empty-desc">新建作品手动写，或导入 TXT 自动分章</text>
						<view class="cr-cta cr-cta-primary" @click="goNew">
							<text class="cr-cta-text cr-cta-text-primary">新建作品</text>
						</view>
						<view class="cr-cta" @click="goImport">
							<text class="cr-cta-text">导入 TXT</text>
						</view>
					</view>
				</view>

				<view v-for="novel in novels" :key="novel.id" class="cr-card">
					<view class="cr-card-main" @click="goChapters(novel)">
						<view class="cr-cover">
							<image v-if="novel.coverUrl && novel.coverUrl.length > 0" class="cr-cover-img" :src="resolveAssetUrl(novel.coverUrl)" mode="aspectFill"></image>
							<text v-else class="cr-cover-text gs-serif">{{ novel.title.substring(0, 1) }}</text>
						</view>
						<view class="cr-info">
							<view class="cr-title-row">
								<text class="cr-title">{{ novel.title }}</text>
								<text :class="statusClass(novel.status)">{{ statusText(novel.status) }}</text>
							</view>
							<text class="cr-meta">{{ novel.chapterCount }} 章 · {{ formatWords(novel.wordCount) }} · {{ formatNumber(novel.viewCount) }} 阅读</text>
							<text class="cr-latest">{{ novel.latestChapterTitle == null ? '还没有章节' : novel.latestChapterTitle }}</text>
						</view>
					</view>
					<view class="cr-card-foot">
						<text class="cr-link" @click="goEdit(novel)">编辑信息</text>
						<text class="cr-link" @click="goChapters(novel)">章节管理</text>
						<text v-if="novel.status === 'PUBLISHED'" class="cr-link" @click="offline(novel)">下线</text>
						<text v-else class="cr-link" @click="publish(novel)">发布</text>
						<text v-if="novel.status !== 'PUBLISHED'" class="cr-link cr-link-danger" @click="remove(novel)">删除</text>
					</view>
				</view>

				<view v-if="hasMore" class="cr-more" @click="loadMore">
					<text class="cr-more-text">{{ loading ? '加载中…' : '加载更多' }}</text>
				</view>
				</view>
			</block>
			<view class="cr-foot"></view>
		</view>
	</view>
</template>

<script setup lang="ts">
	import { computed, ref } from 'vue'
	import { onShow } from '@dcloudio/uni-app'
	import { themeStyle } from '../../stores/theme'
	import { session } from '../../stores/session'
	import { resolveAssetUrl } from '../../common/config'
	import { formatNumber, formatWords } from '../../common/format'
	import {
		deleteMyNovel,
		listMyNovels,
		offlineMyNovel,
		publishMyNovel,
		statusClass,
		statusText
	} from '../../common/creator-api'
	import type { Novel } from '../../common/types'

	const STATUS_OPTIONS = [
		{ label: '全部', value: '' },
		{ label: '已发布', value: 'PUBLISHED' },
		{ label: '草稿', value: 'DRAFT' },
		{ label: '已下线', value: 'OFFLINE' }
	]

	const novels = ref<Novel[]>([])
	const page = ref(1)
	const pages = ref(1)
	const total = ref(0)
	const size = 10
	const statusIndex = ref(0)
	const loading = ref(false)

	const loggedIn = computed(() => session.token.length > 0)
	const hasMore = computed(() => page.value < pages.value)

	onShow(() => {
		if (!loggedIn.value) {
			return
		}
		reload()
	})

	function reload() {
		page.value = 1
		load(true)
	}

	function load(reset: boolean) {
		if (loading.value) {
			return
		}
		loading.value = true
		listMyNovels(page.value, size, '', STATUS_OPTIONS[statusIndex.value].value)
			.then((result) => {
				novels.value = reset ? result.records : novels.value.concat(result.records)
				pages.value = result.pages
				total.value = result.total
			})
			.catch((error: any) => {
				uni.showToast({ title: error.message, icon: 'none' })
			})
			.finally(() => {
				loading.value = false
			})
	}

	function chooseStatus(idx: number) {
		if (statusIndex.value === idx) {
			return
		}
		statusIndex.value = idx
		reload()
	}

	function loadMore() {
		if (!hasMore.value || loading.value) {
			return
		}
		page.value = page.value + 1
		load(false)
	}

	function goMine() {
		uni.switchTab({ url: '/pages/mine/mine' })
	}

	function goNew() {
		uni.navigateTo({ url: '/pages/creator/edit' })
	}

	function goEdit(novel: Novel) {
		uni.navigateTo({ url: '/pages/creator/edit?id=' + novel.id })
	}

	function goChapters(novel: Novel) {
		uni.navigateTo({ url: '/pages/creator/chapters?novelId=' + novel.id })
	}

	function goImport() {
		uni.navigateTo({ url: '/pages/creator/import' })
	}

	function publish(novel: Novel) {
		uni.showModal({
			title: '发布作品',
			content: '发布后读者即可在书库看到《' + novel.title + '》，确定发布吗？',
			success: (res: any) => {
				if (!res.confirm) {
					return
				}
				publishMyNovel(novel.id)
					.then(() => {
						uni.showToast({ title: '已发布', icon: 'success' })
						reload()
					})
					.catch((error: any) => {
						uni.showToast({ title: error.message, icon: 'none' })
					})
			}
		})
	}

	function offline(novel: Novel) {
		uni.showModal({
			title: '下线作品',
			content: '下线后读者将无法继续阅读《' + novel.title + '》，确定下线吗？',
			success: (res: any) => {
				if (!res.confirm) {
					return
				}
				offlineMyNovel(novel.id)
					.then(() => {
						uni.showToast({ title: '已下线', icon: 'success' })
						reload()
					})
					.catch((error: any) => {
						uni.showToast({ title: error.message, icon: 'none' })
					})
			}
		})
	}

	function remove(novel: Novel) {
		uni.showModal({
			title: '删除作品',
			content: '删除后不可恢复，章节会一并清除。确定删除《' + novel.title + '》吗？',
			success: (res: any) => {
				if (!res.confirm) {
					return
				}
				deleteMyNovel(novel.id)
					.then(() => {
						uni.showToast({ title: '已删除', icon: 'success' })
						reload()
					})
					.catch((error: any) => {
						uni.showToast({ title: error.message, icon: 'none' })
					})
			}
		})
	}
</script>

<style>
	.cr-page {
		min-height: 100vh;
	}

	.cr-page .gs-shell {
		flex: 1;
	}

	.cr-body {
		flex: 1;
		width: 100%;
	}

	.cr-topbar {
		flex-direction: row;
		align-items: flex-end;
		justify-content: space-between;
		padding: 10px 0 14px;
	}

	.cr-toptext {
		flex-direction: column;
		flex: 1;
		min-width: 0;
	}

	.cr-kicker {
		font-size: 10px;
		letter-spacing: 3px;
		color: var(--gs-faint);
	}

	.cr-stat {
		font-size: 12px;
		color: var(--gs-sub);
		margin-top: 8px;
	}

	.cr-actions {
		flex-direction: row;
		align-items: center;
		flex-shrink: 0;
	}

	.cr-pill {
		height: 34px;
		padding: 0 16px;
		border-radius: 17px;
		border: 1px solid rgba(var(--gs-text-rgb), 0.16);
		background-color: var(--gs-surface);
		align-items: center;
		justify-content: center;
		margin-left: 8px;
	}

	.cr-pill-primary {
		background-color: var(--gs-accent);
		border-color: var(--gs-accent);
	}

	.cr-pill-text {
		font-size: 12px;
		color: var(--gs-text);
		white-space: nowrap;
	}

	.cr-pill-text-primary {
		color: var(--gs-accent-text);
		font-weight: 600;
	}

	.cr-segment {
		flex-direction: row;
		align-items: center;
		padding: 3px;
		border-radius: 12px;
		background-color: rgba(var(--gs-text-rgb), 0.05);
		margin-bottom: 14px;
	}

	.cr-seg {
		flex: 1;
		height: 32px;
		border-radius: 9px;
		align-items: center;
		justify-content: center;
	}

	.cr-seg-active {
		background-color: var(--gs-surface);
		box-shadow: 0 2px 8px -4px rgba(0, 0, 0, 0.18);
	}

	.cr-seg-text {
		font-size: 12px;
		color: var(--gs-sub);
	}

	.cr-seg-text-active {
		color: var(--gs-text);
		font-weight: 600;
	}

	.cr-panel {
		background-color: var(--gs-surface);
		border: 1px solid rgba(var(--gs-text-rgb), 0.07);
		border-radius: 18px;
		box-shadow: 0 6px 20px -12px rgba(0, 0, 0, 0.18);
	}

	.cr-panel-empty {
		margin-bottom: 8px;
	}

	.cr-empty {
		align-items: center;
		padding: 34px 22px 30px;
	}

	.cr-mark {
		width: 54px;
		height: 54px;
		border-radius: 27px;
		border: 1px solid rgba(var(--gs-accent-rgb), 0.45);
		align-items: center;
		justify-content: center;
		background-color: rgba(var(--gs-accent-rgb), 0.08);
	}

	.cr-mark-text {
		font-size: 22px;
		color: var(--gs-accent);
		line-height: 1;
	}

	.cr-empty-title {
		font-size: 16px;
		font-weight: 600;
		color: var(--gs-text);
		margin-top: 16px;
		letter-spacing: 1px;
	}

	.cr-empty-desc {
		font-size: 12px;
		line-height: 20px;
		color: var(--gs-sub);
		margin-top: 8px;
		text-align: center;
	}

	.cr-cta {
		min-width: 168px;
		height: 42px;
		padding: 0 22px;
		box-sizing: border-box;
		border-radius: 21px;
		border: 1px solid rgba(var(--gs-text-rgb), 0.16);
		background-color: var(--gs-surface);
		align-items: center;
		justify-content: center;
		flex-direction: row;
		margin-top: 18px;
	}

	.cr-cta-primary {
		background-color: var(--gs-accent);
		border-color: var(--gs-accent);
	}

	.cr-cta-text {
		font-size: 13px;
		font-weight: 600;
		color: var(--gs-text);
		white-space: nowrap;
	}

	.cr-cta-text-primary {
		color: var(--gs-accent-text);
	}

	.cr-card {
		background-color: var(--gs-surface);
		border: 1px solid rgba(var(--gs-text-rgb), 0.07);
		border-radius: 16px;
		padding: 14px 16px 4px;
		margin-bottom: 12px;
		box-shadow: 0 6px 20px -16px rgba(0, 0, 0, 0.2);
	}

	.cr-card-main {
		flex-direction: row;
		align-items: center;
	}

	.cr-cover {
		width: 54px;
		height: 72px;
		border-radius: 9px;
		overflow: hidden;
		background-color: rgba(var(--gs-text-rgb), 0.07);
		align-items: center;
		justify-content: center;
		flex-shrink: 0;
	}

	.cr-cover-img {
		width: 54px;
		height: 72px;
	}

	.cr-cover-text {
		font-size: 20px;
		color: var(--gs-accent);
	}

	.cr-info {
		flex: 1;
		min-width: 0;
		margin-left: 14px;
		flex-direction: column;
	}

	.cr-title-row {
		flex-direction: row;
		align-items: center;
	}

	.cr-title {
		font-size: 15px;
		font-weight: 600;
		color: var(--gs-text);
		flex: 1;
		min-width: 0;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.cr-badge {
		font-size: 10px;
		padding: 2px 8px;
		border-radius: 9px;
		margin-left: 8px;
		flex-shrink: 0;
	}

	.cr-badge-green {
		background-color: rgba(90, 160, 110, 0.16);
		color: #3F7A50;
	}

	.cr-badge-gold {
		background-color: rgba(var(--gs-accent-rgb), 0.16);
		color: var(--gs-accent);
	}

	.cr-badge-gray {
		background-color: rgba(var(--gs-text-rgb), 0.08);
		color: var(--gs-muted);
	}

	.cr-meta {
		font-size: 11px;
		color: var(--gs-sub);
		margin-top: 7px;
	}

	.cr-latest {
		font-size: 11px;
		color: var(--gs-faint);
		margin-top: 5px;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.cr-card-foot {
		flex-direction: row;
		align-items: center;
		justify-content: flex-end;
		margin-top: 12px;
		padding-top: 10px;
		border-top: 1px solid rgba(var(--gs-text-rgb), 0.06);
	}

	.cr-link {
		font-size: 12px;
		color: var(--gs-accent);
		margin-left: 18px;
		padding: 3px 0;
	}

	.cr-link-danger {
		color: #C07A6E;
	}

	.cr-more {
		height: 42px;
		border-radius: 12px;
		border: 1px solid rgba(var(--gs-text-rgb), 0.12);
		background-color: var(--gs-surface);
		align-items: center;
		justify-content: center;
		margin-top: 4px;
	}

	.cr-more-text {
		font-size: 12px;
		color: var(--gs-sub);
	}

	.cr-foot {
		height: 28px;
	}
</style>
