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

		<view v-else-if="mode === 'page'" class="reader-pager"
			@touchstart="onPagerTouchStart" @touchmove="onPagerTouchMove" @touchend="onPagerTouchEnd"
			@touchcancel="onPagerTouchEnd">
			<view :class="landscape ? 'book-stage book-landscape' : 'book-stage'">
				<view class="book-board" :style="boardStyle">
					<view v-if="landscape" class="book-rings">
						<view v-for="ring in ringList" :key="ring" class="book-ring"></view>
					</view>
					<view v-if="landscape" class="book-spine"></view>

					<!-- 下一屏：翻页过程中从下方露出 -->
					<view class="book-spread book-under" :style="paperStyle">
						<view v-for="(page, pageIdx) in nextScreenPages" :key="'n' + pageIdx" class="book-page" :style="pageStyle">
							<text v-for="(paragraph, pIdx) in page" :key="pIdx" class="paragraph gs-serif"
								:style="paragraphStyle">{{ paragraph }}</text>
						</view>
					</view>

					<!-- 横屏：左页保持不动，只有右页翻起 -->
					<view v-if="landscape" class="book-spread book-static-left" :style="staticLeftStyle">
						<view class="book-page" :style="pageStyle">
							<text v-for="(paragraph, pIdx) in staticLeftPage" :key="pIdx" class="paragraph gs-serif"
								:style="paragraphStyle">{{ paragraph }}</text>
						</view>
					</view>

					<!-- 当前纸页：绕书脊 3D 翻转，背面是下一屏内容 -->
					<view class="book-sheet" :style="sheetStyle">
						<view class="book-spread book-front" :style="sheetPaperStyle">
							<view v-for="(page, pageIdx) in sheetFrontPages" :key="'c' + pageIdx" class="book-page" :style="pageStyle">
								<text v-for="(paragraph, pIdx) in page" :key="pIdx" class="paragraph gs-serif"
									:style="paragraphStyle">{{ paragraph }}</text>
							</view>
							<view class="book-curl" :style="curlStyle"></view>
						</view>
						<!-- 右缘折边：翻起时纸张边缘先卷 -->
						<view class="book-fold" :style="foldStyle">
							<view class="book-fold-inner" :style="foldInnerStyle">
								<view v-for="(page, pageIdx) in sheetFrontPages" :key="'f' + pageIdx" class="book-page" :style="pageStyle">
									<text v-for="(paragraph, pIdx) in page" :key="pIdx" class="paragraph gs-serif"
										:style="paragraphStyle">{{ paragraph }}</text>
								</view>
							</view>
						</view>
						<view class="book-spread book-back" :style="sheetPaperStyle">
							<view v-for="(page, pageIdx) in sheetBackPages" :key="'b' + pageIdx" class="book-page" :style="pageStyle">
								<text v-for="(paragraph, pIdx) in page" :key="pIdx" class="paragraph gs-serif"
									:style="paragraphStyle">{{ paragraph }}</text>
							</view>
						</view>
					</view>

					<view v-if="isEndScreen" class="book-end" :style="endStyle">
						<text class="chapter-end-text" :style="{ color: vars.sub }">— 本章完 —</text>
						<view class="end-nav">
							<view v-if="hasPrev" class="end-btn" :style="{ borderColor: borderColor }" @click.stop="prevChapter">
								<text class="end-btn-text" :style="{ color: vars.text }">上一章</text>
							</view>
							<view v-if="hasNext" class="end-btn end-btn-next" @click.stop="nextChapter">
								<text class="end-btn-next-text">下一章</text>
							</view>
						</view>
					</view>
				</view>
			</view>

			<view class="pager-hud">
				<text class="pager-hud-text" :style="{ color: vars.sub }">{{ chapterTitle }} · {{ pagerIndex + 1 }} / {{ screenTotal }}</text>
			</view>

			<view class="pager-measure" :style="{ width: measureWidth + 'px' }">
				<text v-for="(paragraph, mIdx) in paragraphs" :key="'m' + mIdx" class="measure-paragraph"
					:style="paragraphStyle">{{ paragraph }}</text>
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
				<text class="setting-label" :style="{ color: vars.sub }">翻页</text>
				<view :class="mode === 'scroll' ? 'theme-chip theme-chip-active' : 'theme-chip'" @click="selectMode('scroll')">
					<text class="theme-text">滚动</text>
				</view>
				<view :class="mode === 'page' ? 'theme-chip theme-chip-active' : 'theme-chip'" @click="selectMode('page')">
					<text class="theme-text">翻页</text>
				</view>
			</view>
			<view class="setting-row">
				<text class="setting-label" :style="{ color: vars.sub }">屏幕</text>
				<view :class="orientation === 'auto' ? 'theme-chip theme-chip-active' : 'theme-chip'" @click="selectOrientation('auto')">
					<text class="theme-text">自动</text>
				</view>
				<view :class="orientation === 'portrait' ? 'theme-chip theme-chip-active' : 'theme-chip'" @click="selectOrientation('portrait')">
					<text class="theme-text">竖屏</text>
				</view>
				<view :class="orientation === 'landscape' ? 'theme-chip theme-chip-active' : 'theme-chip'" @click="selectOrientation('landscape')">
					<text class="theme-text">横屏</text>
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
	import { computed, nextTick, ref, watch } from 'vue'
	import { onLoad, onUnload } from '@dcloudio/uni-app'
	import { request } from '../../common/api'
	import { flushProgress, recordProgress } from '../../common/progress'
	import { CAPSULE_AVOID_STYLE, TOP_INSET_STYLE } from '../../common/layout'
	import { readerState, setFontSize, setMode, setTheme, themeVars } from '../../stores/reader'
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

	const mode = computed(() => readerState.mode)

	// 横屏阅读：auto 跟随手机方向，portrait 锁竖屏，landscape 锁横屏
	const landscape = ref(false)
	const orientation = ref('auto')
	const ringList = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]

	// 翻页模式：段落按页宽与可用高度切成单页，横屏时两页并排成一屏
	const pagerPages = ref<string[][]>([])
	const pagerIndex = ref(0)
	const pagerWidth = ref(375)
	const pagerHeight = ref(667)
	const pagerTop = ref(30)
	const pagerBottom = ref(48)
	const pagerUsable = ref(520)
	const flipProgress = ref(0)
	const flipAnimating = ref(false)
	const flipDirection = ref('next')

	const columns = computed(() => (landscape.value ? 2 : 1))
	const measureWidth = computed(() => {
		const gap = landscape.value ? 26 : 0
		const padding = landscape.value ? 24 : 44
		return Math.max(180, (pagerWidth.value - padding - gap) / columns.value)
	})
	const screenTotal = computed(() => Math.max(1, Math.ceil(pagerPages.value.length / columns.value) + 1))
	const currentScreenPages = computed(() => screenPagesAt(pagerIndex.value))
	const nextScreenPages = computed(() => screenPagesAt(pagerIndex.value + 1))
	const isEndScreen = computed(() => pagerIndex.value * columns.value >= pagerPages.value.length)

	const paragraphStyle = computed(() => ({
		color: vars.value.text,
		fontSize: fontSize.value + 'px',
		lineHeight: (fontSize.value + 13) + 'px'
	}))
	const boardStyle = computed(() => ({
		width: (measureWidth.value * columns.value + (landscape.value ? 26 : 0)) + 'px',
		height: pagerUsable.value + 'px'
	}))
	const pageStyle = computed(() => ({
		width: measureWidth.value + 'px'
	}))
	const paperStyle = computed(() => ({
		width: (measureWidth.value * columns.value + (landscape.value ? 26 : 0)) + 'px',
		height: '100%',
		backgroundColor: vars.value.bg
	}))
	// 翻起的那张纸在横屏时只有右页宽
	const sheetPaperStyle = computed(() => ({
		width: measureWidth.value + 'px',
		height: '100%',
		backgroundColor: vars.value.bg
	}))
	// 横屏只翻右页，左页固定不动
	const sheetFrontPages = computed(() => {
		if (landscape.value) {
			const right = currentScreenPages.value[1]
			return [right == null ? [] : right]
		}
		return currentScreenPages.value
	})
	const sheetBackPages = computed(() => {
		if (landscape.value) {
			const left = nextScreenPages.value[0]
			return [left == null ? [] : left]
		}
		return nextScreenPages.value
	})
	const staticLeftPage = computed(() => {
		const left = currentScreenPages.value[0]
		return left == null ? [] : left
	})
	const staticLeftStyle = computed(() => ({
		width: measureWidth.value + 'px',
		height: '100%',
		backgroundColor: vars.value.bg,
		// 右页翻过中缝后，左页才淡出给新内容让位，避免闪烁
		opacity: Math.max(0, Math.min(1, 1 - (flipProgress.value - 0.35) / 0.3)),
		transition: flipAnimating.value ? 'opacity 0.25s linear' : 'none'
	}))
	const endStyle = computed(() => ({
		width: (measureWidth.value * columns.value + (landscape.value ? 26 : 0)) + 'px',
		height: '100%',
		backgroundColor: vars.value.bg
	}))
	const sheetStyle = computed(() => {
		const degree = -180 * flipProgress.value
		const originY = touchOriginY.value
		const wave = Math.sin(Math.PI * Math.min(1, Math.max(0, flipProgress.value)))
		const tilt = (0.5 - originY / 100) * 10 * wave
		return {
			// 竖屏绕左边缘书脊翻；横屏右页绕中缝（sheet 左边缘）翻
			transformOrigin: '0% ' + originY + '%',
			transform: 'perspective(1700px) rotateY(' + degree + 'deg) rotateX(' + tilt + 'deg) skewY(' + (-wave * 2.4) + 'deg) scale(' + (1 - wave * 0.014) + ')',
			transition: flipAnimating.value ? 'transform 0.5s cubic-bezier(0.22,0.75,0.25,1)' : 'none'
		}
	})
	const curlStyle = computed(() => {
		const wave = Math.sin(Math.PI * Math.min(1, Math.max(0, flipProgress.value)))
		return { opacity: wave * 0.9 }
	})
	// 纸张右缘的折边：比主体多转一个角度，模拟软纸被手指卷起
	const foldWidth = computed(() => measureWidth.value * 0.24)
	const foldStyle = computed(() => {
		const wave = Math.sin(Math.PI * Math.min(1, Math.max(0, flipProgress.value)))
		return {
			width: foldWidth.value + 'px',
			transformOrigin: '0% 50%',
			transform: 'translateZ(1px) rotateY(' + (-wave * 34) + 'deg)'
		}
	})
	const foldInnerStyle = computed(() => ({
		width: measureWidth.value + 'px',
		marginLeft: (-(measureWidth.value - foldWidth.value)) + 'px'
	}))

	function screenPagesAt(index: number): string[][] {
		const start = index * columns.value
		const result: string[][] = []
		for (let i = 0; i < columns.value; i++) {
			const page = pagerPages.value[start + i]
			result.push(page == null ? [] : page)
		}
		return result
	}

	function refreshPagerSize(windowWidth: number, windowHeight: number) {
		pagerWidth.value = windowWidth
		pagerHeight.value = windowHeight
		landscape.value = windowWidth > windowHeight
		pagerTop.value = landscape.value ? 16 : 44
		pagerBottom.value = landscape.value ? 34 : 48
		pagerUsable.value = Math.max(240, windowHeight - pagerTop.value - pagerBottom.value)
	}

	;(function initPagerSize() {
		const info: any = uni.getSystemInfoSync()
		const width = info == null || info.windowWidth == null ? 375 : info.windowWidth
		const height = info == null || info.windowHeight == null ? 667 : info.windowHeight
		refreshPagerSize(width, height)
	})()

	;(uni as any).onWindowResize((res: any) => {
		if (res == null || res.size == null) {
			return
		}
		refreshPagerSize(res.size.windowWidth, res.size.windowHeight)
		pagerPages.value = []
		pagerIndex.value = 0
		nextTick(() => setTimeout(() => measurePager(0), 140))
	})

	watch([paragraphs, fontSize, mode], () => {
		if (mode.value !== 'page') {
			return
		}
		nextTick(() => {
			setTimeout(() => measurePager(0), 80)
		})
	})

	// 用隐藏测量层取每段真实高度，再按可用高度切页
	function measurePager(retry: number) {
		const query = uni.createSelectorQuery()
		query.selectAll('.measure-paragraph').boundingClientRect()
		query.select('.pager-measure').boundingClientRect()
		query.exec((result: any[]) => {
			const rects: any[] = result == null || result[0] == null ? [] : result[0]
			if (rects.length !== paragraphs.value.length || rects.length === 0) {
				if (retry < 3) {
					setTimeout(() => measurePager(retry + 1), 120)
				}
				return
			}
			const usable = pagerUsable.value
			const pages: string[][] = []
			let page: string[] = []
			let used = 0
			for (let index = 0; index < paragraphs.value.length; index++) {
				const rect = rects[index]
				const blockHeight = rect == null || rect.height == null ? 0 : rect.height + 16
				if (page.length > 0 && used + blockHeight > usable) {
					pages.push(page)
					page = []
					used = 0
				}
				page.push(paragraphs.value[index])
				used += blockHeight
			}
			if (page.length > 0) {
				pages.push(page)
			}
			pagerPages.value = pages
			pagerIndex.value = 0
			flipProgress.value = 0
		})
	}

	let touchStartX = 0
	let touchStartY = 0
	let touchStartAt = 0
	let ignoreTouch = false
	const touchOriginY = ref(50)

	function onPagerTouchStart(event: any) {
		const touch = event.touches == null ? null : event.touches[0]
		if (touch == null) {
			return
		}
		touchStartX = touch.clientX
		touchStartY = touch.clientY
		touchStartAt = Date.now()
		// 翻页轴心跟随手指高度，形成从指下卷起的感觉
		touchOriginY.value = Math.min(90, Math.max(10, (touch.clientY / pagerHeight.value) * 100))
		// 顶部栏、底部栏与设置面板区域内不参与翻页，点击交给按钮自己处理
		const inTopBar = touch.clientY < 120
		const panelHeight = settingsVisible.value ? 360 : 140
		const inBottomBar = touch.clientY > pagerHeight.value - panelHeight
		ignoreTouch = (chromeVisible.value || settingsVisible.value) && (inTopBar || inBottomBar)
	}

	// 手指跟手翻起纸页
	function onPagerTouchMove(event: any) {
		if (ignoreTouch) {
			return
		}
		const touch = event.touches == null ? null : event.touches[0]
		if (touch == null) {
			return
		}
		const movedX = touch.clientX - touchStartX
		const movedY = touch.clientY - touchStartY
		if (Math.abs(movedX) < 8 || Math.abs(movedX) < Math.abs(movedY)) {
			return
		}
		if (movedX < 0) {
			if (isEndScreen.value) {
				return
			}
			flipDirection.value = 'next'
			flipProgress.value = Math.min(1, -movedX / (pagerWidth.value * 0.72))
		}
	}

	function onPagerTouchEnd(event: any) {
		if (ignoreTouch) {
			return
		}
		// 目录展开时点外部由遮罩的 click 负责关闭
		if (catalogVisible.value) {
			return
		}
		if (settingsVisible.value) {
			settingsVisible.value = false
			return
		}
		if (chromeVisible.value) {
			chromeVisible.value = false
			return
		}
		const touch = event.changedTouches == null ? null : event.changedTouches[0]
		if (touch == null) {
			return
		}
		const movedX = touch.clientX - touchStartX
		const movedY = touch.clientY - touchStartY
		const elapsed = Date.now() - touchStartAt
		// 轻点：左三分之一上一页，右三分之一下一页，中间呼出工具栏
		if (Math.abs(movedX) <= 12 && Math.abs(movedY) <= 12 && elapsed < 400) {
			const third = pagerWidth.value / 3
			if (touch.clientX < third) {
				turnPage(-1)
				return
			}
			if (touch.clientX > third * 2) {
				turnPage(1)
				return
			}
			toggleChrome()
			return
		}
		if (movedX > 0) {
			if (Math.abs(movedX) / pagerWidth.value > 0.18) {
				previousScreen()
				return
			}
			cancelFlip()
			return
		}
		const passed = flipProgress.value > 0.28 || Math.abs(movedX) / pagerWidth.value > 0.22
		if (passed) {
			completeFlip()
			return
		}
		cancelFlip()
	}

	function completeFlip() {
		if (flipAnimating.value) {
			return
		}
		flipAnimating.value = true
		flipProgress.value = 1
		setTimeout(() => {
			flipAnimating.value = false
			flipProgress.value = 0
			if ((pagerIndex.value + 1) * columns.value >= pagerPages.value.length) {
				nextChapter()
				return
			}
			pagerIndex.value = pagerIndex.value + 1
		}, 470)
	}

	function cancelFlip() {
		if (flipAnimating.value) {
			return
		}
		flipAnimating.value = true
		flipProgress.value = 0
		setTimeout(() => {
			flipAnimating.value = false
		}, 320)
	}

	function previousScreen() {
		if (pagerIndex.value <= 0) {
			prevChapter()
			return
		}
		pagerIndex.value = pagerIndex.value - 1
	}

	function turnPage(delta: number) {
		if (isEndScreen.value) {
			if (delta > 0) {
				nextChapter()
			} else {
				previousScreen()
			}
			return
		}
		if (delta < 0) {
			previousScreen()
			return
		}
		completeFlip()
	}

	function selectMode(value: string) {
		setMode(value)
		if (value === 'page') {
			nextTick(() => {
				setTimeout(() => measurePager(0), 120)
			})
			return
		}
		uni.pageScrollTo({ scrollTop: 0, duration: 0 })
	}

	// 横屏：auto 跟随手机方向，也可手动锁横屏/竖屏
	function selectOrientation(value: string) {
		orientation.value = value
		const uniApi: any = uni
		if (uniApi.setPageOrientation != null) {
			uniApi.setPageOrientation({ value: value })
			return
		}
		const wxApi: any = typeof wx === 'undefined' ? null : wx
		if (wxApi != null && wxApi.setPageOrientation != null) {
			wxApi.setPageOrientation({ value: value })
		}
	}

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
				pagerIndex.value = 0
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

	.reader-pager {
		position: fixed;
		left: 0;
		right: 0;
		top: 0;
		bottom: 0;
		z-index: 5;
		overflow: hidden;
		align-items: center;
		justify-content: center;
	}

	.book-stage {
		flex: 1;
		width: 100%;
		height: 100%;
		align-items: center;
		justify-content: center;
	}

	.book-board {
		position: relative;
		border-radius: 6px;
	}

	.book-spread {
		flex-direction: row;
		justify-content: center;
		overflow: hidden;
		border-radius: 6px;
	}

	.book-page {
		box-sizing: border-box;
		padding: 0;
		overflow: hidden;
	}

	.book-page .paragraph {
		display: block;
		margin-bottom: 16px;
		text-align: justify;
	}

	.book-under {
		position: absolute;
		left: 0;
		top: 0;
		z-index: 1;
		height: 100%;
	}

	.book-static-left {
		position: absolute;
		left: 0;
		top: 0;
		z-index: 2;
	}

	.book-sheet {
		position: absolute;
		left: 0;
		top: 0;
		z-index: 3;
		width: 100%;
		height: 100%;
		transform-style: preserve-3d;
		will-change: transform;
	}

	.book-front,
	.book-back {
		position: absolute;
		left: 0;
		top: 0;
		height: 100%;
		backface-visibility: hidden;
		-webkit-backface-visibility: hidden;
		border-radius: 6px;
	}

	.book-back {
		transform: rotateY(180deg);
	}

	/* 折边层：位于纸张右缘，翻起时比主体多转一个角度，形成卷边 */
	.book-fold {
		position: absolute;
		top: 0;
		bottom: 0;
		right: 0;
		overflow: hidden;
		backface-visibility: hidden;
		-webkit-backface-visibility: hidden;
		border-radius: 0 6px 6px 0;
	}

	.book-fold-inner {
		height: 100%;
	}

	/* 翻起时贴着手指的卷曲光影，跟随翻页进度淡入 */
	.book-curl {
		position: absolute;
		left: 0;
		top: 0;
		right: 0;
		bottom: 0;
		z-index: 9;
		opacity: 0;
		pointer-events: none;
		border-radius: 6px;
		background-image: linear-gradient(90deg, rgba(0, 0, 0, 0.16), rgba(0, 0, 0, 0.02) 24%, rgba(0, 0, 0, 0) 50%, rgba(255, 255, 255, 0.3) 100%);
	}

	.book-landscape .book-sheet {
		left: 50%;
		width: 50%;
	}

	.book-end {
		position: absolute;
		left: 0;
		top: 0;
		z-index: 5;
		height: 100%;
		align-items: center;
		justify-content: center;
		border-radius: 6px;
	}

	.book-spine {
		position: absolute;
		left: 50%;
		top: 0;
		bottom: 0;
		width: 26px;
		margin-left: -13px;
		z-index: 4;
		background-image: linear-gradient(90deg, rgba(0, 0, 0, 0.16), rgba(0, 0, 0, 0.03) 42%, rgba(0, 0, 0, 0.02) 58%, rgba(0, 0, 0, 0.16));
		pointer-events: none;
	}

	.book-rings {
		position: absolute;
		left: 50%;
		top: 8px;
		bottom: 8px;
		width: 26px;
		margin-left: -13px;
		z-index: 7;
		flex-direction: column;
		justify-content: space-between;
		align-items: center;
		pointer-events: none;
	}

	.book-ring {
		width: 22px;
		height: 11px;
		border-radius: 6px;
		border: 2px solid #9A8B74;
		border-top-color: transparent;
		background-color: transparent;
	}

	.pager-hud {
		position: fixed;
		left: 0;
		right: 0;
		bottom: 10px;
		z-index: 6;
		align-items: center;
	}

	.pager-hud-text {
		font-size: 10px;
		letter-spacing: 1px;
	}

	.pager-measure {
		position: absolute;
		left: 0;
		top: 0;
		opacity: 0;
		z-index: -1;
		pointer-events: none;
	}

	.measure-paragraph {
		display: block;
		margin-bottom: 16px;
		text-align: justify;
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
