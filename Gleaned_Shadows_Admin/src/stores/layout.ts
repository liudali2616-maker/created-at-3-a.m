import { computed, reactive } from 'vue'

export type AdminThemeMode = 'light' | 'dark-sidebar' | 'dark' | 'warm'
export type AdminAccentId = 'indigo' | 'amber' | 'blue' | 'emerald' | 'slate'
export type AdminMenuMode = 'single' | 'dual'
export type AdminDensity = 'compact' | 'default' | 'relaxed'

export interface AdminTab {
	key: string
	title: string
	url: string
	closable: boolean
}

export interface AdminLayoutPrefs {
	theme: AdminThemeMode
	accent: AdminAccentId
	menuMode: AdminMenuMode
	collapsed: boolean
	density: AdminDensity
	showTabs: boolean
	keepTabs: boolean
}

const PREFS_KEY = 'gs_admin_layout_prefs_v1'
const TABS_KEY = 'gs_admin_tabs_v1'

export const DEFAULT_PREFS: AdminLayoutPrefs = {
	theme: 'dark-sidebar',
	accent: 'amber',
	menuMode: 'dual',
	collapsed: false,
	density: 'default',
	showTabs: true,
	keepTabs: true
}

export const THEME_OPTIONS: { id: AdminThemeMode; name: string; desc: string; sidebar: string; canvas: string; card: string }[] = [
	{ id: 'dark-sidebar', name: '曜石侧栏', desc: '深色导航配纯净亮白内容区', sidebar: '#14171F', canvas: '#F3F4F6', card: '#FFFFFF' },
	{ id: 'light', name: '极简纯白', desc: '通透明亮的无边界现代工作台', sidebar: '#FFFFFF', canvas: '#F5F6F8', card: '#FFFFFF' },
	{ id: 'warm', name: '暖纸书房', desc: '温润象牙纸白与柔和层次', sidebar: '#FBFAF8', canvas: '#F7F6F3', card: '#FFFFFF' },
	{ id: 'dark', name: '深邃暗夜', desc: '低眩光沉浸式夜间管理台', sidebar: '#151821', canvas: '#0D1017', card: '#161A24' }
]

export const ACCENT_OPTIONS: { id: AdminAccentId; name: string; primary: string; deep: string; soft: string; softDark: string }[] = [
	{ id: 'amber', name: '琥珀金', primary: '#A97B3A', deep: '#855C24', soft: '#F5ECDC', softDark: 'rgba(205, 166, 99, 0.16)' },
	{ id: 'indigo', name: '靛蓝紫', primary: '#4F46E5', deep: '#3730A3', soft: '#EEF2FF', softDark: 'rgba(129, 140, 248, 0.18)' },
	{ id: 'blue', name: '钴海蓝', primary: '#2563EB', deep: '#1D4ED8', soft: '#EFF6FF', softDark: 'rgba(96, 165, 250, 0.18)' },
	{ id: 'emerald', name: '松石绿', primary: '#059669', deep: '#047857', soft: '#ECFDF5', softDark: 'rgba(52, 211, 153, 0.16)' },
	{ id: 'slate', name: '墨曜黑', primary: '#27272A', deep: '#18181B', soft: '#F4F4F5', softDark: 'rgba(228, 228, 231, 0.14)' }
]

export const DENSITY_OPTIONS: { id: AdminDensity; name: string; pagePad: string; cardPad: string; cellPy: string; gap: string; fontSize: string }[] = [
	{ id: 'compact', name: '紧凑', pagePad: '16px 20px 32px', cardPad: '16px', cellPy: '9px', gap: '12px', fontSize: '13px' },
	{ id: 'default', name: '适中', pagePad: '24px 32px 44px', cardPad: '22px', cellPy: '13px', gap: '16px', fontSize: '14px' },
	{ id: 'relaxed', name: '宽松', pagePad: '32px 42px 56px', cardPad: '28px', cellPy: '17px', gap: '22px', fontSize: '14.5px' }
]

export const PINNED_TAB: AdminTab = {
	key: 'dashboard',
	title: '数据概览',
	url: '/pages/index/index',
	closable: false
}

function loadPrefs(): AdminLayoutPrefs {
	try {
		const raw: any = uni.getStorageSync(PREFS_KEY)
		if (raw != null && typeof raw === 'object') {
			return {
				theme: THEME_OPTIONS.some((t) => t.id === raw.theme) ? raw.theme : DEFAULT_PREFS.theme,
				accent: ACCENT_OPTIONS.some((a) => a.id === raw.accent) ? raw.accent : DEFAULT_PREFS.accent,
				menuMode: raw.menuMode === 'single' || raw.menuMode === 'dual' ? raw.menuMode : DEFAULT_PREFS.menuMode,
				collapsed: Boolean(raw.collapsed),
				density: DENSITY_OPTIONS.some((d) => d.id === raw.density) ? raw.density : DEFAULT_PREFS.density,
				showTabs: typeof raw.showTabs === 'boolean' ? raw.showTabs : DEFAULT_PREFS.showTabs,
				keepTabs: typeof raw.keepTabs === 'boolean' ? raw.keepTabs : DEFAULT_PREFS.keepTabs
			}
		}
	} catch (e) {
		// 忽略存储读取异常
	}
	return { ...DEFAULT_PREFS }
}

