<template>
	<view class="shell">
		<view class="sidebar">
			<view class="brand">
				<text class="brand-title">页间拾影</text>
				<text class="brand-sub">GLEANED SHADOWS</text>
			</view>
			<view class="nav">
				<view v-for="item in items" :key="item.key" :class="item.key === active ? 'nav-item nav-item-active' : 'nav-item'" @click="go(item.url)">
					<text :class="item.key === active ? 'nav-mark nav-mark-active' : 'nav-mark'">{{ item.mark }}</text>
					<text :class="item.key === active ? 'nav-label nav-label-active' : 'nav-label'">{{ item.label }}</text>
				</view>
			</view>
			<view class="sidebar-bottom">
				<view class="admin-box">
					<text class="admin-name">{{ adminName }}</text>
					<text class="admin-role">管理员</text>
				</view>
				<view class="logout-btn" @click="onLogout">
					<text class="logout-text">退出登录</text>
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
		{ key: 'dashboard', label: '数据概览', url: '/pages/index/index', mark: '概' },
		{ key: 'novels', label: '小说管理', url: '/pages/novels/novels', mark: '书' },
		{ key: 'import', label: '导入小说', url: '/pages/import/import', mark: '入' },
		{ key: 'categories', label: '分类管理', url: '/pages/categories/categories', mark: '类' },
		{ key: 'members', label: '成员列表', url: '/pages/members/members', mark: '人' }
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
		background-color: #f5f3ee;
	}

	.sidebar {
		width: 232px;
		height: 100vh;
		background-color: #15130f;
		padding: 24px 16px;
		flex-direction: column;
	}

	.brand {
		padding-left: 10px;
		padding-bottom: 24px;
		border-bottom-width: 1px;
		border-bottom-style: solid;
		border-bottom-color: #2b2721;
		flex-direction: column;
	}

	.brand-title {
		font-size: 22px;
		font-weight: 700;
		color: #f2e9d8;
		letter-spacing: 2px;
	}

	.brand-sub {
		font-size: 9px;
		color: #8a7f6c;
		letter-spacing: 2px;
		margin-top: 6px;
	}

	.nav {
		margin-top: 20px;
		flex: 1;
		flex-direction: column;
	}

	.nav-item {
		height: 44px;
		border-radius: 9px;
		padding-left: 10px;
		padding-right: 10px;
		margin-bottom: 6px;
		flex-direction: row;
		align-items: center;
	}

	.nav-item-active {
		background-color: #26221b;
	}

	.nav-mark {
		width: 24px;
		height: 24px;
		border-radius: 6px;
		background-color: #221f19;
		color: #8f8574;
		font-size: 12px;
		text-align: center;
		line-height: 24px;
		margin-right: 10px;
	}

	.nav-mark-active {
		background-color: #c8a96e;
		color: #241f17;
	}

	.nav-label {
		font-size: 14px;
		color: #a69c8b;
	}

	.nav-label-active {
		color: #f2e9d8;
		font-weight: 600;
	}

	.sidebar-bottom {
		border-top-width: 1px;
		border-top-style: solid;
		border-top-color: #2b2721;
		padding-top: 16px;
		flex-direction: column;
	}

	.admin-box {
		padding-left: 10px;
		flex-direction: column;
	}

	.admin-name {
		font-size: 13px;
		color: #e6dcc9;
	}

	.admin-role {
		font-size: 11px;
		color: #7c7363;
		margin-top: 3px;
	}

	.logout-btn {
		margin-top: 12px;
		height: 32px;
		border-radius: 7px;
		border-width: 1px;
		border-style: solid;
		border-color: #3a342b;
		align-items: center;
		justify-content: center;
		flex-direction: row;
	}

	.logout-text {
		font-size: 12px;
		color: #a69c8b;
	}

	.main {
		flex: 1;
		height: 100vh;
		flex-direction: column;
	}

	.header {
		height: 78px;
		padding-left: 28px;
		padding-right: 28px;
		background-color: #fffdf9;
		border-bottom-width: 1px;
		border-bottom-style: solid;
		border-bottom-color: #e7e2d8;
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
	}

	.header-left {
		flex-direction: column;
	}

	.header-title {
		font-size: 19px;
		font-weight: 700;
		color: #1d1b17;
	}

	.header-subtitle {
		font-size: 12px;
		color: #978f82;
		margin-top: 4px;
	}

	.header-date {
		font-size: 12px;
		color: #978f82;
	}

	.content {
		flex: 1;
	}
</style>
