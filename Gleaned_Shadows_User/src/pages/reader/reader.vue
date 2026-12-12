<template>
	<view class="reader-page" :style="{ backgroundColor: vars.bg }">
		<view
			:class="chromeVisible ? 'reader-top' : 'reader-top reader-top-hidden'"
			:style="[TOP_INSET_STYLE, CAPSULE_AVOID_STYLE, { backgroundColor: vars.bar, borderBottomColor: borderColor }]"
		>
			<view class="top-btn" @click="back">
				<text class="top-btn-text" :style="{ color: vars.text }">‹ 返回</text>
			</view>
			<view class="top-center" @click="openCatalog">
				<text class="top-novel" :style="{ color: vars.sub }">{{ novelTitle }}</text>
				<text class="top-chapter" :style="{ color: vars.text }">{{ chapterTitle }}</text>
			</view>
			<view class="top-btn top-btn-right" @click="openCatalog">
				<text class="top-btn-text" :style="{ color: vars.text }">目录</text>
			</view>
		</view>

		<view v-if="loading" class="reader-loading">
			<text class="loading-text" :style="{ color: vars.sub }">正在展开这一页…</text>
		</view>

		<view v-else-if="errorText.length > 0" class="reader-error">
			<text class="error-title" :style="{ color: vars.text }">这一页没能打开</text>
			<text class="error-text" :style="{ color: vars.sub }">{{ errorText }}</text>
			<view class="retry-btn" @click="loadChapter(chapterId)">
				<text class="retry-btn-text">重试</text>
			</view>
		</view>

		<view v-else class="reader-body" @click="toggleChrome">
			<view class="content-wrap">
				<text class="chapter-heading gs-serif" :style="{ color: vars.text }">{{ chapterTitle }}</text>
				<view class="chapter-meta" :style="{ borderBottomColor: borderColor }">
					<text class="chapter-meta-text" :style="{ color: vars.sub }">{{ wordCount }} 字 · 第 {{ currentIndex + 1 }} / {{ chapters.length }} 章</text>
				</view>
				<view class="paragraphs">
					<text v-for="(paragraph, index) in paragraphs" :key="index" class="paragraph gs-serif" :style="{ color: vars.text, fontSize: fontSize + 'px', lineHeight: (fontSize + 13) + 'px' }">{{ paragraph }}</text>
				</view>
				<view class="chapter-end" @click.stop>
					<text class="chapter-end-text" :style="{ color: vars.sub }">— 本章完 —</text>
					<view class="end-nav">
						<view v-if="hasPrev" class="end-btn" :style="{ borderColor: borderColor }" @click="prevChapter">
							<text class="end-btn-text" :style="{ color: vars.text }">上一章</text>
						</view>
						<view v-if="hasNext" class="end-btn end-btn-next" @click="nextChapter">
							<text class="end-btn-next-text">下一章</text>
						</view>
					</view>
				</view>
			</view>
		</view>

		<view
			:class="chromeVisible ? 'reader-bottom' : 'reader-bottom reader-bottom-hidden'"
			:style="{ backgroundColor: vars.bar, borderTopColor: borderColor }"
		>
			<view class="progress-track" :style="{ backgroundColor: trackColor }">
				<view class="progress-fill" :style="{ width: progressPercent + '%' }"></view>
			</view>
			<view class="bottom-row">
				<view :class="hasPrev ? 'bottom-btn' : 'bottom-btn bottom-btn-disabled'" @click="prevChapter">
					<text class="bottom-btn-text" :style="{ color: vars.text }">上一章</text>
				</view>
				<view class="bottom-btn" @click="openCatalog">
					<text class="bottom-btn-text" :style="{ color: vars.text }">目录</text>
				</view>
				<view class="bottom-btn" @click="toggleSettings">
					<text class="bottom-btn-text" :style="{ color: vars.text }">Aa</text>
				</view>
				<view :class="hasNext ? 'bottom-btn' : 'bottom-btn bottom-btn-disabled'" @click="nextChapter">
					<text class="bottom-btn-text" :style="{ color: vars.text }">下一章</text>
				</view>
			</view>
		</view>

		<view v-if="settingsVisible && chromeVisible" class="settings-panel" :style="{ backgroundColor: vars.bar }">
			<view class="setting-row">
				<text class="setting-label" :style="{ color: vars.sub }">字号</text>
				<view class="stepper" :style="{ borderColor: borderColor }" @click="decreaseFont">
					<text class="stepper-text" :style="{ color: vars.text }">A−</text>
				</view>
				<text class="font-value" :style="{ color: vars.text }">{{ fontSize }}</text>
				<view class="stepper" :style="{ borderColor: borderColor }" @click="increaseFont">
					<text class="stepper-text" :style="{ color: vars.text }">A＋</text>
				</view>
			</view>
			<view class="setting-row">
				<text class="setting-label" :style="{ color: vars.sub }">纸张</text>
				<view :class="theme === 'paper' ? 'theme-chip theme-chip-active' : 'theme-chip'" @click="selectTheme('paper')">
					<text class="theme-text">纸白</text>
				</view>
				<view :class="theme === 'moon' ? 'theme-chip theme-chip-active' : 'theme-chip'" @click="selectTheme('moon')">
					<text class="theme-text">暖页</text>
				</view>
				<view :class="theme === 'night' ? 'theme-chip theme-chip-active' : 'theme-chip'" @click="selectTheme('night')">
					<text class="theme-text">深夜</text>
				</view>
			</view>
		</view>

		<view v-if="catalogVisible" class="catalog-mask" @click="catalogVisible = false">
			<view class="catalog" :style="{ backgroundColor: vars.bar }" @click.stop>
				<view class="catalog-head">
					<text class="catalog-title" :style="{ color: vars.text }">目录</text>
					<text class="catalog-close" :style="{ color: vars.sub }" @click="catalogVisible = false">关闭</text>
				</view>
				<scroll-view class="catalog-list" scroll-y="true">
					<view v-for="group in catalogGroups" :key="group.key">
						<view v-if="group.title.length > 0" class="catalog-vol" :style="{ backgroundColor: vars.bar }">
							<text class="catalog-vol-text" :style="{ color: vars.sub }">{{ group.title }}</text>
							<text class="catalog-vol-count" :style="{ color: vars.sub }">{{ group.rows.length }} 章</text>
						</view>
						<view v-for="row in group.rows" :key="row.chapter.id" :class="row.index === currentIndex ? 'catalog-row catalog-row-active' : 'catalog-row'" :style="{ borderBottomColor: borderColor }" @click="jumpTo(row.index)">
							<text class="catalog-seq" :style="{ color: row.index === currentIndex ? '#A67534' : vars.sub }">{{ row.chapter.seq }}</text>
							<text :class="row.index === currentIndex ? 'catalog-title-text catalog-title-active' : 'catalog-title-text'" :style="row.index === currentIndex ? { color: '#A67534' } : { color: vars.text }">{{ row.chapter.title }}</text>
						</view>
					</view>
				</scroll-view>
			</view>
		</view>
	</view>