function loadTabs(keepTabs: boolean): AdminTab[] {
	if (!keepTabs) {
		return [{ ...PINNED_TAB }]
	}
	try {
		const raw: any = uni.getStorageSync(TABS_KEY)
		if (Array.isArray(raw) && raw.length > 0) {
			const valid: AdminTab[] = raw.filter((item: any) => item && typeof item.key === 'string' && typeof item.url === 'string')
			if (!valid.some((t) => t.key === PINNED_TAB.key)) {
				valid.unshift({ ...PINNED_TAB })
			}
			return valid
		}
	} catch (e) {
		// 忽略存储读取异常
	}
	return [{ ...PINNED_TAB }]
}

export const layoutPrefs = reactive<AdminLayoutPrefs>(loadPrefs())
export const openedTabs = reactive<AdminTab[]>(loadTabs(layoutPrefs.keepTabs))

function savePrefs() {
	try {
		uni.setStorageSync(PREFS_KEY, {
			theme: layoutPrefs.theme,
			accent: layoutPrefs.accent,
			menuMode: layoutPrefs.menuMode,
			collapsed: layoutPrefs.collapsed,
			density: layoutPrefs.density,
			showTabs: layoutPrefs.showTabs,
			keepTabs: layoutPrefs.keepTabs
		})
	} catch (e) {
		// 忽略存储写入异常
	}
}

function saveTabs() {
	if (!layoutPrefs.keepTabs) {
		try {
			uni.removeStorageSync(TABS_KEY)
		} catch (e) {
			// ignore
		}
		return
	}
	try {
		uni.setStorageSync(TABS_KEY, openedTabs.map((t) => ({ ...t })))
	} catch (e) {
		// ignore
	}
}

export function buildAdminCssVars(): Record<string, string> {
	const accentObj = ACCENT_OPTIONS.find((a) => a.id === layoutPrefs.accent) || ACCENT_OPTIONS[0]
	const densityObj = DENSITY_OPTIONS.find((d) => d.id === layoutPrefs.density) || DENSITY_OPTIONS[1]
	const isDark = layoutPrefs.theme === 'dark'
	const isDarkSidebar = layoutPrefs.theme === 'dark-sidebar' || isDark
	const isWarm = layoutPrefs.theme === 'warm'

	const accentPrimary = isDark && accentObj.id === 'slate' ? '#E4E4E7' : accentObj.primary
	const accentDeep = isDark && accentObj.id === 'slate' ? '#FFFFFF' : accentObj.deep
	const accentSoft = isDark ? accentObj.softDark : accentObj.soft
	const accentContrast = isDark && accentObj.id === 'slate' ? '#18181B' : '#FFFFFF'

	return {
		'--ink': isDark ? '#F1F3F7' : isWarm ? '#181715' : '#111827',
		'--ink-soft': isDark ? '#CBD2DE' : isWarm ? '#3D3A35' : '#374151',
		'--paper': isDark ? '#0D1017' : isWarm ? '#F7F6F3' : '#F3F4F6',
		'--paper-soft': isDark ? '#141824' : isWarm ? '#FBFAF8' : '#F9FAFB',
		'--paper-card': isDark ? '#161A24' : '#FFFFFF',
		'--muted': isDark ? '#8B94A7' : isWarm ? '#7B766D' : '#6B7280',
		'--faint': isDark ? '#5C6475' : isWarm ? '#A8A298' : '#9CA3AF',
		'--line': isDark ? '#252B3B' : isWarm ? '#EAE6DF' : '#E5E7EB',
		'--line-strong': isDark ? '#323A4E' : isWarm ? '#DCD6CC' : '#D1D5DB',
		'--hover-bg': isDark ? '#1E2433' : isWarm ? '#F4F2EE' : '#F3F4F6',
		'--table-head-bg': isDark ? '#1B202D' : isWarm ? '#FAFAF7' : '#F9FAFB',
		'--gold': accentPrimary,
		'--gold-deep': accentDeep,
		'--gold-soft': accentSoft,
		'--accent-contrast': accentContrast,
		'--danger': isDark ? '#F87171' : '#DC2626',
		'--danger-soft': isDark ? 'rgba(248, 113, 113, 0.14)' : '#FEF2F2',
		'--success': isDark ? '#34D399' : '#15803D',
		'--success-soft': isDark ? 'rgba(52, 211, 153, 0.14)' : '#ECFDF5',
		'--rail-bg': isDark ? '#0B0E14' : isDarkSidebar ? '#0F131C' : isWarm ? '#F3F1EC' : '#F3F4F6',
		'--rail-text': isDarkSidebar ? '#8D97AB' : '#6B7280',
		'--rail-active-bg': isDarkSidebar ? 'rgba(255, 255, 255, 0.1)' : '#FFFFFF',
		'--rail-active-text': isDarkSidebar ? '#FFFFFF' : accentPrimary,
		'--sidebar-bg': isDark ? '#151821' : isDarkSidebar ? '#141923' : isWarm ? '#FBFAF8' : '#FFFFFF',
		'--sidebar-border': isDark ? '#232938' : isDarkSidebar ? '#222938' : isWarm ? '#EAE6DF' : '#E5E7EB',
		'--sidebar-text': isDarkSidebar ? '#A0A9BA' : '#4B5563',
		'--sidebar-text-active': isDarkSidebar ? '#FFFFFF' : accentPrimary,
		'--sidebar-active-bg': isDarkSidebar ? 'rgba(255, 255, 255, 0.08)' : accentSoft,
		'--sidebar-hover-bg': isDarkSidebar ? 'rgba(255, 255, 255, 0.05)' : '#F3F4F6',
		'--sidebar-muted': isDarkSidebar ? '#697386' : '#9CA3AF',
		'--header-bg': isDark ? 'rgba(22, 26, 36, 0.88)' : 'rgba(255, 255, 255, 0.88)',
		'--tab-bg': isDark ? '#121620' : isWarm ? '#FAF9F6' : '#FAFAFB',
		'--shadow-xs': isDark ? '0 1px 2px rgba(0, 0, 0, 0.35)' : '0 1px 2px rgba(17, 24, 39, 0.04)',
		'--shadow-sm': isDark ? '0 4px 16px -4px rgba(0, 0, 0, 0.45)' : '0 2px 10px -2px rgba(17, 24, 39, 0.06)',
		'--shadow-md': isDark ? '0 20px 44px -12px rgba(0, 0, 0, 0.65)' : '0 18px 42px -12px rgba(17, 24, 39, 0.16)',
		'--gs-page-pad': densityObj.pagePad,
		'--gs-card-pad': densityObj.cardPad,
		'--gs-cell-py': densityObj.cellPy,
		'--gs-gap': densityObj.gap,
		'--gs-font-base': densityObj.fontSize
	}
}

