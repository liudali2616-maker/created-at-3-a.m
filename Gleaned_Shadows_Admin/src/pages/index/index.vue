<template>
	<gs-shell title="数据概览" subtitle="内容运营状态一览" active="dashboard">
		<view class="gs-page">
			<view class="metric-grid">
				<view class="metric-card">
					<text class="metric-label">小说总数</text>
					<text class="metric-value">{{ formatNumber(overview.novelTotal) }}</text>
					<text class="metric-note">含草稿与已下线</text>
				</view>
				<view class="metric-card">
					<text class="metric-label">已发布</text>
					<text class="metric-value accent">{{ formatNumber(overview.publishedTotal) }}</text>
					<text class="metric-note">读者可见作品</text>
				</view>
				<view class="metric-card">
					<text class="metric-label">章节总数</text>
					<text class="metric-value">{{ formatNumber(overview.chapterTotal) }}</text>
					<text class="metric-note">全站累计章节</text>
				</view>
				<view class="metric-card">
					<text class="metric-label">累计阅读</text>
					<text class="metric-value">{{ formatNumber(overview.viewTotal) }}</text>
					<text class="metric-note">浏览量统计</text>
				</view>
			</view>

			<view class="main-grid">
				<view class="gs-card import-card">
					<view class="card-head">
						<text class="card-title">最近导入</text>
						<view class="card-link" @click="goImport">
							<text class="gs-link">导入新小说 →</text>
						</view>
					</view>
					<view v-if="overview.recentImports.length === 0" class="gs-empty">
						<text class="gs-empty-text">还没有导入记录</text>
					</view>
					<view v-for="item in overview.recentImports" :key="item.id" class="import-row">
						<view class="import-left">
							<text class="import-name">{{ item.fileName }}</text>
							<text class="import-meta">{{ item.totalChapters }} 章 · {{ formatDate(item.createdAt) }}</text>
						</view>
						<text :class="importBadge(item.status)">{{ importStatusText(item.status) }}</text>
					</view>
				</view>

				<view class="gs-card hot-card">
					<view class="card-head">
						<text class="card-title">热门小说</text>
						<view class="card-link" @click="goNovels">
							<text class="gs-link">全部小说 →</text>
						</view>
					</view>
					<view v-if="overview.hotNovels.length === 0" class="gs-empty">
						<text class="gs-empty-text">暂时还没有已发布作品</text>
					</view>
					<view v-for="(item, index) in overview.hotNovels" :key="item.id" class="hot-row">
						<text class="hot-rank">{{ index + 1 }}</text>
						<view class="hot-info">
							<view class="hot-line">
								<text class="hot-title">{{ item.title }}</text>
								<text class="hot-count">{{ formatNumber(item.viewCount) }} 阅读</text>
							</view>
							<view class="hot-bar-bg">
								<view class="hot-bar" :style="{ width: hotWidth(item.viewCount) }"></view>
							</view>
							<text class="hot-author">{{ item.authorName }}</text>
						</view>
					</view>
				</view>
			</view>

			<view class="gs-card action-card">
				<text class="card-title">快捷操作</text>
				<view class="action-row">
					<view class="action-item" @click="goImport">
						<text class="action-icon">入</text>
						<view class="action-text">
							<text class="action-title">导入小说</text>
							<text class="action-desc">TXT / Markdown 自动分章</text>
						</view>
					</view>
					<view class="action-item" @click="goCreateNovel">
						<text class="action-icon action-icon-outline">写</text>
						<view class="action-text">
							<text class="action-title">新建小说</text>
							<text class="action-desc">手动创建与章节管理</text>
						</view>
					</view>
					<view class="action-item" @click="goCategories">
						<text class="action-icon action-icon-outline">类</text>
						<view class="action-text">
							<text class="action-title">分类管理</text>
							<text class="action-desc">维护书库分类与排序</text>
						</view>
					</view>
				</view>
			</view>
		</view>
	</gs-shell>
</template>

