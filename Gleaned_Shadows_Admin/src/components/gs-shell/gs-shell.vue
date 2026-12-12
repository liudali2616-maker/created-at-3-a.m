<template>
	<view class="shell">
		<view class="sidebar">
			<view class="brand">
				<view class="brand-top">
					<view class="brand-mark">
						<text class="brand-mark-text">拾</text>
					</view>
					<view class="brand-text">
						<text class="brand-title">页间拾影</text>
						<text class="brand-sub">GLEANED SHADOWS</text>
					</view>
				</view>
				<text class="brand-meta">STUDIO CONSOLE · 03:00</text>
			</view>
			<view class="nav">
				<view v-for="(item, index) in items" :key="item.key" :class="item.key === active ? 'nav-item nav-item-active' : 'nav-item'" @click="go(item.url)">
					<text :class="item.key === active ? 'nav-index nav-index-active' : 'nav-index'">{{ item.no }}</text>
					<text :class="item.key === active ? 'nav-label nav-label-active' : 'nav-label'">{{ item.label }}</text>
				</view>
			</view>
			<view class="sidebar-bottom">
				<view class="admin-box">
					<text class="admin-name">{{ adminName }}</text>
					<text class="admin-role">ADMINISTRATOR</text>
				</view>
				<view class="logout-btn" @click="onLogout">
					<text class="logout-text">退出登录</text>
				</view>
			</view>
		</view>
		<view class="main">
			<view class="header">
				<view class="header-left">
					<text class="header-eyebrow">STUDIO / CONTENT OPERATIONS</text>
					<text class="header-title">{{ title }}</text>
					<text v-if="subtitle.length > 0" class="header-subtitle">{{ subtitle }}</text>
				</view>
				<view class="header-right">
					<view class="header-tag">
						<view class="header-tag-dot"></view>
						<text class="header-tag-text">内部系统</text>
					</view>
					<text class="header-date">{{ today }}</text>
				</view>
			</view>
			<scroll-view class="content" scroll-y="true">
				<slot></slot>
			</scroll-view>
		</view>
	</view>
</template>

<script setup lang="ts">
	import { getAdmin, logout } from '../../common/api'

	const props = defineProps({
		title: {
			type: String,
			default: ''
		},
		subtitle: {
			type: String,
			default: ''
		},
		active: {
			type: String,
			default: ''
		}
	})

	const items = [
		{ key: 'dashboard', no: '01', label: '数据概览', url: '/pages/index/index' },
		{ key: 'novels', no: '02', label: '小说管理', url: '/pages/novels/novels' },
		{ key: 'import', no: '03', label: '导入小说', url: '/pages/import/import' },
		{ key: 'categories', no: '04', label: '分类管理', url: '/pages/categories/categories' },
		{ key: 'members', no: '05', label: '成员列表', url: '/pages/members/members' }
	]

	const admin = getAdmin()
	const adminName = admin == null ? '管理员' : admin.nickname
	const today = new Date().toISOString().substring(0, 10)

	function go(url: string) {
		uni.redirectTo({ url: url })
	}

	function onLogout() {
		uni.showModal({
			title: '退出登录',
			content: '确定要退出管理后台吗？',
			success: (res: any) => {
				if (res.confirm) {
					logout()
				}
			}
		})
	}
</script>

