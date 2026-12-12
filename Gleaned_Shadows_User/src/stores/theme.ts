// 全站主题：预设主题 + 自定义主色/背景色，仅保存在本地。
// 颜色通过 CSS 变量下发到各页面根节点，页面样式统一使用 var(--gs-*)。

import { computed, reactive } from 'vue'

export type ThemeTokens = {
	bg: string
	surface: string
	surface2: string
	text: string
	sub: string
	muted: string
	faint: string
	accent: string
	accentText: string
	mask: string
}

export type ThemePreset = {
	id: string
	name: string
	tokens: ThemeTokens
}

const PAPER: ThemeTokens = {
	bg: '#F7F5F0',
	surface: '#FFFFFF',
	surface2: '#EFECE5',
	text: '#1C1A17',
	sub: '#625C53',
	muted: '#8C857A',
	faint: '#B5AEA3',
	accent: '#A67534',
	accentText: '#FFFFFF',
	mask: 'rgba(28,26,23,0.42)'
}

const MOON: ThemeTokens = {
	bg: '#F2EBD9',
	surface: '#FAF5E8',
	surface2: '#E9DFC8',
	text: '#2B241B',
	sub: '#6B5E4C',
	muted: '#8F806B',
	faint: '#B6A891',
	accent: '#9E6B2B',
	accentText: '#FFFDF8',
	mask: 'rgba(43,36,27,0.45)'
}

const NIGHT: ThemeTokens = {
	bg: '#111317',
	surface: '#1A1D24',
	surface2: '#232832',
	text: '#EBE6DC',
	sub: '#9CA3AF',
	muted: '#6D7480',
	faint: '#4A515E',
	accent: '#CDA663',
	accentText: '#1A1610',
	mask: 'rgba(6,8,12,0.74)'
}

const MOSS: ThemeTokens = {
	bg: '#0F1613',
	surface: '#17221D',
	surface2: '#202E27',
	text: '#E6EFE8',
	sub: '#9CB0A5',
	muted: '#6E8277',
	faint: '#485950',
	accent: '#CDA663',
	accentText: '#1A1610',
	mask: 'rgba(5,10,8,0.74)'
}

export const THEME_PRESETS: ThemePreset[] = [
	{ id: 'paper', name: '纸白', tokens: PAPER },
	{ id: 'moon', name: '暖页', tokens: MOON },
	{ id: 'night', name: '深夜', tokens: NIGHT },
	{ id: 'moss', name: '墨绿', tokens: MOSS }
]

export const ACCENT_SWATCHES = ['#A67534', '#CDA663', '#B85D4E', '#4E8A6E', '#4E73A8', '#7D639A']

export const BACKGROUND_SWATCHES = ['#F7F5F0', '#F2EBD9', '#111317', '#0F1613']

const CUSTOM_ID = 'custom'
const THEME_KEY = 'gs_theme'

interface ThemeState {
	preset: string
	accent: string
	bg: string
}

function loadTheme(): ThemeState {
	const raw: any = uni.getStorageSync(THEME_KEY)
	const fallback: ThemeState = { preset: 'paper', accent: PAPER.accent, bg: PAPER.bg }
	if (raw == null || typeof raw !== 'object') {
		return fallback
	}
	const storedPreset = typeof raw.preset === 'string' ? raw.preset : fallback.preset
	const known = storedPreset === CUSTOM_ID || THEME_PRESETS.some((item) => item.id === storedPreset)
	return {
		preset: known ? storedPreset : fallback.preset,
		accent: typeof raw.accent === 'string' ? raw.accent : fallback.accent,
		bg: typeof raw.bg === 'string' ? raw.bg : fallback.bg
	}
}

export const themeState = reactive<ThemeState>(loadTheme())

function toRgb(hex: string): number[] {
	const value = hex.replace('#', '')
	const full = value.length === 3 ? value.split('').map((c) => c + c).join('') : value
	return [parseInt(full.substring(0, 2), 16), parseInt(full.substring(2, 4), 16), parseInt(full.substring(4, 6), 16)]
}

