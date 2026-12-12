<template>
	<view class="shell" :class="{ 'nav-open': mobileNavOpen }" :style="adminThemeStyle" @click="tabMenuOpen = false">
		<!-- 双列菜单模式：左侧主轨 + 右侧二级面板 -->
		<template v-if="layoutPrefs.menuMode === 'dual'">
			<view class="dual-rail">
				<view class="rail-brand" @click="go('/pages/index/index')">
					<view class="brand-mark">
						<text class="brand-mark-text gs-serif">拾</text>
					</view>
				</view>
				<view class="rail-nav">
					<view
						v-for="group in menuGroups"
						:key="group.key"
						:class="selectedGroupKey === group.key ? 'rail-item rail-item-active' : 'rail-item'"
						@click="onSelectGroup(group)"
					>
						<gs-icon
							:name="group.icon"
							:size="18"
							:color="selectedGroupKey === group.key ? 'var(--rail-active-text)' : 'var(--rail-text)'"
						></gs-icon>
						<text :class="selectedGroupKey === group.key ? 'rail-label rail-label-active' : 'rail-label'">{{ group.shortLabel }}</text>
					</view>
				</view>
				<view class="rail-bottom">
					<view class="rail-avatar" :title="adminName">
						<text class="admin-avatar-text">{{ adminName.substring(0, 1) }}</text>
					</view>
					<view class="rail-logout" title="退出登录" @click="onLogout">
						<gs-icon name="logout" :size="15" color="var(--rail-text)"></gs-icon>
					</view>
				</view>
			</view>

			<view v-if="!layoutPrefs.collapsed" class="dual-sub">
				<view class="sub-head">
					<text class="sub-brand gs-serif">页间拾影</text>
					<text class="sub-group-name">{{ currentGroup.label }}</text>
				</view>
				<view class="sub-nav">
					<view
						v-for="item in currentGroup.items"
						:key="item.key"
						:class="item.key === active ? 'nav-item nav-item-active' : 'nav-item'"
						@click="go(item.url)"
					>
						<gs-icon
							:name="item.icon"
							:size="15"
							:color="item.key === active ? 'var(--sidebar-text-active)' : 'var(--sidebar-text)'"
						></gs-icon>
						<text :class="item.key === active ? 'nav-label nav-label-active' : 'nav-label'">{{ item.label }}</text>
					</view>
				</view>
				<view class="sub-footer">
					<text class="sub-footer-text">{{ adminName }} · {{ roleLabel }}</text>
				</view>
			</view>
		</template>

		<!-- 单列菜单模式：经典可折叠分组侧栏 -->
		<view v-else :class="layoutPrefs.collapsed ? 'sidebar sidebar-collapsed' : 'sidebar'">
			<view class="brand" @click="go('/pages/index/index')">
				<view class="brand-mark">
					<text class="brand-mark-text gs-serif">拾</text>
				</view>
				<view v-if="!layoutPrefs.collapsed" class="brand-text">
					<text class="brand-title gs-serif">页间拾影</text>
					<text class="brand-sub">内容管理台</text>
				</view>
			</view>

			<scroll-view class="nav-scroll" scroll-y="true">
				<view v-for="group in menuGroups" :key="group.key" class="nav-group">
					<text v-if="!layoutPrefs.collapsed" class="nav-group-title">{{ group.label }}</text>
					<view
						v-for="item in group.items"
						:key="item.key"
						:class="item.key === active ? 'nav-item nav-item-active' : 'nav-item'"
						:title="item.label"
						@click="go(item.url)"
					>
						<gs-icon
							:name="item.icon"
							:size="16"
							:color="item.key === active ? 'var(--sidebar-text-active)' : 'var(--sidebar-text)'"
						></gs-icon>
						<text v-if="!layoutPrefs.collapsed" :class="item.key === active ? 'nav-label nav-label-active' : 'nav-label'">{{ item.label }}</text>
					</view>
				</view>
			</scroll-view>

			<view class="sidebar-bottom">
				<view class="admin-row">
					<view class="admin-avatar">
						<text class="admin-avatar-text">{{ adminName.substring(0, 1) }}</text>
					</view>
					<view v-if="!layoutPrefs.collapsed" class="admin-box">
						<text class="admin-name">{{ adminName }}</text>
						<text class="admin-role">{{ roleLabel }}</text>
					</view>
					<view v-if="!layoutPrefs.collapsed" class="logout-icon-btn" title="退出登录" @click="onLogout">
						<gs-icon name="logout" :size="15" color="var(--sidebar-text)"></gs-icon>
					</view>
				</view>
			</view>
		</view>

		<!-- 右侧主区域 -->
		<view class="main">
			<view class="header">
				<view class="header-left">
					<view class="icon-btn" title="展开/收起导航" @click="toggleNav">
						<gs-icon name="panel-left" :size="16" color="var(--ink-soft)"></gs-icon>
					</view>
					<view class="breadcrumb">
						<text class="crumb-group">{{ activeGroupLabel }}</text>
						<text class="crumb-sep">/</text>
						<text class="crumb-title">{{ title }}</text>
						<text v-if="subtitle.length > 0" class="crumb-sub">{{ subtitle }}</text>
					</view>
				</view>

				<view class="header-right">
					<view class="quick-pill" @click="cycleDensity" title="点击切换布局密度">
						<gs-icon name="layers" :size="13" color="var(--muted)"></gs-icon>
						<text class="quick-pill-text">{{ densityLabel }}</text>
					</view>
					<text class="header-date gs-num">{{ today }}</text>
					<view class="pref-btn" @click="drawerVisible = true">
						<gs-icon name="sliders" :size="14" color="var(--ink)"></gs-icon>
						<text class="pref-btn-text">风格布局</text>
					</view>
				</view>
			</view>

			<!-- 多标签页栏 -->
			<view v-if="layoutPrefs.showTabs" class="tabbar">
				<scroll-view class="tabs-scroll" scroll-x="true" :show-scrollbar="false">
					<view class="tabs-list">
						<view
							v-for="tab in openedTabs"
							:key="tab.key"
							:class="tab.key === currentTabKey ? 'tab-item tab-item-active' : 'tab-item'"
							@click="switchTab(tab)"
						>
							<view v-if="tab.key === currentTabKey" class="tab-dot"></view>
							<text :class="tab.key === currentTabKey ? 'tab-text tab-text-active' : 'tab-text'">{{ tab.title }}</text>
							<view v-if="tab.closable" class="tab-close" @click.stop="onCloseTab(tab.key)">
								<gs-icon name="x" :size="11" color="var(--muted)"></gs-icon>
							</view>
						</view>
					</view>
				</scroll-view>

				<view class="tab-more-wrap" @click.stop="tabMenuOpen = !tabMenuOpen">
					<view class="tab-more-btn" title="标签操作">
						<gs-icon name="more" :size="15" color="var(--muted)"></gs-icon>
					</view>
					<view v-if="tabMenuOpen" class="tab-dropdown">
						<view class="tab-dropdown-item" @click.stop="onCloseOther">
							<text class="tab-dropdown-text">关闭其他标签</text>
						</view>
						<view class="tab-dropdown-item" @click.stop="onCloseAll">
							<text class="tab-dropdown-text">关闭全部标签</text>
						</view>
					</view>
				</view>
			</view>

			<scroll-view class="content" scroll-y="true">
				<slot></slot>
			</scroll-view>
		</view>

		<view v-if="mobileNavOpen" class="nav-mask" @click="mobileNavOpen = false"></view>
		<gs-theme-drawer :visible="drawerVisible" @close="drawerVisible = false"></gs-theme-drawer>
	</view>
