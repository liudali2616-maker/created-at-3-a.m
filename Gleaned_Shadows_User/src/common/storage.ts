import { PROGRESS_PREFIX, READER_SETTINGS_KEY } from './config'
import type { ReaderSettings, ReadingProgress } from './types'

const DEFAULT_SETTINGS: ReaderSettings = {
	fontSize: 18,
	theme: 'paper',
	mode: 'scroll',
	quality: 2
}

export function loadSettings(): ReaderSettings {
	const raw: any = uni.getStorageSync(READER_SETTINGS_KEY)
	if (raw == null || typeof raw !== 'object') {
		return { ...DEFAULT_SETTINGS }
	}
	const fontSize = typeof raw.fontSize === 'number' ? raw.fontSize : DEFAULT_SETTINGS.fontSize
	const theme = typeof raw.theme === 'string' ? raw.theme : DEFAULT_SETTINGS.theme
	const mode = raw.mode === 'page' ? 'page' : 'scroll'
	const quality = typeof raw.quality === 'number' ? raw.quality : DEFAULT_SETTINGS.quality
	return {
		fontSize: Math.min(24, Math.max(14, fontSize)),
		theme: theme,
		mode: mode,
		quality: Math.min(3, Math.max(1.25, quality))
	}
}

export function saveSettings(settings: ReaderSettings) {
	uni.setStorageSync(READER_SETTINGS_KEY, settings)
}

export function loadProgress(novelId: string): ReadingProgress | null {
	const raw: any = uni.getStorageSync(PROGRESS_PREFIX + novelId)
	if (raw == null || typeof raw !== 'object') {
		return null
	}
	if (typeof raw.chapterId !== 'string' || raw.chapterId.length === 0) {
		return null
	}
	return raw as ReadingProgress
}

export function saveProgress(progress: ReadingProgress) {
	uni.setStorageSync(PROGRESS_PREFIX + progress.novelId, progress)
}

export function clearProgress(novelId: string) {
	uni.removeStorageSync(PROGRESS_PREFIX + novelId)
}

export function clearAllProgress() {
	const info = uni.getStorageInfoSync()
	const keys = info.keys == null ? [] : info.keys
	keys.forEach((key: string) => {
		if (key.indexOf(PROGRESS_PREFIX) === 0) {
			uni.removeStorageSync(key)
		}
	})
}