function toHex(rgb: number[]): string {
	return '#' + rgb.map((v) => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0')).join('').toUpperCase()
}

function brightness(hex: string): number {
	const rgb = toRgb(hex)
	return (rgb[0] * 299 + rgb[1] * 587 + rgb[2] * 114) / 255000
}

function mix(from: string, to: string, ratio: number): string {
	const a = toRgb(from)
	const b = toRgb(to)
	return toHex([a[0] + (b[0] - a[0]) * ratio, a[1] + (b[1] - a[1]) * ratio, a[2] + (b[2] - a[2]) * ratio])
}

function rgbText(hex: string): string {
	const rgb = toRgb(hex)
	return rgb[0] + ',' + rgb[1] + ',' + rgb[2]
}

// 自定义模式：由背景亮度推导卡片、文字与遮罩，避免用户配出读不清的界面
function buildCustomTokens(bg: string, accent: string): ThemeTokens {
	const accentText = brightness(accent) > 0.55 ? '#241F17' : '#FFF8EC'
	if (brightness(bg) > 0.55) {
		return {
			bg: bg,
			surface: mix(bg, '#FFFFFF', 0.6),
			surface2: mix(bg, '#FFFFFF', 0.85),
			text: '#2C2620',
			sub: '#6E6455',
			muted: '#8A7E68',
			faint: '#A89C86',
			accent: accent,
			accentText: accentText,
			mask: 'rgba(44,38,32,0.45)'
		}
	}
	return {
		bg: bg,
		surface: mix(bg, '#FFFFFF', 0.06),
		surface2: mix(bg, '#FFFFFF', 0.1),
		text: '#ECE7DC',
		sub: '#98A1AE',
		muted: '#6E747D',
		faint: '#4A525D',
		accent: accent,
		accentText: brightness(accent) > 0.42 ? '#241F17' : '#FFF8EC',
		mask: 'rgba(5,8,12,0.72)'
	}
}

export function resolveTokens(): ThemeTokens {
	if (themeState.preset === CUSTOM_ID) {
		return buildCustomTokens(themeState.bg, themeState.accent)
	}
	const preset = THEME_PRESETS.find((item) => item.id === themeState.preset)
	return preset == null ? PAPER : preset.tokens
}

function buildStyle(tokens: ThemeTokens): Record<string, string> {
	return {
		'--gs-bg': tokens.bg,
		'--gs-surface': tokens.surface,
		'--gs-surface-2': tokens.surface2,
		'--gs-text': tokens.text,
		'--gs-sub': tokens.sub,
		'--gs-muted': tokens.muted,
		'--gs-faint': tokens.faint,
		'--gs-accent': tokens.accent,
		'--gs-accent-text': tokens.accentText,
		'--gs-mask': tokens.mask,
		'--gs-text-rgb': rgbText(tokens.text),
		'--gs-accent-rgb': rgbText(tokens.accent)
	}
}

// 绑定到各页面根节点的样式对象
export const themeStyle = computed(() => buildStyle(resolveTokens()))

function save() {
	uni.setStorageSync(THEME_KEY, { preset: themeState.preset, accent: themeState.accent, bg: themeState.bg })
}

function applyRuntime(tokens: ThemeTokens) {
	const light = brightness(tokens.bg) > 0.55
	// #ifdef MP-WEIXIN
	try {
		uni.setNavigationBarColor({
			frontColor: light ? '#000000' : '#ffffff',
			backgroundColor: tokens.bg,
			animation: { duration: 0, timingFunc: 'linear' }
		} as any)
		uni.setBackgroundColor({
			backgroundColor: tokens.bg,
			backgroundColorTop: tokens.bg,
			backgroundColorBottom: tokens.bg
		} as any)
	} catch (e) {
		// 部分基础库不支持时忽略
	}
	// #endif
	// #ifdef H5
	const doc: any = (globalThis as any).document
	if (doc != null) {
		const root = doc.documentElement
		const style = buildStyle(tokens)
		Object.keys(style).forEach((key) => root.style.setProperty(key, style[key]))
		if (doc.body != null) {
			doc.body.style.backgroundColor = tokens.bg
		}
	}
	// #endif
	try {
		uni.setTabBarStyle({
			color: tokens.muted,
			selectedColor: tokens.accent,
			backgroundColor: tokens.surface,
			borderStyle: light ? 'white' : 'black'
		} as any)
	} catch (e) {
		// 非 tabBar 页面或平台不支持时忽略
	}
}

export function applyTheme() {
	applyRuntime(resolveTokens())
}

export function choosePreset(id: string) {
	if (id === CUSTOM_ID) {
		return
	}
	themeState.preset = id
	const preset = THEME_PRESETS.find((item) => item.id === id)
	if (preset != null) {
		themeState.accent = preset.tokens.accent
		themeState.bg = preset.tokens.bg
	}
	save()
	applyTheme()
}

export function chooseAccent(color: string) {
	themeState.preset = CUSTOM_ID
	themeState.accent = color
	save()
	applyTheme()
}

export function chooseBackground(color: string) {
	themeState.preset = CUSTOM_ID
	themeState.bg = color
	save()
	applyTheme()
}