</template>

<script setup lang="ts">
	import { computed, onMounted, ref, watch } from 'vue'
	import gsIcon from '../gs-icon/gs-icon.vue'
	import gsThemeDrawer from '../gs-theme-drawer/gs-theme-drawer.vue'
	import { getAdmin, logout } from '../../common/api'
	import {
		DENSITY_OPTIONS,
		adminThemeStyle,
		applyAdminTheme,
		closeAllTabs,
		closeOtherTabs,
		closeTab,
		ensureTab,
		layoutPrefs,
		openedTabs,
		setDensity,
		toggleCollapsed,
		type AdminTab
	} from '../../stores/layout'

	interface MenuItem {
		key: string
		icon: string
		label: string
		url: string
	}

	interface MenuGroup {
		key: string
		label: string
		shortLabel: string
		icon: string
		items: MenuItem[]
	}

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

	const admin = getAdmin()
	const isCreator = admin != null && admin.role === 'CREATOR'
	const adminName = admin == null ? '管理员' : admin.nickname
	const roleLabel = isCreator ? '创作者' : '管理员'
	const today = new Date().toISOString().substring(0, 10)

	const ADMIN_MENU_GROUPS: MenuGroup[] = [
		{
			key: 'overview',
			label: '运营工作台',
			shortLabel: '概览',
			icon: 'dashboard',
			items: [
				{ key: 'dashboard', icon: 'dashboard', label: '数据概览', url: '/pages/index/index' }
			]
		},
		{
			key: 'content',
			label: '内容资产',
			shortLabel: '内容',
			icon: 'book',
			items: [
				{ key: 'novels', icon: 'book', label: '小说管理', url: '/pages/novels/novels' },
				{ key: 'import', icon: 'upload', label: '导入小说', url: '/pages/import/import' },
				{ key: 'categories', icon: 'folder', label: '分类管理', url: '/pages/categories/categories' }
			]
		},
		{
			key: 'users',
			label: '读者与成员',
			shortLabel: '成员',
			icon: 'users',
			items: [
				{ key: 'members', icon: 'users', label: '成员列表', url: '/pages/members/members' }
			]
		}
	]

	// 创作端来自小程序成员，只开放本人作品与导入，不展示运营类菜单
	const CREATOR_MENU_GROUPS: MenuGroup[] = [
		{
			key: 'creator',
			label: '我的创作',
			shortLabel: '创作',
			icon: 'book',
			items: [
				{ key: 'novels', icon: 'book', label: '我的作品', url: '/pages/novels/novels' },
				{ key: 'import', icon: 'upload', label: '导入小说', url: '/pages/import/import' }
			]
		}
	]

	const menuGroups: MenuGroup[] = isCreator ? CREATOR_MENU_GROUPS : ADMIN_MENU_GROUPS

	const allMenuItems = menuGroups.flatMap((g) => g.items)
	const drawerVisible = ref(false)
	const tabMenuOpen = ref(false)
	const mobileNavOpen = ref(false)

	function findGroupKeyByActive(activeKey: string): string {
		const found = menuGroups.find((g) => g.items.some((i) => i.key === activeKey))
		return found ? found.key : menuGroups[0].key
	}

	const selectedGroupKey = ref(findGroupKeyByActive(props.active))

	watch(() => props.active, (val) => {
		selectedGroupKey.value = findGroupKeyByActive(val)
	})

	const currentGroup = computed(() => {
		return menuGroups.find((g) => g.key === selectedGroupKey.value) || menuGroups[0]
	})

	const activeGroupLabel = computed(() => {
		const found = menuGroups.find((g) => g.items.some((i) => i.key === props.active))
		return found ? found.label : '工作台'
	})

	const densityLabel = computed(() => {
		const found = DENSITY_OPTIONS.find((d) => d.id === layoutPrefs.density)
		return found ? found.name : '适中'
	})

	function resolveCurrentRouteUrl(): string {
		try {
			const pages = getCurrentPages()
			const current: any = pages[pages.length - 1]
			if (current && current.route) {
				let route = '/' + current.route.replace(/^\//, '')
				const opts = current.options || current.$page?.options || {}
				const pairs = Object.keys(opts)
					.filter((k) => opts[k] !== undefined && opts[k] !== '')
					.map((k) => k + '=' + encodeURIComponent(String(opts[k])))
				if (pairs.length > 0) {
					route += '?' + pairs.join('&')
				}
				return route
			}
		} catch (e) {
			// fallback
		}
		const matched = allMenuItems.find((i) => i.key === props.active)
		return matched ? matched.url : '/pages/index/index'
	}

	const currentRouteUrl = ref(resolveCurrentRouteUrl())

	const currentTabKey = computed(() => {
		const matched = allMenuItems.find((i) => i.url === currentRouteUrl.value)
		if (matched) {
			return matched.key
		}
		return currentRouteUrl.value || props.active || 'dashboard'
	})

	function registerCurrentTab() {
		currentRouteUrl.value = resolveCurrentRouteUrl()
		const matched = allMenuItems.find((i) => i.url === currentRouteUrl.value)
		const tabTitle = matched ? matched.label : (props.title || '页面')
		ensureTab({
			key: currentTabKey.value,
			title: tabTitle,
			url: currentRouteUrl.value
		})
	}

	onMounted(() => {
		applyAdminTheme()
		registerCurrentTab()
	})

	watch(() => props.title, () => {
		registerCurrentTab()
	})

	function go(url: string) {
		mobileNavOpen.value = false
		if (url === currentRouteUrl.value) {
			return
		}
		uni.redirectTo({ url })
	}

	function toggleNav() {
		let narrow = false
		try {
			narrow = uni.getSystemInfoSync().windowWidth <= 900
		} catch (e) {
			narrow = false
		}
		if (narrow) {
			mobileNavOpen.value = !mobileNavOpen.value
			return
		}
		toggleCollapsed()
	}

	function onSelectGroup(group: MenuGroup) {
		selectedGroupKey.value = group.key
		if (layoutPrefs.collapsed) {
			toggleCollapsed()
		}
		if (group.items.length === 1) {
			go(group.items[0].url)
		} else if (!group.items.some((i) => i.key === props.active)) {
			go(group.items[0].url)
		}
	}

	function switchTab(tab: AdminTab) {
		go(tab.url)
	}

	function onCloseTab(key: string) {
		const nextUrl = closeTab(key, currentTabKey.value)
		if (nextUrl) {
			uni.redirectTo({ url: nextUrl })
		}
	}

	function onCloseOther() {
		tabMenuOpen.value = false
		closeOtherTabs(currentTabKey.value)
	}

	function onCloseAll() {
		tabMenuOpen.value = false
		const target = closeAllTabs()
		if (target !== currentRouteUrl.value) {
			uni.redirectTo({ url: target })
		}
	}

	function cycleDensity() {
		const order: ('compact' | 'default' | 'relaxed')[] = ['compact', 'default', 'relaxed']
		const next = order[(order.indexOf(layoutPrefs.density) + 1) % order.length]
		setDensity(next)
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
		color: var(--ink);
	}

	/* === 双列菜单：左侧主轨 === */
	.dual-rail {
		width: 66px;
		height: 100vh;
		background-color: var(--rail-bg);
		border-right: 1px solid var(--sidebar-border);
		padding: 14px 8px 16px;
		box-sizing: border-box;
		flex-direction: column;
		align-items: center;
		flex-shrink: 0;
	}

	.rail-brand {
		padding-bottom: 16px;
		cursor: pointer;
	}

	.rail-nav {
		flex: 1;
		width: 100%;
		flex-direction: column;
		gap: 6px;
	}

	.rail-item {
		width: 100%;
		padding: 9px 4px;
		border-radius: 10px;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: 4px;
		cursor: pointer;
		transition: background-color 0.16s ease;
	}

	.rail-item:hover {
		background-color: var(--sidebar-hover-bg);
	}

	.rail-item-active {
		background-color: var(--rail-active-bg);
		box-shadow: var(--shadow-xs);
	}

	.rail-label {
		font-size: 11px;
		color: var(--rail-text);
		font-weight: 500;
	}

	.rail-label-active {
		color: var(--rail-active-text);
		font-weight: 600;
	}

	.rail-bottom {
		flex-direction: column;
		align-items: center;
		gap: 10px;
		padding-top: 12px;
		border-top: 1px solid var(--sidebar-border);
		width: 100%;
	}

	.rail-avatar {
		width: 32px;
		height: 32px;
		border-radius: 50%;
		background-color: var(--gold-soft);
		align-items: center;
		justify-content: center;
	}

	.rail-logout {
		width: 32px;
		height: 32px;
		border-radius: 8px;
		align-items: center;
		justify-content: center;
		cursor: pointer;
	}

	.rail-logout:hover {
		background-color: var(--sidebar-hover-bg);
	}

	/* === 双列菜单：右侧子面板 === */
	.dual-sub {
		width: 186px;
		height: 100vh;
		background-color: var(--sidebar-bg);
		border-right: 1px solid var(--sidebar-border);
		padding: 18px 12px 16px;
		box-sizing: border-box;
		flex-direction: column;
		flex-shrink: 0;
	}

	.sub-head {
		padding: 2px 10px 16px;
		border-bottom: 1px solid var(--sidebar-border);
		flex-direction: column;
	}

	.sub-brand {
		font-size: 16px;
		font-weight: 700;
		color: var(--sidebar-text-active);
		letter-spacing: 0.04em;
	}

	.sub-group-name {
		font-size: 11.5px;
		color: var(--sidebar-muted);
		margin-top: 4px;
	}

	.sub-nav {
		flex: 1;
		margin-top: 14px;
		gap: 4px;
		flex-direction: column;
	}

	.sub-footer {
		padding: 12px 10px 2px;
		border-top: 1px solid var(--sidebar-border);
	}

	.sub-footer-text {
		font-size: 11.5px;
		color: var(--sidebar-muted);
	}

	/* === 单列菜单 === */
	.sidebar {
		width: 232px;
		height: 100vh;
		padding: 18px 12px 16px;
		box-sizing: border-box;
		flex-direction: column;
		background-color: var(--sidebar-bg);
		border-right: 1px solid var(--sidebar-border);
		flex-shrink: 0;
		transition: width 0.2s ease;
	}

	.sidebar-collapsed {
		width: 68px;
		align-items: center;
	}

	.brand {
		flex-direction: row;
		align-items: center;
		padding: 2px 8px 18px;
		border-bottom: 1px solid var(--sidebar-border);
		cursor: pointer;
	}

	.sidebar-collapsed .brand {
		justify-content: center;
		padding-left: 0;
		padding-right: 0;
		width: 100%;
	}

	.brand-mark {
		width: 34px;
		height: 34px;
		border-radius: 9px;
		background-color: var(--gold);
		align-items: center;
		justify-content: center;
		flex-shrink: 0;
	}

	.brand-mark-text {
		font-size: 16px;
		color: var(--accent-contrast);
		line-height: 1;
	}

	.brand-text {
		margin-left: 11px;
		flex-direction: column;
	}

	.brand-title {
		font-size: 15.5px;
		font-weight: 700;
		color: var(--sidebar-text-active);
		letter-spacing: 0.04em;
		line-height: 1.2;
	}

	.brand-sub {
		font-size: 11px;
		color: var(--sidebar-muted);
		margin-top: 2px;
	}

	.nav-scroll {
		flex: 1;
		margin-top: 12px;
	}

	.nav-group {
		margin-bottom: 14px;
		flex-direction: column;
		gap: 3px;
	}

	.nav-group-title {
		font-size: 11px;
		font-weight: 500;
		color: var(--sidebar-muted);
		padding: 4px 10px 6px;
		letter-spacing: 0.04em;
	}

	.nav-item {
		height: 38px;
		padding-left: 11px;
		padding-right: 11px;
		border-radius: 8px;
		flex-direction: row;
		align-items: center;
		cursor: pointer;
		transition: background-color 0.15s ease;
	}

	.sidebar-collapsed .nav-item {
		justify-content: center;
		padding-left: 0;
		padding-right: 0;
	}

	.nav-item:hover {
		background-color: var(--sidebar-hover-bg);
	}

	.nav-item-active {
		background-color: var(--sidebar-active-bg);
	}

	.nav-label {
		margin-left: 10px;
		font-size: 13.5px;
		color: var(--sidebar-text);
		font-weight: 500;
	}

	.nav-label-active {
		color: var(--sidebar-text-active);
		font-weight: 600;
	}

	.sidebar-bottom {
		border-top: 1px solid var(--sidebar-border);
		padding-top: 12px;
		width: 100%;
	}

	.admin-row {
		flex-direction: row;
		align-items: center;
		padding: 4px 6px;
		border-radius: 8px;
	}

	.sidebar-collapsed .admin-row {
		justify-content: center;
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
		color: var(--sidebar-text-active);
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.admin-role {
		font-size: 11px;
		color: var(--sidebar-muted);
	}

	.logout-icon-btn {
		width: 30px;
		height: 30px;
		border-radius: 6px;
		align-items: center;
		justify-content: center;
		cursor: pointer;
	}

	.logout-icon-btn:hover {
		background-color: var(--sidebar-hover-bg);
	}

	/* === 右侧主区与顶栏 === */
	.main {
		flex: 1;
		min-width: 0;
		height: 100vh;
		flex-direction: column;
	}

	.header {
		height: 58px;
		padding-left: 20px;
		padding-right: 24px;
		background-color: var(--header-bg);
		border-bottom: 1px solid var(--line);
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		backdrop-filter: blur(12px);
		flex-shrink: 0;
	}

	.header-left {
		flex-direction: row;
		align-items: center;
		gap: 12px;
		min-width: 0;
	}

	.icon-btn {
		width: 32px;
		height: 32px;
		border-radius: 7px;
		align-items: center;
		justify-content: center;
		cursor: pointer;
		transition: background-color 0.15s ease;
	}

	.icon-btn:hover {
		background-color: var(--hover-bg);
	}

	.breadcrumb {
		flex-direction: row;
		align-items: center;
		gap: 8px;
	}

	.crumb-group {
		font-size: 13px;
		color: var(--muted);
	}

	.crumb-sep {
		font-size: 12px;
		color: var(--faint);
	}

	.crumb-title {
		font-size: 14.5px;
		font-weight: 600;
		color: var(--ink);
	}

	.crumb-sub {
		font-size: 12px;
		color: var(--muted);
		margin-left: 4px;
	}

	.header-right {
		flex-direction: row;
		align-items: center;
		gap: 10px;
	}

	.quick-pill {
		height: 28px;
		padding: 0 10px;
		border-radius: 7px;
		background-color: var(--paper);
		border: 1px solid var(--line);
		flex-direction: row;
		align-items: center;
		gap: 5px;
		cursor: pointer;
		transition: border-color 0.15s ease;
	}

	.quick-pill:hover {
		border-color: var(--line-strong);
	}

	.quick-pill-text {
		font-size: 12px;
		color: var(--ink-soft);
	}

	.header-date {
		font-size: 12px;
		color: var(--muted);
		padding: 4px 10px;
		border-radius: 7px;
		background-color: var(--paper);
	}

	.pref-btn {
		height: 32px;
		padding: 0 12px;
		border-radius: 8px;
		border: 1px solid var(--line-strong);
		background-color: var(--paper-card);
		flex-direction: row;
		align-items: center;
		gap: 6px;
		cursor: pointer;
		transition: border-color 0.15s ease, background-color 0.15s ease;
	}

	.pref-btn:hover {
		border-color: var(--gold);
		background-color: var(--hover-bg);
	}

	.pref-btn-text {
		font-size: 12.5px;
		font-weight: 500;
		color: var(--ink);
	}

	/* === 多标签页栏 === */
	.tabbar {
		height: 40px;
		padding: 0 16px 0 20px;
		background-color: var(--tab-bg);
		border-bottom: 1px solid var(--line);
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		flex-shrink: 0;
	}

	.tabs-scroll {
		flex: 1;
		min-width: 0;
	}

	.tabs-list {
		flex-direction: row;
		align-items: center;
		gap: 6px;
		height: 40px;
	}

	.tab-item {
		height: 28px;
		padding: 0 10px;
		border-radius: 7px;
		background-color: transparent;
		border: 1px solid transparent;
		flex-direction: row;
		align-items: center;
		gap: 6px;
		cursor: pointer;
		flex-shrink: 0;
		transition: background-color 0.14s ease, border-color 0.14s ease;
	}

	.tab-item:hover {
		background-color: var(--hover-bg);
	}

	.tab-item-active {
		background-color: var(--paper-card);
		border-color: var(--line);
		box-shadow: var(--shadow-xs);
	}

	.tab-dot {
		width: 6px;
		height: 6px;
		border-radius: 50%;
		background-color: var(--gold);
	}

	.tab-text {
		font-size: 12.5px;
		color: var(--muted);
		font-weight: 500;
	}

	.tab-text-active {
		color: var(--ink);
		font-weight: 600;
	}

	.tab-close {
		width: 16px;
		height: 16px;
		border-radius: 4px;
		align-items: center;
		justify-content: center;
	}

	.tab-close:hover {
		background-color: var(--line);
	}

	.tab-more-wrap {
		position: relative;
		margin-left: 8px;
	}

	.tab-more-btn {
		width: 28px;
		height: 28px;
		border-radius: 6px;
		align-items: center;
		justify-content: center;
		cursor: pointer;
	}

	.tab-more-btn:hover {
		background-color: var(--hover-bg);
	}

	.tab-dropdown {
		position: absolute;
		top: 34px;
		right: 0;
		width: 132px;
		padding: 5px;
		border-radius: 9px;
		background-color: var(--paper-card);
		border: 1px solid var(--line);
		box-shadow: var(--shadow-md);
		z-index: 60;
	}

	.tab-dropdown-item {
		padding: 7px 10px;
		border-radius: 6px;
		cursor: pointer;
	}

	.tab-dropdown-item:hover {
		background-color: var(--hover-bg);
	}

	.tab-dropdown-text {
		font-size: 12.5px;
		color: var(--ink-soft);
	}

	.content {
		flex: 1;
		background-color: transparent;
	}

	.nav-mask {
		position: fixed;
		left: 0;
		right: 0;
		top: 0;
		bottom: 0;
		background-color: rgba(24, 23, 21, 0.42);
		z-index: 78;
	}

	@media (max-width: 960px) {
		.crumb-sub,
		.header-date {
			display: none;
		}
	}

	/* 手机端：侧栏改为抽屉，主区占满宽度 */
	@media (max-width: 900px) {
		.dual-rail,
		.sidebar {
			position: fixed;
			left: 0;
			top: 0;
			bottom: 0;
			height: 100vh;
			z-index: 82;
			transform: translateX(-100%);
			transition: transform 0.22s ease;
			box-shadow: var(--shadow-md);
		}

		.dual-sub {
			position: fixed;
			left: 66px;
			top: 0;
			bottom: 0;
			width: 196px;
			height: 100vh;
			z-index: 81;
			transform: translateX(-282px);
			transition: transform 0.22s ease;
			box-shadow: var(--shadow-md);
		}

		.sidebar {
			width: 246px;
		}

		.nav-open .dual-rail,
		.nav-open .dual-sub,
		.nav-open .sidebar {
			transform: translateX(0);
		}

		.header {
			height: 54px;
			padding-left: 12px;
			padding-right: 12px;
			gap: 8px;
		}

		.header-left {
			flex: 1;
			min-width: 0;
		}

		.breadcrumb {
			min-width: 0;
			flex-wrap: nowrap;
			overflow: hidden;
		}

		.crumb-group,
		.crumb-sep,
		.quick-pill {
			display: none;
		}

		.crumb-title {
			font-size: 14px;
			overflow: hidden;
			text-overflow: ellipsis;
			white-space: nowrap;
		}

		.header-right {
			gap: 6px;
		}

		.pref-btn {
			padding: 0 9px;
		}

		.pref-btn-text {
			display: none;
		}

		.tabbar {
			padding: 0 8px 0 12px;
		}

		.content {
			width: 100%;
		}
	}
</style>