<script setup lang="ts">
	import { ref } from 'vue'
	import { onShow } from '@dcloudio/uni-app'
	import { requireLogin, request } from '../../common/api'
	import { formatDate, formatNumber, importStatusText } from '../../common/format'
	import type { StatsOverview } from '../../common/types'

	const overview = ref<StatsOverview>({
		novelTotal: 0,
		publishedTotal: 0,
		chapterTotal: 0,
		viewTotal: 0,
		recentImports: [],
		hotNovels: []
	})

	onShow(() => {
		if (!requireLogin()) {
			return
		}
		load()
	})

	function load() {
		request<StatsOverview>('GET', '/admin/v1/stats/overview')
			.then((data) => {
				overview.value = data
			})
			.catch((error: any) => {
				uni.showToast({ title: error.message, icon: 'none' })
			})
	}

	function importBadge(status: string): string {
		if (status === 'SUCCESS') {
			return 'gs-badge gs-badge-green'
		}
		if (status === 'FAILED') {
			return 'gs-badge gs-badge-red'
		}
		return 'gs-badge gs-badge-gold'
	}

	function hotWidth(viewCount: number): string {
		let max = 1
		overview.value.hotNovels.forEach((item: any) => {
			if (item.viewCount > max) {
				max = item.viewCount
			}
		})
		const pct = max === 0 ? 4 : Math.max(4, Math.round(viewCount * 100 / max))
		return pct.toString() + '%'
	}

	function goImport() {
		uni.redirectTo({ url: '/pages/import/import' })
	}

	function goNovels() {
		uni.redirectTo({ url: '/pages/novels/novels' })
	}

	function goCreateNovel() {
		uni.redirectTo({ url: '/pages/novel-edit/novel-edit' })
	}

	function goCategories() {
		uni.redirectTo({ url: '/pages/categories/categories' })
	}
</script>

<style>
	.metric-grid {
		flex-direction: row;
		margin-bottom: 20px;
	}

	.metric-card {
		flex: 1;
		background-color: #ffffff;
		border-width: 1px;
		border-style: solid;
		border-color: #e7e2d8;
		border-radius: 12px;
		padding: 20px;
		margin-right: 14px;
		flex-direction: column;
	}

	.metric-label {
		font-size: 12px;
		color: #8f887b;
	}

	.metric-value {
		font-size: 30px;
		font-weight: 700;
		color: #1d1b17;
		margin-top: 10px;
	}

	.accent {
		color: #8a6420;
	}

	.metric-note {
		font-size: 11px;
		color: #b3ab9d;
		margin-top: 8px;
	}

	.main-grid {
		flex-direction: row;
	}

	.import-card {
		flex: 1.2;
		margin-right: 16px;
	}

	.hot-card {
		flex: 1;
	}

	.card-head {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		margin-bottom: 16px;
	}

	.card-title {
		font-size: 15px;
		font-weight: 700;
		color: #1d1b17;
	}

	.card-link {
		padding: 4px;
	}

	.import-row {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		padding-top: 12px;
		padding-bottom: 12px;
		border-bottom-width: 1px;
		border-bottom-style: solid;
		border-bottom-color: #f1ede4;
	}

	.import-left {
		flex-direction: column;
		flex: 1;
		margin-right: 10px;
	}

	.import-name {
		font-size: 13px;
		color: #3a352d;
	}

	.import-meta {
		font-size: 11px;
		color: #a39b8e;
		margin-top: 4px;
	}

	.hot-row {
		flex-direction: row;
		align-items: flex-start;
		margin-bottom: 16px;
	}

	.hot-rank {
		width: 22px;
		height: 22px;
		border-radius: 6px;
		background-color: #f6ecd8;
		color: #8a6420;
		font-size: 12px;
		text-align: center;
		line-height: 22px;
		margin-right: 10px;
	}

	.hot-info {
		flex: 1;
		flex-direction: column;
	}

	.hot-line {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
	}

	.hot-title {
		font-size: 13px;
		color: #3a352d;
	}

	.hot-count {
		font-size: 11px;
		color: #a39b8e;
	}

	.hot-bar-bg {
		height: 6px;
		border-radius: 3px;
		background-color: #f1ede4;
		margin-top: 8px;
		flex-direction: row;
	}

	.hot-bar {
		height: 6px;
		border-radius: 3px;
		background-color: #c8a96e;
	}

	.hot-author {
		font-size: 11px;
		color: #b3ab9d;
		margin-top: 6px;
	}

	.action-card {
		margin-top: 20px;
	}

	.action-row {
		flex-direction: row;
		margin-top: 16px;
	}

	.action-item {
		flex: 1;
		flex-direction: row;
		align-items: center;
		border-width: 1px;
		border-style: solid;
		border-color: #ece6da;
		border-radius: 10px;
		padding: 16px;
		margin-right: 14px;
		background-color: #fffdf9;
	}

	.action-icon {
		width: 40px;
		height: 40px;
		border-radius: 10px;
		background-color: #1d1b17;
		color: #f2e9d8;
		font-size: 16px;
		text-align: center;
		line-height: 40px;
		margin-right: 12px;
	}

	.action-icon-outline {
		background-color: #f6ecd8;
		color: #8a6420;
	}

	.action-text {
		flex-direction: column;
	}

	.action-title {
		font-size: 14px;
		font-weight: 600;
		color: #1d1b17;
	}

	.action-desc {
		font-size: 11px;
		color: #a39b8e;
		margin-top: 5px;
	}
</style>