<style>
	.shell {
		flex-direction: row;
		height: 100vh;
		overflow: hidden;
		background-color: var(--paper);
	}

	.sidebar {
		position: relative;
		width: 268px;
		height: 100vh;
		padding: 30px 18px 24px;
		box-sizing: border-box;
		flex-direction: column;
		background-color: #12100c;
		background-image:
			radial-gradient(420px 280px at 0% 0%, rgba(198, 161, 94, 0.14), transparent 68%),
			linear-gradient(180deg, #14110c 0%, #1b1710 52%, #100e0a 100%),
			repeating-linear-gradient(0deg, rgba(255, 255, 255, 0.012) 0 1px, transparent 1px 3px);
		border-right-width: 1px;
		border-right-style: solid;
		border-right-color: rgba(198, 161, 94, 0.16);
		box-shadow: 12px 0 40px -32px rgba(0, 0, 0, 0.85);
	}

	.brand {
		padding-left: 10px;
		padding-right: 10px;
		padding-bottom: 26px;
		border-bottom-width: 1px;
		border-bottom-style: solid;
		border-bottom-color: rgba(198, 161, 94, 0.16);
		flex-direction: column;
	}

	.brand-top {
		flex-direction: row;
		align-items: center;
	}

	.brand-mark {
		width: 42px;
		height: 42px;
		border-width: 1px;
		border-style: solid;
		border-color: rgba(198, 161, 94, 0.52);
		border-radius: 2px;
		background-color: rgba(198, 161, 94, 0.07);
		align-items: center;
		justify-content: center;
	}

	.brand-mark-text {
		display: block;
		width: 40px;
		line-height: 40px;
		text-align: center;
		font-family: var(--font-display);
		font-size: 19px;
		color: var(--gold-soft);
	}

	.brand-text {
		margin-left: 12px;
		flex-direction: column;
	}

	.brand-title {
		font-family: var(--font-display);
		font-size: 22px;
		font-weight: 700;
		color: #f4ebd9;
		letter-spacing: 3px;
	}

	.brand-sub {
		font-family: var(--font-mono);
		font-size: 8px;
		color: #8a7f6c;
		letter-spacing: 2.4px;
		margin-top: 5px;
	}

	.brand-meta {
		font-family: var(--font-mono);
		font-size: 8px;
		color: rgba(198, 161, 94, 0.55);
		letter-spacing: 1.8px;
		margin-top: 16px;
	}

	.nav {
		margin-top: 24px;
		flex: 1;
		flex-direction: column;
	}

	.nav-item {
		position: relative;
		height: 46px;
		border-left-width: 2px;
		border-left-style: solid;
		border-left-color: transparent;
		padding-left: 12px;
		padding-right: 12px;
		margin-bottom: 4px;
		flex-direction: row;
		align-items: center;
		transition: background-color 0.2s ease, border-color 0.2s ease;
	}

	.nav-item:hover {
		background-color: rgba(255, 255, 255, 0.035);
	}

	.nav-item-active {
		background-image: linear-gradient(90deg, rgba(198, 161, 94, 0.16), rgba(198, 161, 94, 0.02) 82%, transparent);
		border-left-color: var(--gold);
	}

	.nav-index {
		width: 28px;
		font-family: var(--font-mono);
		font-size: 9px;
		color: #6f6656;
		letter-spacing: 1px;
		margin-right: 10px;
	}

	.nav-index-active {
		color: var(--gold);
	}

	.nav-label {
		font-size: 13.5px;
		color: #a69c8b;
		letter-spacing: 0.06em;
	}

	.nav-label-active {
		color: #f4ebd9;
		font-weight: 600;
	}

	.sidebar-bottom {
		border-top-width: 1px;
		border-top-style: solid;
		border-top-color: rgba(198, 161, 94, 0.14);
		padding-top: 18px;
		flex-direction: column;
	}

	.admin-box {
		padding-left: 12px;
		flex-direction: column;
	}

	.admin-name {
		font-family: var(--font-display);
		font-size: 15px;
		color: #e6dcc9;
		letter-spacing: 0.04em;
	}

	.admin-role {
		font-family: var(--font-mono);
		font-size: 8px;
		color: #7c7363;
		letter-spacing: 1.6px;
		margin-top: 4px;
	}

	.logout-btn {
		margin-top: 14px;
		height: 34px;
		border-radius: 3px;
		border-width: 1px;
		border-style: solid;
		border-color: rgba(198, 161, 94, 0.2);
		background-color: rgba(255, 255, 255, 0.02);
		align-items: center;
		justify-content: center;
		flex-direction: row;
		transition: border-color 0.2s ease, background-color 0.2s ease;
	}

	.logout-btn:hover {
		border-color: rgba(198, 161, 94, 0.55);
		background-color: rgba(198, 161, 94, 0.08);
	}

	.logout-text {
		font-size: 12px;
		color: #a69c8b;
		letter-spacing: 0.08em;
	}

	.main {
		flex: 1;
		min-width: 0;
		height: 100vh;
		flex-direction: column;
	}

	.header {
		height: 94px;
		padding-left: 40px;
		padding-right: 40px;
		background-color: rgba(251, 247, 238, 0.84);
		border-bottom-width: 1px;
		border-bottom-style: solid;
		border-bottom-color: var(--line);
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		backdrop-filter: blur(14px);
	}

	.header-left {
		flex-direction: column;
	}

	.header-eyebrow {
		font-family: var(--font-mono);
		font-size: 9px;
		color: var(--gold-deep);
		letter-spacing: 2.2px;
		margin-bottom: 6px;
	}

	.header-title {
		font-family: var(--font-display);
		font-size: 26px;
		font-weight: 700;
		color: var(--ink);
		letter-spacing: 0.02em;
	}

	.header-subtitle {
		font-size: 12px;
		color: var(--muted);
		letter-spacing: 0.04em;
		margin-top: 4px;
	}

	.header-right {
		flex-direction: row;
		align-items: center;
	}

	.header-tag {
		height: 24px;
		padding-left: 9px;
		padding-right: 9px;
		border-width: 1px;
		border-style: solid;
		border-color: rgba(198, 161, 94, 0.3);
		border-radius: 3px;
		flex-direction: row;
		align-items: center;
		margin-right: 18px;
	}

	.header-tag-dot {
		width: 4px;
		height: 4px;
		border-radius: 2px;
		background-color: var(--gold);
		margin-right: 6px;
	}

	.header-tag-text {
		font-family: var(--font-mono);
		font-size: 9px;
		color: var(--gold-deep);
		letter-spacing: 1.4px;
	}

	.header-date {
		font-family: var(--font-mono);
		font-size: 10px;
		color: var(--muted);
		letter-spacing: 1.2px;
	}

	.content {
		flex: 1;
		background-color: transparent;
	}

	@media (max-width: 1180px) {
		.sidebar {
			width: 232px;
			padding-left: 12px;
			padding-right: 12px;
		}

		.header {
			padding-left: 26px;
			padding-right: 26px;
		}
	}
</style>