export const adminThemeStyle = computed(() => buildAdminCssVars())

export function applyAdminTheme() {
	// #ifdef H5
	const doc: any = (globalThis as any).document
	if (doc != null && doc.documentElement != null) {
		const vars = buildAdminCssVars()
		const root = doc.documentElement
		Object.keys(vars).forEach((key) => {
			root.style.setProperty(key, vars[key])
		})
		if (doc.body != null) {
			doc.body.style.backgroundColor = vars['--paper']
			doc.body.style.color = vars['--ink']
		}
	}
	// #endif
}

export function setThemeMode(theme: AdminThemeMode) {
	layoutPrefs.theme = theme
	savePrefs()
	applyAdminTheme()
}

export function setAccent(accent: AdminAccentId) {
	layoutPrefs.accent = accent
	savePrefs()
	applyAdminTheme()
}

export function setMenuMode(mode: AdminMenuMode) {
	layoutPrefs.menuMode = mode
	if (mode === 'dual') {
		layoutPrefs.collapsed = false
	}
	savePrefs()
}

export function toggleCollapsed() {
	layoutPrefs.collapsed = !layoutPrefs.collapsed
	savePrefs()
}

export function setDensity(density: AdminDensity) {
	layoutPrefs.density = density
	savePrefs()
	applyAdminTheme()
}

export function setShowTabs(show: boolean) {
	layoutPrefs.showTabs = show
	savePrefs()
}

export function setKeepTabs(keep: boolean) {
	layoutPrefs.keepTabs = keep
	savePrefs()
	saveTabs()
}

export function resetLayoutPrefs() {
	Object.assign(layoutPrefs, DEFAULT_PREFS)
	savePrefs()
	applyAdminTheme()
}

export function ensureTab(tab: { key: string; title: string; url: string }) {
	if (!tab.key || !tab.url) {
		return
	}
	const existing = openedTabs.find((item) => item.key === tab.key)
	if (existing) {
		existing.title = tab.title
		existing.url = tab.url
	} else {
		openedTabs.push({
			key: tab.key,
			title: tab.title,
			url: tab.url,
			closable: tab.key !== PINNED_TAB.key
		})
	}
	saveTabs()
}

export function closeTab(key: string, activeKey: string): string | null {
	const index = openedTabs.findIndex((item) => item.key === key)
	if (index < 0 || !openedTabs[index].closable) {
		return null
	}
	openedTabs.splice(index, 1)
	saveTabs()
	if (key === activeKey) {
		const next = openedTabs[Math.max(0, index - 1)] || PINNED_TAB
		return next.url
	}
	return null
}

export function closeOtherTabs(activeKey: string) {
	const kept = openedTabs.filter((item) => !item.closable || item.key === activeKey)
	openedTabs.splice(0, openedTabs.length, ...kept)
	saveTabs()
}

export function closeAllTabs(): string {
	openedTabs.splice(0, openedTabs.length, { ...PINNED_TAB })
	saveTabs()
	return PINNED_TAB.url
}
