import { reactive } from 'vue'
import { loadSettings, saveSettings } from '../common/storage'
import type { ReaderSettings } from '../common/types'

const initial = loadSettings()

export const readerState = reactive<ReaderSettings>({
	fontSize: initial.fontSize,
	theme: initial.theme,
	mode: initial.mode
})

export const FONT_SIZES = [14, 16, 18, 20, 22, 24]

function persist() {
	saveSettings({ fontSize: readerState.fontSize, theme: readerState.theme, mode: readerState.mode })
}

export function setFontSize(size: number) {
	readerState.fontSize = Math.min(24, Math.max(14, size))
	persist()
}

export function setTheme(theme: string) {
	readerState.theme = theme
	persist()
}

// scroll 上下滚动；page 左右翻页
export function setMode(mode: string) {
	readerState.mode = mode === 'page' ? 'page' : 'scroll'
	persist()
}

export function themeVars(): any {
	if (readerState.theme === 'night') {
		return { bg: '#14171C', text: '#B9BDC4', sub: '#6E747D', bar: '#1C2129' }
	}
	if (readerState.theme === 'moon') {
		return { bg: '#EFE3C8', text: '#3A3227', sub: '#8A7E68', bar: '#E5D7B9' }
	}
	// 默认纸白
	return { bg: '#F7F5F0', text: '#241F17', sub: '#6E6559', bar: '#FFFFFF' }
}
