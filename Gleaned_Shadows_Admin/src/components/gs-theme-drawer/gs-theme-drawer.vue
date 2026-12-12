<template>
	<view v-if="visible" class="drawer-mask" @click="emit('close')">
		<view class="drawer-panel" @click.stop>
			<view class="drawer-head">
				<view class="drawer-head-left">
					<text class="drawer-title">界面风格与布局</text>
					<text class="drawer-sub">实时生效，配置自动保存在本地</text>
				</view>
				<view class="drawer-close" @click="emit('close')">
					<gs-icon name="x" :size="16" color="var(--muted)"></gs-icon>
				</view>
			</view>

			<scroll-view class="drawer-body" scroll-y="true">
				<!-- 整体风格 -->
				<view class="pref-section">
					<text class="pref-label">整体风格</text>
					<view class="theme-grid">
						<view
							v-for="item in THEME_OPTIONS"
							:key="item.id"
							:class="layoutPrefs.theme === item.id ? 'theme-card theme-card-active' : 'theme-card'"
							@click="setThemeMode(item.id)"
						>
							<view class="theme-preview" :style="{ backgroundColor: item.canvas }">
								<view class="tp-side" :style="{ backgroundColor: item.sidebar }"></view>
								<view class="tp-main">
									<view class="tp-bar" :style="{ backgroundColor: item.card }"></view>
									<view class="tp-body">
										<view class="tp-box" :style="{ backgroundColor: item.card }"></view>
										<view class="tp-box tp-box-sm" :style="{ backgroundColor: item.card }"></view>
									</view>
								</view>
							</view>
							<view class="theme-meta">
								<text class="theme-name">{{ item.name }}</text>
								<view v-if="layoutPrefs.theme === item.id" class="theme-dot"></view>
							</view>
						</view>
					</view>
				</view>

				<!-- 主题主色 -->
				<view class="pref-section">
					<text class="pref-label">主题主色</text>
					<view class="accent-row">
						<view
							v-for="item in ACCENT_OPTIONS"
							:key="item.id"
							:class="layoutPrefs.accent === item.id ? 'accent-item accent-item-active' : 'accent-item'"
							@click="setAccent(item.id)"
						>
							<view class="accent-dot" :style="{ backgroundColor: item.primary }">
								<gs-icon v-if="layoutPrefs.accent === item.id" name="check" :size="12" color="#ffffff"></gs-icon>
							</view>
							<text class="accent-name">{{ item.name }}</text>
						</view>
					</view>
				</view>

				<!-- 导航模式：双列 / 单列 -->
				<view class="pref-section">
					<text class="pref-label">导航菜单结构</text>
					<view class="mode-grid">
						<view
							:class="layoutPrefs.menuMode === 'dual' ? 'mode-card mode-card-active' : 'mode-card'"
							@click="setMenuMode('dual')"
						>
							<view class="mode-preview">
								<view class="mp-rail"></view>
								<view class="mp-sub"></view>
								<view class="mp-canvas"></view>
							</view>
							<text class="mode-title">双列菜单</text>
							<text class="mode-desc">一级图标轨 + 二级子面板</text>
						</view>
						<view
							:class="layoutPrefs.menuMode === 'single' ? 'mode-card mode-card-active' : 'mode-card'"
							@click="setMenuMode('single')"
						>
							<view class="mode-preview">
								<view class="mp-single"></view>
								<view class="mp-canvas"></view>
							</view>
							<text class="mode-title">单列菜单</text>
							<text class="mode-desc">经典分组侧栏，支持折叠</text>
						</view>
					</view>
				</view>

				<!-- 布局密度：紧凑 / 适中 / 宽松 -->
				<view class="pref-section">
					<text class="pref-label">布局密度</text>
					<view class="density-bar">
						<view
							v-for="item in DENSITY_OPTIONS"
							:key="item.id"
							:class="layoutPrefs.density === item.id ? 'density-opt density-opt-active' : 'density-opt'"
							@click="setDensity(item.id)"
						>
							<text :class="layoutPrefs.density === item.id ? 'density-text density-text-active' : 'density-text'">{{ item.name }}</text>
						</view>
					</view>
					<text class="pref-hint">同步调整页面留白、卡片内边距与表格行高</text>
				</view>

				<!-- 页面标签控制 -->
				<view class="pref-section">
					<text class="pref-label">多标签页</text>
					<view class="switch-row" @click="setShowTabs(!layoutPrefs.showTabs)">
						<view class="switch-info">
							<text class="switch-title">显示页面标签栏</text>
							<text class="switch-desc">在顶部展示已打开页面，快速切换</text>
						</view>
						<view :class="layoutPrefs.showTabs ? 'toggle toggle-on' : 'toggle'">
							<view class="toggle-knob"></view>
						</view>
					</view>
					<view class="switch-row" @click="setKeepTabs(!layoutPrefs.keepTabs)">
						<view class="switch-info">
							<text class="switch-title">页面标签保持</text>
							<text class="switch-desc">刷新页面或重新进入时恢复标签历史</text>
						</view>
						<view :class="layoutPrefs.keepTabs ? 'toggle toggle-on' : 'toggle'">
							<view class="toggle-knob"></view>
						</view>
					</view>
				</view>
			</scroll-view>

			<view class="drawer-footer">
				<view class="reset-btn" @click="onReset">
					<gs-icon name="refresh" :size="14" color="var(--ink-soft)"></gs-icon>
					<text class="reset-text">恢复默认风格</text>
				</view>
			</view>
		</view>
	</view>