</template>

<script setup lang="ts">
	import { computed, ref } from 'vue'
	import { onLoad, onUnload } from '@dcloudio/uni-app'
	import { request } from '../../common/api'
	import { flushProgress, recordProgress } from '../../common/progress'
	import { CAPSULE_AVOID_STYLE, TOP_INSET_STYLE } from '../../common/layout'
	import { readerState, setFontSize, setTheme, themeVars } from '../../stores/reader'
	import type { Chapter, ChapterDetail, Novel, Volume } from '../../common/types'

	interface CatalogRow {
		index: number
		chapter: Chapter
	}

	interface CatalogGroup {
		key: string
		title: string
		rows: CatalogRow[]
	}

	const novelId = ref('')
	const chapterId = ref('')
	const novelTitle = ref('')
	const chapterTitle = ref('')
	const wordCount = ref(0)
	const content = ref('')
	const chapters = ref<Chapter[]>([])
	const volumes = ref<Volume[]>([])
	const currentIndex = ref(0)
	const loading = ref(true)
	const errorText = ref('')
	const settingsVisible = ref(false)
	const catalogVisible = ref(false)
	const chromeVisible = ref(false)

	const fontSize = computed(() => readerState.fontSize)
	const theme = computed(() => readerState.theme)
	const vars = computed(() => themeVars())

	const borderColor = computed(() => {
		return theme.value === 'night' ? 'rgba(185,189,196,0.12)' : 'rgba(44,38,32,0.12)'
	})

	const trackColor = computed(() => {
		return theme.value === 'night' ? 'rgba(185,189,196,0.16)' : 'rgba(44,38,32,0.16)'
	})

	const paragraphs = computed(() => {
		return content.value.split(/\r?\n/)
			.map((line: string) => line.trim())
			.filter((line: string) => line.length > 0)
			.map((line: string) => '\u3000\u3000' + line)
	})

	const hasPrev = computed(() => currentIndex.value > 0)
	const hasNext = computed(() => currentIndex.value < chapters.value.length - 1)
	const progressPercent = computed(() => {
		if (chapters.value.length === 0) {
			return 0
		}
		return Math.round(((currentIndex.value + 1) / chapters.value.length) * 100)
	})

	const catalogGroups = computed<CatalogGroup[]>(() => {
		if (volumes.value.length === 0) {
			return [{
				key: 'all',
				title: '',
				rows: chapters.value.map((chapter, index) => ({ index: index, chapter: chapter }))
			}]
		}
		const groups: CatalogGroup[] = volumes.value.map((volume) => ({
			key: volume.id,
			title: '卷 ' + volume.seq + ' · ' + volume.title,
			rows: []
		}))
		for (let index = 0; index < chapters.value.length; index++) {
			const chapter = chapters.value[index]
			const key = chapter.volumeId == null ? 'loose' : chapter.volumeId
			let group = groups.find((item) => item.key === key)
			if (group == null) {
				group = { key: 'loose', title: '未分卷', rows: [] }
				groups.push(group)
			}
			group.rows.push({ index: index, chapter: chapter })
		}
		return groups.filter((group) => group.key !== 'loose' || group.rows.length > 0)
	})

	onLoad((options: any) => {
		novelId.value = options == null || options.novelId == null ? '' : String(options.novelId)
		chapterId.value = options == null || options.chapterId == null ? '' : String(options.chapterId)
		if (novelId.value.length === 0 || chapterId.value.length === 0) {
			errorText.value = '缺少阅读参数'
			loading.value = false
			return
		}
		loadNovel()
		loadChapters()
		loadVolumes()
		loadChapter(chapterId.value)
	})

	onUnload(() => {
		flushProgress()
	})

	function loadNovel() {
		request<Novel>('GET', '/api/v1/novels/' + novelId.value)
			.then((data) => {
				novelTitle.value = data.title
			})
			.catch(() => {
			})
	}

	function loadChapters() {
		request<Chapter[]>('GET', '/api/v1/novels/' + novelId.value + '/chapters')
			.then((list) => {
				chapters.value = list
				syncIndex()
			})
			.catch(() => {
			})
	}

	function loadVolumes() {
		request<Volume[]>('GET', '/api/v1/novels/' + novelId.value + '/volumes')
			.then((list) => {
				volumes.value = list
			})
			.catch(() => {
				volumes.value = []
			})
	}

	function loadChapter(id: string) {
		loading.value = true
		errorText.value = ''
		request<ChapterDetail>('GET', '/api/v1/chapters/' + id)
			.then((detail) => {
				chapterId.value = detail.id
				chapterTitle.value = detail.title
				wordCount.value = detail.wordCount
				content.value = detail.content
				syncIndex()
				uni.pageScrollTo({ scrollTop: 0, duration: 0 })
				recordProgress({
					novelId: novelId.value,
					chapterId: detail.id,
					chapterSeq: detail.seq,
					chapterTitle: detail.title,
					updatedAt: Date.now()
				})
			})
			.catch((error: any) => {
				errorText.value = error.message
			})
			.finally(() => {
				loading.value = false
			})
	}

	function syncIndex() {
		if (chapters.value.length === 0) {
			return
		}
		const found = chapters.value.findIndex((item: Chapter) => item.id === chapterId.value)
		currentIndex.value = found < 0 ? 0 : found
	}

	function prevChapter() {
		if (!hasPrev.value) {
			return
		}
		jumpTo(currentIndex.value - 1)
	}

	function nextChapter() {
		if (!hasNext.value) {
			return
		}
		jumpTo(currentIndex.value + 1)
	}

	function jumpTo(index: number) {
		if (index < 0 || index >= chapters.value.length) {
			return
		}
		catalogVisible.value = false
		loadChapter(chapters.value[index].id)
	}

	function openCatalog() {
		settingsVisible.value = false
		catalogVisible.value = true
	}

	function toggleChrome() {
		if (settingsVisible.value) {
			settingsVisible.value = false
			return
		}
		chromeVisible.value = !chromeVisible.value
	}

	function toggleSettings() {
		chromeVisible.value = true
		settingsVisible.value = !settingsVisible.value
	}

	function increaseFont() {
		setFontSize(fontSize.value + 2)
	}

	function decreaseFont() {
		setFontSize(fontSize.value - 2)
	}

	function selectTheme(value: string) {
		setTheme(value)
	}

	function back() {
		uni.navigateBack({
			fail: () => {
				uni.switchTab({ url: '/pages/library/library' })
			}
		})
	}
