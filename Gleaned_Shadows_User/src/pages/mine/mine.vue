<template>
	<view class="gs-page" :style="[PAGE_TOP_STYLE, themeStyle]">
		<view class="gs-shell">
			<view class="page-head">
				<text class="page-title gs-serif">我的</text>
				<text class="page-sub">在深夜，和故事待在一起</text>
			</view>

			<view v-if="!loggedIn" class="user-card guest" @click="loginVisible = true">
				<view class="avatar avatar-guest">
					<text class="avatar-text">夜</text>
				</view>
				<view class="user-info">
					<text class="user-name">未登录</text>
					<text class="user-desc">点击登录，收藏与进度即可同步</text>
				</view>
				<text class="user-arrow">›</text>
			</view>

			<view v-else class="user-card">
				<view class="avatar">
					<image v-if="avatarUrl.length > 0" class="avatar-img" :src="avatarUrl" mode="aspectFill"></image>
					<text v-else class="avatar-text">{{ nickname.substring(0, 1) }}</text>
				</view>
				<view class="user-info">
					<text class="user-name">{{ nickname }}</text>
					<text class="user-desc">已登录 · 书架与进度已同步</text>
				</view>
			</view>

			<view class="stats-row">
				<view class="stat-item">
					<text class="stat-value">{{ progressCount }}</text>
					<text class="stat-label">本在读</text>
				</view>
				<view class="stat-divider"></view>
				<view class="stat-item">
					<text class="stat-value">{{ shelfCount }}</text>
					<text class="stat-label">本收藏</text>
				</view>
				<view class="stat-divider"></view>
				<view class="stat-item">
					<text class="stat-value">{{ settings.fontSize }}</text>
					<text class="stat-label">当前字号</text>
				</view>
			</view>

			<view class="section-card">
				<text class="card-title gs-serif">外观与阅读</text>
				<view class="preset-row">
					<view
						v-for="item in THEME_PRESETS"
						:key="item.id"
						:class="themeState.preset === item.id ? 'preset-chip preset-chip-active' : 'preset-chip'"
						@click="onChoosePreset(item.id)"
					>
						<view class="preset-dot" :style="{ backgroundColor: item.tokens.bg, borderColor: item.tokens.accent }"></view>
						<text :class="themeState.preset === item.id ? 'preset-text preset-text-active' : 'preset-text'">{{ item.name }}</text>
					</view>
				</view>
				<view class="setting-row">
					<text class="setting-label">正文字号</text>
					<view class="stepper" @click="decreaseFont">
						<text class="stepper-text">A−</text>
					</view>
					<text class="font-value">{{ settings.fontSize }}</text>
					<view class="stepper" @click="increaseFont">
						<text class="stepper-text">A＋</text>
					</view>
				</view>
			</view>

			<view class="list-card">
				<view class="list-row" @click="openCreator">
					<text class="list-label">创作中心</text>
					<text class="list-value">{{ loggedIn ? '写小说 · 管理作品' : '登录后开启' }} ›</text>
				</view>
				<view class="list-row" @click="clearCache">
					<text class="list-label">清除阅读缓存</text>
					<text class="list-value">只清除本机进度</text>
				</view>
				<view class="list-row">
					<text class="list-label">当前版本</text>
					<text class="list-value">v1.0.0</text>
				</view>
				<view v-if="loggedIn" class="list-row" @click="confirmLogout">
					<text class="list-label list-danger">退出登录</text>
					<text class="list-value">›</text>
				</view>
			</view>

			<view class="about">
				<text class="about-brand gs-serif">页间拾影</text>
				<text class="about-text">有些故事，只有在深夜才肯开口。</text>
				<text class="about-text">GLEANED SHADOWS · v1.0.0</text>
			</view>
		</view>

		<gs-login-sheet :visible="loginVisible" @close="loginVisible = false" @success="onLoginSuccess"></gs-login-sheet>
	</view>
</template>