</template>

<script setup lang="ts">
	import gsIcon from '../gs-icon/gs-icon.vue'
	import {
		ACCENT_OPTIONS,
		DENSITY_OPTIONS,
		THEME_OPTIONS,
		layoutPrefs,
		resetLayoutPrefs,
		setAccent,
		setDensity,
		setKeepTabs,
		setMenuMode,
		setShowTabs,
		setThemeMode
	} from '../../stores/layout'

	defineProps({
		visible: {
			type: Boolean,
			default: false
		}
	})

	const emit = defineEmits(['close'])

	function onReset() {
		resetLayoutPrefs()
		uni.showToast({ title: '已恢复默认风格', icon: 'none' })
	}
</script>

<style>
	.drawer-mask {
		position: fixed;
		left: 0;
		right: 0;
		top: 0;
		bottom: 0;
		z-index: 200;
		background-color: rgba(15, 18, 25, 0.42);
		backdrop-filter: blur(4px);
		flex-direction: row;
		justify-content: flex-end;
	}

	.drawer-panel {
		width: 360px;
		max-width: 92vw;
		height: 100vh;
		background-color: var(--paper-card);
		border-left: 1px solid var(--line);
		box-shadow: var(--shadow-md);
		flex-direction: column;
	}

	.drawer-head {
		padding: 20px 22px 16px;
		border-bottom: 1px solid var(--line);
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
	}

	.drawer-head-left {
		flex-direction: column;
	}

	.drawer-title {
		font-size: 16px;
		font-weight: 600;
		color: var(--ink);
	}

	.drawer-sub {
		font-size: 12px;
		color: var(--muted);
		margin-top: 2px;
	}

	.drawer-close {
		width: 30px;
		height: 30px;
		border-radius: 8px;
		align-items: center;
		justify-content: center;
		cursor: pointer;
	}

	.drawer-close:hover {
		background-color: var(--hover-bg);
	}

	.drawer-body {
		flex: 1;
		padding: 18px 22px;
		box-sizing: border-box;
	}

	.pref-section {
		margin-bottom: 24px;
		flex-direction: column;
	}

	.pref-label {
		font-size: 12.5px;
		font-weight: 600;
		color: var(--ink);
		margin-bottom: 12px;
	}

	.pref-hint {
		font-size: 11.5px;
		color: var(--muted);
		margin-top: 8px;
	}

	.theme-grid {
		display: grid;
		grid-template-columns: repeat(2, minmax(0, 1fr));
		gap: 10px;
	}

	.theme-card {
		border: 1.5px solid var(--line);
		border-radius: 10px;
		padding: 8px;
		cursor: pointer;
		transition: border-color 0.16s ease, box-shadow 0.16s ease;
	}

	.theme-card:hover {
		border-color: var(--line-strong);
	}

	.theme-card-active {
		border-color: var(--gold);
		box-shadow: 0 0 0 2px var(--gold-soft);
	}

	.theme-preview {
		height: 52px;
		border-radius: 6px;
		overflow: hidden;
		border: 1px solid var(--line);
		flex-direction: row;
	}

	.tp-side {
		width: 28%;
		height: 100%;
	}

	.tp-main {
		flex: 1;
		padding: 5px;
		gap: 4px;
		flex-direction: column;
	}

	.tp-bar {
		height: 8px;
		border-radius: 2px;
	}

	.tp-body {
		flex: 1;
		flex-direction: row;
		gap: 4px;
	}

	.tp-box {
		flex: 1.3;
		border-radius: 3px;
	}

	.tp-box-sm {
		flex: 0.7;
	}

	.theme-meta {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		margin-top: 8px;
		padding: 0 2px;
	}

	.theme-name {
		font-size: 12.5px;
		font-weight: 500;
		color: var(--ink);
	}

	.theme-dot {
		width: 7px;
		height: 7px;
		border-radius: 50%;
		background-color: var(--gold);
	}

	.accent-row {
		flex-direction: row;
		justify-content: space-between;
		gap: 6px;
	}

	.accent-item {
		flex: 1;
		align-items: center;
		padding: 8px 4px;
		border-radius: 8px;
		border: 1px solid transparent;
		cursor: pointer;
		transition: background-color 0.14s ease, border-color 0.14s ease;
	}

	.accent-item:hover {
		background-color: var(--hover-bg);
	}

	.accent-item-active {
		background-color: var(--gold-soft);
		border-color: var(--gold);
	}

	.accent-dot {
		width: 24px;
		height: 24px;
		border-radius: 50%;
		align-items: center;
		justify-content: center;
	}

	.accent-name {
		font-size: 11px;
		color: var(--ink-soft);
		margin-top: 6px;
	}

	.mode-grid {
		display: grid;
		grid-template-columns: repeat(2, minmax(0, 1fr));
		gap: 10px;
	}

	.mode-card {
		border: 1.5px solid var(--line);
		border-radius: 10px;
		padding: 10px;
		cursor: pointer;
		transition: border-color 0.16s ease;
	}

	.mode-card:hover {
		border-color: var(--line-strong);
	}

	.mode-card-active {
		border-color: var(--gold);
		background-color: var(--gold-soft);
	}

	.mode-preview {
		height: 44px;
		border-radius: 6px;
		overflow: hidden;
		border: 1px solid var(--line);
		background-color: var(--paper);
		flex-direction: row;
	}

	.mp-rail {
		width: 16%;
		background-color: #141923;
	}

	.mp-sub {
		width: 24%;
		background-color: var(--paper-card);
		border-right: 1px solid var(--line);
	}

	.mp-single {
		width: 34%;
		background-color: #141923;
	}

	.mp-canvas {
		flex: 1;
		background-color: var(--paper);
	}

	.mode-title {
		font-size: 13px;
		font-weight: 600;
		color: var(--ink);
		margin-top: 8px;
	}

	.mode-desc {
		font-size: 11px;
		color: var(--muted);
		margin-top: 2px;
	}

	.density-bar {
		flex-direction: row;
		padding: 3px;
		border-radius: 9px;
		background-color: var(--paper);
		border: 1px solid var(--line);
	}

	.density-opt {
		flex: 1;
		height: 32px;
		border-radius: 7px;
		align-items: center;
		justify-content: center;
		cursor: pointer;
		transition: background-color 0.15s ease;
	}

	.density-opt-active {
		background-color: var(--paper-card);
		box-shadow: var(--shadow-xs);
	}

	.density-text {
		font-size: 12.5px;
		color: var(--muted);
		font-weight: 500;
	}

	.density-text-active {
		color: var(--ink);
		font-weight: 600;
	}

	.switch-row {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		padding: 10px 0;
		border-bottom: 1px solid var(--line);
		cursor: pointer;
	}

	.switch-row:last-child {
		border-bottom-width: 0;
	}

	.switch-info {
		flex: 1;
		padding-right: 12px;
		flex-direction: column;
	}

	.switch-title {
		font-size: 13px;
		font-weight: 500;
		color: var(--ink);
	}

	.switch-desc {
		font-size: 11.5px;
		color: var(--muted);
		margin-top: 2px;
	}

	.toggle {
		width: 38px;
		height: 22px;
		border-radius: 11px;
		background-color: var(--line-strong);
		padding: 2px;
		box-sizing: border-box;
		flex-direction: row;
		align-items: center;
		transition: background-color 0.18s ease;
		flex-shrink: 0;
	}

	.toggle-on {
		background-color: var(--gold);
		justify-content: flex-end;
	}

	.toggle-knob {
		width: 18px;
		height: 18px;
		border-radius: 50%;
		background-color: #ffffff;
		box-shadow: 0 1px 3px rgba(0, 0, 0, 0.22);
	}

	.drawer-footer {
		padding: 14px 22px 18px;
		border-top: 1px solid var(--line);
	}

	.reset-btn {
		height: 38px;
		border-radius: 8px;
		border: 1px solid var(--line-strong);
		background-color: var(--paper-soft);
		flex-direction: row;
		align-items: center;
		justify-content: center;
		gap: 8px;
		cursor: pointer;
		transition: background-color 0.15s ease;
	}

	.reset-btn:hover {
		background-color: var(--hover-bg);
	}

	.reset-text {
		font-size: 13px;
		font-weight: 500;
		color: var(--ink-soft);
	}
</style>