</script>

<style>
	.reader-page {
		min-height: 100vh;
		flex-direction: column;
	}

	.reader-top {
		position: fixed;
		left: 0;
		right: 0;
		top: 0;
		z-index: 25;
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		padding: 12px 14px;
		border-bottom-width: 1px;
		border-bottom-style: solid;
		transition: transform 0.24s ease, opacity 0.24s ease;
	}

	.reader-top-hidden {
		transform: translateY(-100%);
		opacity: 0;
		pointer-events: none;
	}

	.reader-bottom {
		transition: transform 0.24s ease, opacity 0.24s ease;
	}

	.reader-bottom-hidden {
		transform: translateY(100%);
		opacity: 0;
		pointer-events: none;
	}

	.end-nav {
		flex-direction: row;
		align-items: center;
		justify-content: center;
		gap: 14px;
		margin-top: 22px;
	}

	.end-btn {
		height: 40px;
		padding: 0 24px;
		border-radius: 20px;
		border: 1px solid;
		align-items: center;
		justify-content: center;
		flex-direction: row;
	}

	.end-btn-text {
		font-size: 13.5px;
		font-weight: 500;
	}

	.end-btn-next {
		background-color: #A67534;
		border-color: #A67534;
	}

	.end-btn-next-text {
		font-size: 13.5px;
		font-weight: 600;
		color: #FFFFFF;
	}

	.top-btn {
		width: 60px;
		height: 30px;
		justify-content: center;
	}

	.top-btn-right {
		align-items: flex-end;
	}

	.top-btn-text {
		font-size: 12px;
	}

	.top-center {
		flex: 1;
		flex-direction: column;
		align-items: center;
	}

	.top-novel {
		font-size: 10px;
		max-width: 160px;
		overflow: hidden;
		white-space: nowrap;
		text-overflow: ellipsis;
	}

	.top-chapter {
		font-size: 13px;
		font-weight: 600;
		margin-top: 2px;
		max-width: 180px;
		overflow: hidden;
		white-space: nowrap;
		text-overflow: ellipsis;
	}

	.reader-loading {
		flex: 1;
		align-items: center;
		justify-content: center;
		padding: 60px 0;
	}

	.loading-text {
		font-size: 12px;
	}

	.reader-error {
		flex: 1;
		align-items: center;
		justify-content: center;
		padding: 60px 24px;
	}

	.error-title {
		font-size: 15px;
		font-weight: 600;
	}

	.error-text {
		font-size: 12px;
		margin-top: 8px;
		text-align: center;
	}

	.retry-btn {
		margin-top: 18px;
		padding: 8px 20px;
		border-radius: 16px;
		border: 1px solid rgba(201, 163, 95, 0.5);
	}

	.retry-btn-text {
		font-size: 12px;
		color: #C9A35F;
	}

	.reader-body {
		padding-bottom: 96px;
	}

	.content-wrap {
		padding: 26px 24px 20px;
		max-width: 640px;
		margin: 0 auto;
	}

	.chapter-heading {
		font-size: 21px;
		font-weight: 700;
		line-height: 30px;
	}

	.chapter-meta {
		padding: 10px 0 14px;
		border-bottom-width: 1px;
		border-bottom-style: solid;
	}

	.chapter-meta-text {
		font-size: 10px;
	}

	.paragraphs {
		flex-direction: column;
		margin-top: 18px;
	}

	.paragraph {
		margin-bottom: 16px;
		text-align: justify;
	}

	.chapter-end {
		align-items: center;
		padding: 20px 0 8px;
	}

	.chapter-end-text {
		font-size: 10px;
		letter-spacing: 2px;
	}

	.reader-bottom {
		position: fixed;
		left: 0;
		right: 0;
		bottom: 0;
		z-index: 120;
		border-top-width: 1px;
		border-top-style: solid;
		padding-bottom: 10px;
	}

	.progress-track {
		height: 2px;
		width: 100%;
	}

	.progress-fill {
		height: 2px;
		background-color: #C9A35F;
	}

	.bottom-row {
		flex-direction: row;
		align-items: center;
		justify-content: space-around;
		padding: 10px 8px 4px;
	}

	.bottom-btn {
		padding: 6px 14px;
	}

	.bottom-btn-disabled {
		opacity: 0.32;
	}

	.bottom-btn-text {
		font-size: 12px;
	}

	.settings-panel {
		position: fixed;
		left: 0;
		right: 0;
		bottom: 0;
		z-index: 160;
		padding: 16px 20px 24px;
		border-top-left-radius: 16px;
		border-top-right-radius: 16px;
	}

	.setting-row {
		flex-direction: row;
		align-items: center;
		padding: 8px 0;
	}

	.setting-label {
		width: 44px;
		font-size: 12px;
	}

	.stepper {
		width: 46px;
		height: 30px;
		border-radius: 8px;
		border-width: 1px;
		border-style: solid;
		align-items: center;
		justify-content: center;
	}

	.stepper-text {
		font-size: 12px;
	}

	.font-value {
		width: 36px;
		text-align: center;
		font-size: 13px;
	}

	.theme-chip {
		padding: 6px 14px;
		border-radius: 8px;
		border: 1px solid rgba(140, 130, 110, 0.4);
		margin-right: 10px;
	}

	.theme-chip-active {
		border-color: #C9A35F;
		background-color: rgba(201, 163, 95, 0.18);
	}

	.theme-text {
		font-size: 11px;
		color: #8A8378;
	}

	.catalog-mask {
		position: fixed;
		left: 0;
		right: 0;
		top: 0;
		bottom: 0;
		z-index: 200;
		background-color: rgba(5, 8, 12, 0.6);
		justify-content: flex-end;
	}

	.catalog {
		height: 68vh;
		border-top-left-radius: 18px;
		border-top-right-radius: 18px;
		padding: 18px 20px 20px;
		flex-direction: column;
	}

	.catalog-head {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		margin-bottom: 10px;
	}

	.catalog-title {
		font-size: 16px;
		font-weight: 700;
	}

	.catalog-close {
		font-size: 12px;
	}

	.catalog-list {
		flex: 1;
		height: 56vh;
	}

	.catalog-vol {
		flex-direction: row;
		align-items: center;
		padding: 8px 0;
		margin-top: 8px;
		border-bottom: 1px solid rgba(140, 130, 110, 0.14);
	}

	.catalog-vol-text {
		flex: 1;
		font-size: 11.5px;
		font-weight: 600;
		letter-spacing: 0.04em;
	}

	.catalog-vol-count {
		font-size: 11px;
	}

	.catalog-row {
		flex-direction: row;
		align-items: center;
		padding: 12px 0;
		border-bottom: 1px solid rgba(140, 130, 110, 0.14);
	}

	.catalog-seq {
		width: 32px;
		font-size: 11px;
		color: #8A8378;
	}

	.catalog-title-text {
		flex: 1;
		font-size: 13px;
		color: #4A443B;
	}

	.catalog-row-active .catalog-title-text,
	.catalog-seq-active {
		color: #B08A3E;
		font-weight: 600;
	}
</style>