<script setup lang="ts">
	import { computed, ref } from 'vue'
	import { onShow } from '@dcloudio/uni-app'
	import gsLoginSheet from '../../components/gs-login-sheet/gs-login-sheet.vue'
	import { request } from '../../common/api'
	import { clearAllProgress } from '../../common/storage'
	import { PAGE_TOP_STYLE } from '../../common/layout'
	import { THEME_PRESETS, choosePreset, themeState, themeStyle } from '../../stores/theme'
	import { logout, refreshProfile, session } from '../../stores/session'
	import { readerState, setFontSize, setTheme } from '../../stores/reader'
	import type { ReaderSettings } from '../../common/types'

	const loginVisible = ref(false)
	const progressCount = ref(0)
	const shelfCount = ref(0)

	const loggedIn = computed(() => session.token.length > 0)
	const nickname = computed(() => session.member?.nickname || '读者')
	const avatarUrl = computed(() => session.member?.avatarUrl || '')

	const settings = computed<ReaderSettings>(() => {
		return { fontSize: readerState.fontSize, theme: readerState.theme }
	})

	onShow(() => {
		syncSession()
	})

	/**
	 * 每次进入「我的」都拉一次成员资料：既刷新昵称头像，也验证 token 是否仍然有效。
	 */
	function syncSession() {
		const wasLoggedIn = loggedIn.value
		refreshProfile().then((alive) => {
			if (wasLoggedIn && !alive) {
				uni.showToast({ title: '登录已过期，请重新登录', icon: 'none' })
			}
			refreshStats()
		})
	}

	function refreshStats() {
		const info = uni.getStorageInfoSync()
		const keys = info.keys == null ? [] : info.keys
		let progress = 0
		keys.forEach((key: string) => {
			if (key.indexOf('gs_progress_') === 0) {
				progress++
			}
		})
		progressCount.value = progress
		if (!loggedIn.value) {
			shelfCount.value = 0
			return
		}
		request<any[]>('GET', '/api/v1/bookshelf')
			.then((list) => {
				shelfCount.value = list.length
			})
			.catch(() => {
			})
	}

	function increaseFont() {
		setFontSize(settings.value.fontSize + 2)
	}

	function decreaseFont() {
		setFontSize(settings.value.fontSize - 2)
	}

	function onChoosePreset(id: string) {
		choosePreset(id)
		// 同步阅读器纸张主题：深夜/墨绿对应夜间阅读，暖页对应暖色纸张，纸白对应纸白
		setTheme(id === 'night' || id === 'moss' ? 'night' : id === 'moon' ? 'moon' : 'paper')
	}

	/**
	 * 创作入口：登录后进入小程序原生创作中心（作品、章节与导入）。
	 */
	function openCreator() {
		if (!loggedIn.value) {
			loginVisible.value = true
			return
		}
		uni.navigateTo({ url: '/pages/creator/list' })
	}

	function clearCache() {
		uni.showModal({
			title: '清除缓存',
			content: '将清除本机的阅读进度记录，阅读设置会保留。',
			success: (res: any) => {
				if (!res.confirm) {
					return
				}
				clearAllProgress()
				refreshStats()
				uni.showToast({ title: '已清除', icon: 'success' })
			}
		})
	}

	function confirmLogout() {
		uni.showModal({
			title: '退出登录',
			content: '退出后，书架与进度将保留在云端，下次登录继续。',
			success: (res: any) => {
				if (!res.confirm) {
					return
				}
				logout()
				refreshStats()
				uni.showToast({ title: '已退出', icon: 'none' })
			}
		})
	}

	function onLoginSuccess() {
		loginVisible.value = false
		refreshStats()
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

	.user-card {
		flex-direction: row;
		align-items: center;
		background-color: var(--gs-surface);
		border: 1px solid rgba(var(--gs-text-rgb), 0.12);
		border-radius: 16px;
		padding: 18px;
	}

	.avatar {
		width: 54px;
		height: 54px;
		border-radius: 27px;
		background-color: rgba(var(--gs-accent-rgb), 0.2);
		align-items: center;
		justify-content: center;
		overflow: hidden;
	}

	.avatar-guest {
		background-color: rgba(var(--gs-text-rgb), 0.08);
	}

	.avatar-img {
		width: 54px;
		height: 54px;
	}

	.avatar-text {
		font-size: 20px;
		color: var(--gs-accent);
	}

	.user-info {
		flex: 1;
		flex-direction: column;
		margin-left: 14px;
	}

	.user-name {
		font-size: 17px;
		font-weight: 600;
		color: var(--gs-text);
	}

	.user-desc {
		font-size: 11px;
		color: var(--gs-sub);
		margin-top: 5px;
	}

	.user-arrow {
		font-size: 20px;
		color: var(--gs-muted);
	}

	.stats-row {
		flex-direction: row;
		align-items: center;
		justify-content: space-around;
		background-color: var(--gs-surface);
		border: 1px solid rgba(var(--gs-text-rgb), 0.12);
		border-radius: 14px;
		padding: 16px 0;
		margin-top: 14px;
	}

	.stat-item {
		flex-direction: column;
		align-items: center;
	}

	.stat-value {
		font-size: 18px;
		font-weight: 700;
		color: var(--gs-accent);
	}

	.stat-label {
		font-size: 10px;
		color: var(--gs-muted);
		margin-top: 4px;
	}

	.stat-divider {
		width: 1px;
		height: 26px;
		background-color: rgba(var(--gs-text-rgb), 0.1);
	}

	.section-card {
		background-color: var(--gs-surface);
		border: 1px solid rgba(var(--gs-text-rgb), 0.12);
		border-radius: 14px;
		padding: 16px;
		margin-top: 14px;
		flex-direction: column;
	}

	.card-title {
		font-size: 14px;
		font-weight: 600;
		color: var(--gs-text);
	}

	.preset-row {
		flex-direction: row;
		align-items: center;
		margin-top: 14px;
	}

	.preset-chip {
		flex-direction: row;
		align-items: center;
		padding: 6px 10px;
		border-radius: 10px;
		border: 1px solid rgba(var(--gs-text-rgb), 0.16);
		margin-right: 8px;
	}

	.preset-chip-active {
		border-color: var(--gs-accent);
		background-color: rgba(var(--gs-accent-rgb), 0.16);
	}

	.preset-dot {
		width: 12px;
		height: 12px;
		border-radius: 6px;
		border: 1px solid rgba(var(--gs-text-rgb), 0.3);
		margin-right: 6px;
	}

	.preset-text {
		font-size: 12px;
		color: var(--gs-sub);
	}

	.preset-text-active {
		color: var(--gs-text);
	}

	.swatch-row {
		flex-direction: row;
		align-items: center;
		flex-wrap: wrap;
	}

	.swatch {
		width: 20px;
		height: 20px;
		border-radius: 10px;
		border: 1px solid rgba(var(--gs-text-rgb), 0.28);
		margin-right: 8px;
	}

	.swatch-active {
		border: 2px solid var(--gs-text);
	}

	.setting-row {
		flex-direction: row;
		align-items: center;
		margin-top: 14px;
	}

	.setting-label {
		width: 50px;
		font-size: 12px;
		color: var(--gs-sub);
	}

	.stepper {
		width: 44px;
		height: 30px;
		border-radius: 8px;
		border: 1px solid rgba(var(--gs-text-rgb), 0.16);
		align-items: center;
		justify-content: center;
	}

	.stepper-text {
		font-size: 12px;
		color: var(--gs-text);
	}

	.font-value {
		width: 36px;
		text-align: center;
		font-size: 13px;
		color: var(--gs-text);
	}

	.theme-chip {
		padding: 6px 14px;
		border-radius: 8px;
		border: 1px solid rgba(var(--gs-text-rgb), 0.16);
		margin-right: 10px;
	}

	.theme-chip-active {
		border-color: var(--gs-accent);
		background-color: rgba(var(--gs-accent-rgb), 0.18);
	}

	.theme-text {
		font-size: 11px;
		color: var(--gs-sub);
	}

	.list-card {
		background-color: var(--gs-surface);
		border: 1px solid rgba(var(--gs-text-rgb), 0.12);
		border-radius: 14px;
		margin-top: 14px;
		padding: 4px 16px;
	}

	.list-row {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		padding: 15px 0;
		border-bottom: 1px solid rgba(var(--gs-text-rgb), 0.08);
	}

	.list-label {
		font-size: 13px;
		color: var(--gs-text);
	}

	.list-danger {
		color: #C07A6E;
	}

	.list-value {
		font-size: 11px;
		color: var(--gs-muted);
	}

	.about {
		align-items: center;
		padding: 36px 0 12px;
	}

	.about-brand {
		font-size: 17px;
		color: var(--gs-text);
		letter-spacing: 3px;
	}

	.about-text {
		font-size: 10px;
		color: var(--gs-faint);
		margin-top: 8px;
		letter-spacing: 1px;
	}
</style>
