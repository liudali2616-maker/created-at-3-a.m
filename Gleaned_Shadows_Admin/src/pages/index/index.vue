<template>
	<gs-shell title="数据概览" subtitle="内容运营与书库状态" active="dashboard">
		<view class="gs-page">
			<view class="metric-grid">
				<view class="metric-card">
					<view class="metric-top">
						<text class="metric-label">小说总数</text>
						<view class="metric-icon">
							<gs-icon name="book" :size="16" color="#7b766d"></gs-icon>
						</view>
					</view>
					<text class="metric-value gs-num">{{ formatNumber(overview.novelTotal) }}</text>
					<text class="metric-note">含草稿与已下线作品</text>
				</view>
				<view class="metric-card">
					<view class="metric-top">
						<text class="metric-label">已发布</text>
						<view class="metric-icon metric-icon-gold">
							<gs-icon name="check-circle" :size="16" color="#855c24"></gs-icon>
						</view>
					</view>
					<text class="metric-value accent gs-num">{{ formatNumber(overview.publishedTotal) }}</text>
					<text class="metric-note">读者端当前可见</text>
				</view>
				<view class="metric-card">
					<view class="metric-top">
						<text class="metric-label">章节总数</text>
						<view class="metric-icon">
							<gs-icon name="file-text" :size="16" color="#7b766d"></gs-icon>
						</view>
					</view>
					<text class="metric-value gs-num">{{ formatNumber(overview.chapterTotal) }}</text>
					<text class="metric-note">全站累计章节</text>
				</view>
				<view class="metric-card">
					<view class="metric-top">
						<text class="metric-label">累计阅读</text>
						<view class="metric-icon">
							<gs-icon name="eye" :size="16" color="#7b766d"></gs-icon>
						</view>
					</view>
					<text class="metric-value gs-num">{{ formatNumber(overview.viewTotal) }}</text>
					<text class="metric-note">章节正文打开次数</text>
				</view>
			</view>

			<view class="main-grid">
				<view class="gs-card import-card">
					<view class="card-head">
						<text class="card-title">最近导入</text>
						<view class="card-link" @click="goImport">
							<text class="gs-link">导入新小说</text>
							<gs-icon name="arrow-right" :size="14" color="#855c24"></gs-icon>
						</view>
					</view>
					<view v-if="overview.recentImports.length === 0" class="gs-empty">
						<text class="gs-empty-text">还没有导入记录</text>
					</view>
					<view v-for="item in overview.recentImports" :key="item.id" class="import-row">
						<view class="import-left">
							<text class="import-name">{{ item.fileName }}</text>
							<text class="import-meta gs-num">{{ item.totalChapters }} 章 · {{ formatDate(item.createdAt) }}</text>
						</view>
						<text :class="importBadge(item.status)">{{ importStatusText(item.status) }}</text>
					</view>
				</view>

				<view class="gs-card hot-card">
					<view class="card-head">
						<text class="card-title">热门小说</text>
						<view class="card-link" @click="goNovels">
							<text class="gs-link">全部小说</text>
							<gs-icon name="arrow-right" :size="14" color="#855c24"></gs-icon>
						</view>
					</view>
					<view v-if="overview.hotNovels.length === 0" class="gs-empty">
						<text class="gs-empty-text">暂时还没有已发布作品</text>
					</view>
					<view v-for="(item, index) in overview.hotNovels" :key="item.id" class="hot-row">
						<text :class="index === 0 ? 'hot-rank hot-rank-top gs-num' : 'hot-rank gs-num'">{{ index + 1 }}</text>
						<view class="hot-info">
							<view class="hot-line">
								<text class="hot-title">{{ item.title }}</text>
								<text class="hot-count gs-num">{{ formatNumber(item.viewCount) }} 阅读</text>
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
						<view class="action-icon action-icon-gold">
							<gs-icon name="upload" :size="18" color="#855c24"></gs-icon>
						</view>
						<view class="action-text">
							<text class="action-title">导入小说</text>
							<text class="action-desc">上传 TXT / Markdown 自动分章</text>
						</view>
					</view>
					<view class="action-item" @click="goCreateNovel">
						<view class="action-icon">
							<gs-icon name="pen" :size="18" color="#3d3a35"></gs-icon>
						</view>
						<view class="action-text">
							<text class="action-title">新建小说</text>
							<text class="action-desc">手动录入作品信息与章节</text>
						</view>
					</view>
					<view class="action-item" @click="goCategories">
						<view class="action-icon">
							<gs-icon name="folder" :size="18" color="#3d3a35"></gs-icon>
						</view>
						<view class="action-text">
							<text class="action-title">分类管理</text>
							<text class="action-desc">维护书库分类与前台排序</text>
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
	import gsIcon from '../../components/gs-icon/gs-icon.vue'
	import { getAdmin, requireLogin, request } from '../../common/api'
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
		// 创作端不展示运营数据，直接进入作品列表
		const admin = getAdmin()
		if (admin != null && admin.role === 'CREATOR') {
			uni.redirectTo({ url: '/pages/novels/novels' })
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
		display: grid;
		grid-template-columns: repeat(4, minmax(0, 1fr));
		gap: var(--gs-gap);
		margin-bottom: var(--gs-gap);
	}

	.metric-card {
		padding: var(--gs-card-pad);
		box-sizing: border-box;
		flex-direction: column;
		background-color: var(--paper-card);
		border: 1px solid var(--line);
		border-radius: var(--radius-lg);
		box-shadow: var(--shadow-xs);
		transition: border-color 0.16s ease, box-shadow 0.16s ease;
	}

	.metric-card:hover {
		border-color: var(--line-strong);
		box-shadow: var(--shadow-sm);
	}

	.metric-top {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
	}

	.metric-label {
		font-size: 13px;
		font-weight: 500;
		color: var(--muted);
	}

	.metric-icon {
		width: 32px;
		height: 32px;
		border-radius: 8px;
		background-color: var(--hover-bg);
		align-items: center;
		justify-content: center;
	}

	.metric-icon-gold {
		background-color: var(--gold-soft);
	}

	.metric-value {
		font-size: 30px;
		font-weight: 700;
		color: var(--ink);
		margin-top: 12px;
		line-height: 1.1;
		letter-spacing: -0.02em;
	}

	.accent {
		color: var(--gold-deep);
	}

	.metric-note {
		font-size: 12px;
		color: var(--faint);
		margin-top: 8px;
	}

	.main-grid {
		display: grid;
		grid-template-columns: 1.15fr 1fr;
		gap: var(--gs-gap);
	}

	.import-card,
	.hot-card {
		min-height: 300px;
	}

	.card-head {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		margin-bottom: 10px;
		padding-bottom: 14px;
		border-bottom: 1px solid var(--line);
	}

	.card-title {
		font-size: 15.5px;
		font-weight: 600;
		color: var(--ink);
	}

	.card-link {
		flex-direction: row;
		align-items: center;
		gap: 4px;
		cursor: pointer;
	}

	.import-row {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		padding-top: var(--gs-cell-py);
		padding-bottom: var(--gs-cell-py);
		border-bottom: 1px solid var(--line);
	}

	.import-row:last-child {
		border-bottom-width: 0;
	}

	.import-left {
		flex-direction: column;
		flex: 1;
		min-width: 0;
		margin-right: 12px;
	}

	.import-name {
		font-size: 13.5px;
		color: var(--ink);
		font-weight: 500;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.import-meta {
		font-size: 12px;
		color: var(--faint);
		margin-top: 4px;
	}

	.hot-row {
		flex-direction: row;
		align-items: flex-start;
		padding-top: var(--gs-cell-py);
		padding-bottom: var(--gs-cell-py);
		border-bottom: 1px solid var(--line);
	}

	.hot-row:last-child {
		border-bottom-width: 0;
	}

	.hot-rank {
		width: 24px;
		height: 24px;
		border-radius: 6px;
		background-color: var(--hover-bg);
		font-size: 12px;
		font-weight: 600;
		color: var(--muted);
		text-align: center;
		line-height: 24px;
		margin-right: 12px;
		flex-shrink: 0;
	}

	.hot-rank-top {
		background-color: var(--gold-soft);
		color: var(--gold-deep);
	}

	.hot-info {
		flex: 1;
		min-width: 0;
		flex-direction: column;
	}

	.hot-line {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
	}

	.hot-title {
		font-size: 13.5px;
		color: var(--ink);
		font-weight: 500;
	}

	.hot-count {
		font-size: 12px;
		color: var(--muted);
	}

	.hot-bar-bg {
		height: 4px;
		border-radius: 999px;
		background-color: var(--hover-bg);
		margin-top: 8px;
		overflow: hidden;
		flex-direction: row;
	}

	.hot-bar {
		height: 4px;
		border-radius: 999px;
		background-color: var(--gold);
		transition: width 0.5s ease;
	}

	.hot-author {
		font-size: 12px;
		color: var(--faint);
		margin-top: 6px;
	}

	.action-card {
		margin-top: var(--gs-gap);
	}

	.action-row {
		display: grid;
		grid-template-columns: repeat(3, minmax(0, 1fr));
		gap: var(--gs-gap);
		margin-top: 16px;
	}

	.action-item {
		flex-direction: row;
		align-items: center;
		padding: 16px;
		border: 1px solid var(--line);
		border-radius: var(--radius-md);
		background-color: var(--paper-soft);
		cursor: pointer;
		transition: border-color 0.16s ease, background-color 0.16s ease;
	}

	.action-item:hover {
		border-color: var(--line-strong);
		background-color: var(--hover-bg);
	}

	.action-icon {
		width: 40px;
		height: 40px;
		border-radius: 10px;
		background-color: var(--paper-card);
		border: 1px solid var(--line);
		align-items: center;
		justify-content: center;
		margin-right: 14px;
		flex-shrink: 0;
	}

	.action-icon-gold {
		background-color: var(--gold-soft);
		border-color: var(--gold-soft);
	}

	.action-text {
		flex-direction: column;
	}

	.action-title {
		font-size: 14px;
		font-weight: 600;
		color: var(--ink);
	}

	.action-desc {
		font-size: 12px;
		color: var(--muted);
		margin-top: 3px;
	}

	@media (max-width: 1280px) {
		.metric-grid {
			grid-template-columns: repeat(2, minmax(0, 1fr));
		}

		.main-grid {
			grid-template-columns: 1fr;
		}
	}

	@media (max-width: 760px) {
		.metric-grid,
		.action-row {
			grid-template-columns: 1fr;
		}
	}
</style>
