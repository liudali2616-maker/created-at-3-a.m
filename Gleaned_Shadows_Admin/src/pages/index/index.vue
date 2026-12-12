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
						<view class="card-heading">
							<text class="card-kicker">RECENT IMPORTS / 01</text>
							<text class="card-title">最近导入</text>
						</view>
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
						<view class="card-heading">
							<text class="card-kicker">TRENDING NOW / 02</text>
							<text class="card-title">热门小说</text>
						</view>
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
				<view class="card-heading">
					<text class="card-kicker">QUICK ACTIONS / 03</text>
					<text class="card-title">快捷操作</text>
				</view>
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
		display: grid;
		grid-template-columns: repeat(4, minmax(0, 1fr));
		gap: 16px;
		margin-bottom: 16px;
	}

	.metric-card {
		position: relative;
		overflow: hidden;
		min-height: 154px;
		padding: 24px 22px 20px;
		box-sizing: border-box;
		flex-direction: column;
		background: linear-gradient(160deg, #fffdf8, #faf5ea);
		border-width: 1px;
		border-style: solid;
		border-color: var(--line);
		border-radius: 6px;
		box-shadow:
			inset 0 1px 0 rgba(255, 255, 255, 0.9),
			inset 0 2px 0 rgba(198, 161, 94, 0.32),
			0 24px 44px -40px rgba(22, 19, 14, 0.55);
		transition: transform 0.22s ease, border-color 0.22s ease, box-shadow 0.22s ease;
	}

	.metric-card:hover {
		transform: translateY(-3px);
		border-color: rgba(198, 161, 94, 0.48);
		box-shadow:
			inset 0 1px 0 rgba(255, 255, 255, 0.9),
			inset 0 2px 0 rgba(198, 161, 94, 0.55),
			0 30px 50px -38px rgba(22, 19, 14, 0.55);
	}

	.metric-card::after {
		position: absolute;
		right: 16px;
		top: 10px;
		font-family: var(--font-display);
		font-size: 38px;
		line-height: 1;
		color: rgba(198, 161, 94, 0.16);
	}

	.metric-card:nth-child(1)::after {
		content: "01";
	}

	.metric-card:nth-child(2)::after {
		content: "02";
	}

	.metric-card:nth-child(3)::after {
		content: "03";
	}

	.metric-card:nth-child(4)::after {
		content: "04";
	}

	.metric-label {
		font-family: var(--font-mono);
		font-size: 9px;
		color: var(--muted);
		letter-spacing: 1.6px;
		text-transform: uppercase;
	}

	.metric-value {
		font-family: var(--font-display);
		font-variant-numeric: tabular-nums;
		font-size: 42px;
		font-weight: 700;
		color: var(--ink);
		margin-top: 18px;
		line-height: 1;
		letter-spacing: -0.02em;
	}

	.accent {
		color: var(--gold-deep);
	}

	.metric-note {
		font-size: 10px;
		color: #a39b8e;
		margin-top: 14px;
		letter-spacing: 0.04em;
	}

	.main-grid {
		display: grid;
		grid-template-columns: 1.15fr 1fr;
		gap: 16px;
	}

	.import-card,
	.hot-card {
		min-height: 318px;
	}

	.card-head {
		flex-direction: row;
		align-items: flex-start;
		justify-content: space-between;
		margin-bottom: 8px;
		padding-bottom: 14px;
		border-bottom-width: 1px;
		border-bottom-style: solid;
		border-bottom-color: var(--line);
	}

	.card-heading {
		flex-direction: column;
	}

	.card-kicker {
		font-family: var(--font-mono);
		font-size: 8px;
		color: var(--gold-deep);
		letter-spacing: 2px;
		margin-bottom: 6px;
	}

	.card-title {
		font-family: var(--font-display);
		font-size: 19px;
		font-weight: 700;
		color: var(--ink);
		letter-spacing: 0.03em;
	}

	.card-link {
		padding-top: 4px;
	}

	.import-row {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		padding-top: 15px;
		padding-bottom: 15px;
		border-bottom-width: 1px;
		border-bottom-style: solid;
		border-bottom-color: rgba(22, 19, 14, 0.06);
	}

	.import-row:last-child {
		border-bottom-width: 0;
	}

	.import-left {
		flex-direction: column;
		flex: 1;
		margin-right: 10px;
	}

	.import-name {
		font-size: 13px;
		color: #3a352d;
		font-weight: 500;
	}

	.import-meta {
		font-family: var(--font-mono);
		font-size: 9px;
		color: #a39b8e;
		margin-top: 5px;
		letter-spacing: 0.04em;
	}

	.hot-row {
		flex-direction: row;
		align-items: flex-start;
		padding-top: 14px;
		padding-bottom: 14px;
		border-bottom-width: 1px;
		border-bottom-style: solid;
		border-bottom-color: rgba(22, 19, 14, 0.06);
	}

	.hot-row:last-child {
		border-bottom-width: 0;
	}

	.hot-rank {
		width: 34px;
		font-family: var(--font-display);
		font-size: 24px;
		color: rgba(198, 161, 94, 0.55);
		line-height: 1;
		margin-right: 12px;
	}

	.hot-row:first-child .hot-rank {
		color: var(--gold-deep);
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
		font-weight: 500;
	}

	.hot-count {
		font-family: var(--font-mono);
		font-size: 9px;
		color: #a39b8e;
		letter-spacing: 0.04em;
	}

	.hot-bar-bg {
		height: 2px;
		background-color: rgba(22, 19, 14, 0.08);
		margin-top: 9px;
		flex-direction: row;
	}

	.hot-bar {
		height: 2px;
		background-color: var(--gold);
		transition: width 0.6s ease;
	}

	.hot-author {
		font-size: 10px;
		color: #b3ab9d;
		margin-top: 7px;
		letter-spacing: 0.04em;
	}

	.action-card {
		margin-top: 16px;
	}

	.action-row {
		display: grid;
		grid-template-columns: repeat(3, minmax(0, 1fr));
		gap: 12px;
		margin-top: 18px;
	}

	.action-item {
		flex-direction: row;
		align-items: center;
		padding: 18px 16px;
		border-width: 1px;
		border-style: solid;
		border-color: var(--line);
		border-radius: 4px;
		background-color: rgba(255, 255, 255, 0.38);
		transition: border-color 0.2s ease, background-color 0.2s ease, transform 0.2s ease;
	}

	.action-item:hover {
		border-color: rgba(198, 161, 94, 0.5);
		background-color: rgba(198, 161, 94, 0.06);
		transform: translateY(-1px);
	}

	.action-icon {
		width: 38px;
		height: 38px;
		border-width: 1px;
		border-style: solid;
		border-color: rgba(198, 161, 94, 0.45);
		color: var(--gold-deep);
		font-family: var(--font-display);
		font-size: 16px;
		align-items: center;
		justify-content: center;
		margin-right: 13px;
		background-color: rgba(198, 161, 94, 0.06);
	}

	.action-icon-outline {
		background-color: transparent;
		color: var(--ink-soft);
		border-color: var(--line-strong);
	}

	.action-text {
		flex-direction: column;
	}

	.action-title {
		font-size: 13px;
		font-weight: 600;
		color: var(--ink);
		letter-spacing: 0.02em;
	}

	.action-desc {
		font-size: 10px;
		color: #a39b8e;
		margin-top: 5px;
		letter-spacing: 0.03em;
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
		.metric-grid {
			grid-template-columns: 1fr;
		}

		.action-row {
			grid-template-columns: 1fr;
		}
	}
</style>
