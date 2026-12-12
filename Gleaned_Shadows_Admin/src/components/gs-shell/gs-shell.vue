<template>
	<view class="shell">
		<view class="sidebar">
			<view class="brand">
				<view class="brand-mark">
					<text class="brand-mark-text gs-serif">拾</text>
				</view>
				<view class="brand-text">
					<text class="brand-title gs-serif">页间拾影</text>
					<text class="brand-sub">内容管理台</text>
				</view>
			</view>

			<view class="nav">
				<view
					v-for="item in items"
					:key="item.key"
					:class="item.key === active ? 'nav-item nav-item-active' : 'nav-item'"
					@click="go(item.url)"
				>
					<gs-icon
						:name="item.icon"
						:size="16"
						:color="item.key === active ? '#181715' : '#7b766d'"
					></gs-icon>
					<text :class="item.key === active ? 'nav-label nav-label-active' : 'nav-label'">{{ item.label }}</text>
				</view>
			</view>

			<view class="sidebar-bottom">
				<view class="admin-row">
					<view class="admin-avatar">
						<text class="admin-avatar-text">{{ adminName.substring(0, 1) }}</text>
					</view>
					<view class="admin-box">
						<text class="admin-name">{{ adminName }}</text>
						<text class="admin-role">管理员</text>
					</view>
					<view class="logout-icon-btn" title="退出登录" @click="onLogout">
						<gs-icon name="logout" :size="15" color="#7b766d"></gs-icon>
					</view>
				</view>
			</view>
		</view>

		<view class="main">
			<view class="header">
				<view class="header-left">
					<text class="header-title">{{ title }}</text>
					<text v-if="subtitle.length > 0" class="header-subtitle">{{ subtitle }}</text>
				</view>
				<view class="header-right">
					<text class="header-date gs-num">{{ today }}</text>
				</view>
			</view>
			<scroll-view class="content" scroll-y="true">
				<slot></slot>
			</scroll-view>
		</view>
	</view>
</template>

<script setup lang="ts">
	import gsIcon from '../gs-icon/gs-icon.vue'
	import { getAdmin, logout } from '../../common/api'

	defineProps({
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
		{ key: 'dashboard', icon: 'dashboard', label: '数据概览', url: '/pages/index/index' },
		{ key: 'novels', icon: 'book', label: '小说管理', url: '/pages/novels/novels' },
		{ key: 'import', icon: 'upload', label: '导入小说', url: '/pages/import/import' },
		{ key: 'categories', icon: 'folder', label: '分类管理', url: '/pages/categories/categories' },
		{ key: 'members', icon: 'users', label: '成员列表', url: '/pages/members/members' }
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
		width: 240px;
		height: 100vh;
		padding: 22px 14px 18px;
		box-sizing: border-box;
		flex-direction: column;
		background-color: #fbfaf8;
		border-right: 1px solid var(--line);
		flex-shrink: 0;
	}

	.brand {
		flex-direction: row;
		align-items: center;
		padding: 4px 10px 22px;
		border-bottom: 1px solid var(--line);
	}

	.brand-mark {
		width: 34px;
		height: 34px;
		border-radius: 9px;
		background-color: var(--ink);
		align-items: center;
		justify-content: center;
		flex-shrink: 0;
	}

	.brand-mark-text {
		font-size: 16px;
		color: #f7f1e3;
		line-height: 1;
	}

	.brand-text {
		margin-left: 11px;
		flex-direction: column;
	}

	.brand-title {
		font-size: 16px;
		font-weight: 700;
		color: var(--ink);
		letter-spacing: 0.04em;
		line-height: 1.2;
	}

	.brand-sub {
		font-size: 11px;
		color: var(--muted);
		margin-top: 2px;
	}

	.nav {
		margin-top: 18px;
		flex: 1;
		flex-direction: column;
		gap: 3px;
	}

	.nav-item {
		height: 38px;
		padding-left: 12px;
		padding-right: 12px;
		border-radius: 8px;
		flex-direction: row;
		align-items: center;
		cursor: pointer;
		transition: background-color 0.15s ease, color 0.15s ease;
	}

	.nav-item:hover {
		background-color: #f1efe9;
	}

	.nav-item-active {
		background-color: #eeebe4;
	}

	.nav-label {
		margin-left: 10px;
		font-size: 13.5px;
		color: #5c574f;
		font-weight: 500;
	}

	.nav-label-active {
		color: var(--ink);
		font-weight: 600;
	}

	.sidebar-bottom {
		border-top: 1px solid var(--line);
		padding-top: 14px;
	}

	.admin-row {
		flex-direction: row;
		align-items: center;
		padding: 6px 8px;
		border-radius: 8px;
	}

	.admin-avatar {
		width: 32px;
		height: 32px;
		border-radius: 50%;
		background-color: var(--gold-soft);
		align-items: center;
		justify-content: center;
		flex-shrink: 0;
	}

	.admin-avatar-text {
		font-size: 13px;
		font-weight: 600;
		color: var(--gold-deep);
	}

	.admin-box {
		margin-left: 10px;
		flex: 1;
		min-width: 0;
		flex-direction: column;
	}

	.admin-name {
		font-size: 13px;
		font-weight: 600;
		color: var(--ink);
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.admin-role {
		font-size: 11px;
		color: var(--muted);
	}

	.logout-icon-btn {
		width: 30px;
		height: 30px;
		border-radius: 6px;
		align-items: center;
		justify-content: center;
		cursor: pointer;
		transition: background-color 0.15s ease;
	}

	.logout-icon-btn:hover {
		background-color: #efece6;
	}

	.main {
		flex: 1;
		min-width: 0;
		height: 100vh;
		flex-direction: column;
	}

	.header {
		height: 68px;
		padding-left: 36px;
		padding-right: 36px;
		background-color: rgba(255, 255, 255, 0.86);
		border-bottom: 1px solid var(--line);
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		backdrop-filter: blur(10px);
		flex-shrink: 0;
	}

	.header-left {
		flex-direction: row;
		align-items: baseline;
		gap: 12px;
	}

	.header-title {
		font-size: 18px;
		font-weight: 600;
		color: var(--ink);
		letter-spacing: -0.01em;
	}

	.header-subtitle {
		font-size: 13px;
		color: var(--muted);
	}

	.header-right {
		flex-direction: row;
		align-items: center;
	}

	.header-date {
		font-size: 12px;
		color: var(--muted);
		padding: 4px 10px;
		border-radius: 999px;
		background-color: #f4f2ee;
	}

	.content {
		flex: 1;
		background-color: transparent;
	}

	@media (max-width: 1180px) {
		.sidebar {
			width: 210px;
		}

		.header {
			padding-left: 22px;
			padding-right: 22px;
		}
	}
</style>
