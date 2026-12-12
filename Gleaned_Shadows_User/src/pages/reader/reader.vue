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
					<!-- 横屏装订铁圈：层级严格置于纸页之上 -->
					<view v-if="landscape" class="book-rings">
						<view v-for="ring in ringList" :key="ring" class="book-ring">
							<view class="book-ring-hole book-ring-hole-l"></view>
							<view class="book-ring-wire"></view>
							<view class="book-ring-hole book-ring-hole-r"></view>
						</view>
					</view>
					<view v-if="landscape" class="book-spine"></view>

					<!-- 下一屏底层：翻页过程中从下方露出（WebGL 模式下由画布绘制） -->
					<view v-if="!glReady" class="book-spread book-under" :style="paperStyle">
						<view v-for="(page, pageIdx) in underScreenPages" :key="'u' + pageIdx" class="book-page" :style="pageStyle">
							<template v-if="isUnderInlineEnd && pageIdx === 1">
								<view class="book-inline-end">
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
							</template>
							<template v-else>
								<text v-for="(paragraph, pIdx) in page" :key="pIdx" class="paragraph gs-serif"
									:style="paragraphStyle">{{ paragraph }}</text>
							</template>
						</view>
						<view v-if="isFlipping" class="book-under-shadow" :style="underShadowStyle"></view>
					</view>

					<!-- 横屏左页：保持实体不淡出，由翻过中缝的右页背面物理覆盖 -->
					<view v-if="landscape && !glReady" class="book-spread book-static-left" :style="staticLeftStyle">
						<view class="book-page" :style="pageStyle">
							<text v-for="(paragraph, pIdx) in staticLeftPage" :key="pIdx" class="paragraph gs-serif"
								:style="paragraphStyle">{{ paragraph }}</text>
						</view>
						<view v-if="isFlipping" class="book-left-shadow" :style="leftShadowStyle"></view>
					</view>

					<!-- 3D WebGL 60fps 翻页画布：静止时移出视口，翻页时零 setData 渲染软纸曲面 -->
					<canvas
						type="webgl"
						id="flipGlCanvas"
						:class="glReady ? 'book-gl-canvas book-gl-active' : 'book-gl-canvas book-gl-idle'"
						:style="boardStyle"
					></canvas>

					<!-- 翻页舞台：静止态单层直出（零额外 DOM），WebGL 不可用时自动降级为 10 段 CSS 3D 曲面折带 -->
					<view class="book-sheet" :style="sheetContainerStyle">
						<template v-if="!glReady || isCurrentInlineEnd">
							<view class="book-spread book-static-front" :style="sheetPaperStyle">
								<template v-if="isCurrentInlineEnd">
									<view class="book-inline-end">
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
								</template>
								<template v-else>
									<view v-for="(page, pageIdx) in sheetFrontPages" :key="'sf' + pageIdx" class="book-page" :style="pageStyle">
										<text v-for="(paragraph, pIdx) in page" :key="pIdx" class="paragraph gs-serif"
											:style="paragraphStyle">{{ paragraph }}</text>
									</view>
								</template>
							</view>
						</template>

						<view v-else class="book-strips">
							<view v-for="strip in stripModels" :key="strip.idx" class="book-strip" :style="strip.style">
								<!-- 折带正面（当前页切片） -->
								<view class="strip-face strip-front" :style="stripFaceStyle">
									<view class="strip-slice" :style="strip.frontSliceStyle">
										<view class="book-page" :style="pageStyle">
											<text v-for="(paragraph, pIdx) in sheetFrontSinglePage" :key="pIdx" class="paragraph gs-serif"
												:style="paragraphStyle">{{ paragraph }}</text>
										</view>
									</view>
									<view class="strip-shade" :style="strip.frontShadeStyle"></view>
								</view>
								<!-- 折带背面（下一页/新左页切片，镜像对齐） -->
								<view class="strip-face strip-back" :style="stripFaceStyle">
									<view class="strip-slice" :style="strip.backSliceStyle">
										<view class="book-page" :style="pageStyle">
											<text v-for="(paragraph, pIdx) in sheetBackSinglePage" :key="pIdx" class="paragraph gs-serif"
												:style="paragraphStyle">{{ paragraph }}</text>
										</view>
									</view>
									<view class="strip-shade" :style="strip.backShadeStyle"></view>
								</view>
							</view>
						</view>
					</view>

					<view v-if="isEndScreen && !glActive && !isFlipping" class="book-end" :style="endStyle">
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
				<text class="setting-label" :style="{ color: vars.sub }">画质</text>
				<view :class="quality === 1.5 ? 'theme-chip theme-chip-active' : 'theme-chip'" @click="selectQuality(1.5)">
					<text class="theme-text">标准</text>
				</view>
				<view :class="quality === 2 ? 'theme-chip theme-chip-active' : 'theme-chip'" @click="selectQuality(2)">
					<text class="theme-text">高清</text>
				</view>
				<view :class="quality === 3 ? 'theme-chip theme-chip-active' : 'theme-chip'" @click="selectQuality(3)">
					<text class="theme-text">极清</text>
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
	import { computed, getCurrentInstance, nextTick, ref, watch } from 'vue'
	import { onLoad, onUnload } from '@dcloudio/uni-app'
	import { request } from '../../common/api'
	import { flushProgress, recordProgress } from '../../common/progress'
	import { CAPSULE_AVOID_STYLE, TOP_INSET_STYLE } from '../../common/layout'
	import { readerState, setFontSize, setMode, setQuality, setTheme, themeVars } from '../../stores/reader'
	import { ThreePageFlipEngine } from '../../common/page-flip-gl'
	import type { FlipConfig, FlipPageData, FlipScenePages } from '../../common/page-flip-gl'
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
	const quality = computed(() => readerState.quality)

	// 横屏阅读：auto 跟随手机方向，portrait 锁竖屏，landscape 锁横屏
	const landscape = ref(false)
	const orientation = ref('auto')
	const ringList = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]

	// 翻页模式：段落按页宽与可用高度切成单页，横屏时两页并排成一屏
	const STRIP_COUNT = 10
	const STRIP_OVERLAP = 1.5
	const PERSPECTIVE_PX = 1600
	const FLIP_DURATION_MS = 420
	const CANCEL_DURATION_MS = 260
	const MOVE_THROTTLE_MS = 22

	const pagerPages = ref<string[][]>([])
	const pagerIndex = ref(0)
	const pagerWidth = ref(375)
	const pagerHeight = ref(667)
	const pagerTop = ref(30)
	const pagerBottom = ref(48)
	const pagerUsable = ref(520)
	const flipProgress = ref(0)
	const flipAnimating = ref(false)
	const flipDirection = ref<'next' | 'prev'>('next')
	let flipTimer: ReturnType<typeof setInterval> | null = null

	const columns = computed(() => (landscape.value ? 2 : 1))
	const padX = computed(() => (landscape.value ? 16 : 22))
	// 纸面宽度铺满屏幕，文字宽 = 纸面宽 - 左右内边距
	const pageWidth = computed(() => {
		const gap = landscape.value ? 26 : 0
		return Math.max(180, (pagerWidth.value - gap) / columns.value)
	})
	const measureWidth = computed(() => Math.max(160, pageWidth.value - padX.value * 2))
	// 横屏奇数页时，最后一屏右页直接内嵌「本章完」，不再多出一张空右页与独立完页
	const hasInlineLandscapeEnd = computed(() => {
		return landscape.value && pagerPages.value.length > 0 && pagerPages.value.length % 2 === 1
	})
	const screenTotal = computed(() => {
		const len = pagerPages.value.length
		if (len === 0) {
			return 1
		}
		if (hasInlineLandscapeEnd.value) {
			return Math.ceil(len / 2)
		}
		return Math.ceil(len / columns.value) + 1
	})
	const isEndScreen = computed(() => {
		return !hasInlineLandscapeEnd.value && pagerIndex.value * columns.value >= pagerPages.value.length
	})
	const canFlipNext = computed(() => pagerIndex.value < screenTotal.value - 1)
	const isFlipping = computed(() => {
		if (flipAnimating.value) {
			return true
		}
		return flipDirection.value === 'next' ? flipProgress.value > 0.001 : flipProgress.value < 0.999
	})

	// 双向翻页统一映射到 [fromIdx -> toIdx]：next 为 0->1，prev 为 1->0
	const activeFromIndex = computed(() => {
		if (flipDirection.value === 'prev' && pagerIndex.value > 0) {
			return pagerIndex.value - 1
		}
		return pagerIndex.value
	})
	const activeToIndex = computed(() => activeFromIndex.value + 1)

	const fromScreenPages = computed(() => screenPagesAt(activeFromIndex.value))
	const underScreenPages = computed(() => screenPagesAt(activeToIndex.value))
	const isCurrentInlineEnd = computed(() => {
		return hasInlineLandscapeEnd.value && activeFromIndex.value === screenTotal.value - 1
	})
	const isUnderInlineEnd = computed(() => {
		return hasInlineLandscapeEnd.value && activeToIndex.value === screenTotal.value - 1
	})

	const paragraphStyle = computed(() => ({
		color: vars.value.text,
		fontSize: fontSize.value + 'px',
		lineHeight: (fontSize.value + 13) + 'px'
	}))
	const boardStyle = computed(() => ({
		width: (pageWidth.value * columns.value + (landscape.value ? 26 : 0)) + 'px',
		height: pagerHeight.value + 'px'
	}))
	const pageStyle = computed(() => ({
		width: pageWidth.value + 'px',
		paddingLeft: padX.value + 'px',
		paddingRight: padX.value + 'px',
		paddingTop: pagerTop.value + 'px',
		boxSizing: 'border-box'
	}))
	const paperStyle = computed(() => ({
		width: (pageWidth.value * columns.value + (landscape.value ? 26 : 0)) + 'px',
		height: '100%',
		backgroundColor: vars.value.bg
	}))
	const sheetPaperStyle = computed(() => ({
		width: pageWidth.value + 'px',
		height: '100%',
		backgroundColor: vars.value.bg
	}))
	const sheetContainerStyle = computed(() => ({
		perspective: PERSPECTIVE_PX + 'px',
		perspectiveOrigin: (landscape.value ? '0%' : '18%') + ' ' + touchOriginY.value + '%'
	}))
	const sheetFrontPages = computed(() => {
		if (landscape.value) {
			const right = fromScreenPages.value[1]
			return [right == null ? [] : right]
		}
		return fromScreenPages.value
	})
	const sheetFrontSinglePage = computed(() => {
		const page = sheetFrontPages.value[0]
		return page == null ? [] : page
	})
	const sheetBackSinglePage = computed(() => {
		const page = underScreenPages.value[0]
		return page == null ? [] : page
	})
	const staticLeftPage = computed(() => {
		const left = fromScreenPages.value[0]
		return left == null ? [] : left
	})
	// 横屏左页保持实体不淡出，由翻过中缝的右页背面物理覆盖
	const staticLeftStyle = computed(() => ({
		width: pageWidth.value + 'px',
		height: '100%',
		backgroundColor: vars.value.bg,
		opacity: 1
	}))
	const endStyle = computed(() => ({
		width: (pageWidth.value * columns.value + (landscape.value ? 26 : 0)) + 'px',
		height: '100%',
		backgroundColor: vars.value.bg
	}))

	const stripWidth = computed(() => pageWidth.value / STRIP_COUNT)
	const stripFaceStyle = computed(() => ({
		backgroundColor: vars.value.bg
	}))

	// 10 段曲面折带 3D 弧面运动学与光影计算
	const stripComputation = computed(() => {
		const t = Math.min(1, Math.max(0, flipProgress.value))
		const wave = Math.sin(Math.PI * t)
		const originY = touchOriginY.value
		const fy = originY / 100
		// 手指纵向偏心率：按上半部 ecc > 0，按下半部 ecc < 0
		const ecc = (0.5 - fy) * 2
		const w = stripWidth.value
		const renderW = w + STRIP_OVERLAP
		// 中心按压最大卷曲 38°，靠近上下角增至 50°
		const curlMax = 38 + Math.abs(ecc) * 14
		const isNight = theme.value === 'night'

		const items: any[] = []
		let cumX = 0
		let cumZ = 0

		for (let i = 0; i < STRIP_COUNT; i++) {
			const u = (i + 0.5) / STRIP_COUNT
			const rawDeg = -180 * t - curlMax * wave * Math.pow(u, 1.65)
			const deg = Math.max(-180, Math.min(0, rawDeg))
			const rad = (deg * Math.PI) / 180
			const tiltX = ecc * 11 * wave * u
			const skewY = -ecc * 3.4 * wave * u

			const frontOffset = -(i * w)
			// 背面经 180° 翻转后左右顺序倒置，按 (N - 1 - i) 切片保证文字正立衔接
			const backOffset = -((STRIP_COUNT - 1 - i) * w)

			// 卷峰高光与书脊压暗
			const crest = Math.max(0, 1 - Math.abs(deg + 88) / 58) * wave
			const spineDark = Math.max(0, 1 - u / 0.3) * wave * (isNight ? 0.24 : 0.14)
			const frontHighlight = crest * (isNight ? 0.09 : 0.26)
			const frontShadeBg = frontHighlight > spineDark
				? 'rgba(255,255,255,' + frontHighlight.toFixed(3) + ')'
				: 'rgba(0,0,0,' + spineDark.toFixed(3) + ')'

			const backDark = Math.max(0, (1 - t) * 0.22 + crest * 0.12) * (isNight ? 1.1 : 0.85)
			const backShadeBg = 'rgba(0,0,0,' + Math.min(0.32, backDark).toFixed(3) + ')'

			items.push({
				idx: i,
				style: {
					width: renderW.toFixed(2) + 'px',
					transformOrigin: '0% ' + originY.toFixed(1) + '%',
					transform: 'translate3d(' + cumX.toFixed(2) + 'px, 0px, ' + cumZ.toFixed(2) + 'px)'
						+ ' rotateY(' + deg.toFixed(2) + 'deg)'
						+ ' rotateX(' + tiltX.toFixed(2) + 'deg)'
						+ ' skewY(' + skewY.toFixed(2) + 'deg)'
				},
				frontSliceStyle: {
					width: measureWidth.value + 'px',
					marginLeft: frontOffset.toFixed(2) + 'px'
				},
				backSliceStyle: {
					width: measureWidth.value + 'px',
					marginLeft: backOffset.toFixed(2) + 'px'
				},
				frontShadeStyle: {
					backgroundColor: frontShadeBg
				},
				backShadeStyle: {
					backgroundColor: backShadeBg
				}
			})

			cumX += w * Math.cos(rad)
			cumZ += -w * Math.sin(rad)
		}

		return { items, edgeX: cumX, wave, t }
	})

	const stripModels = computed(() => stripComputation.value.items)

	// 底页随翻页前缘移动的柔和落影
	const underShadowStyle = computed(() => {
		const { edgeX, wave, t } = stripComputation.value
		const baseLeft = landscape.value ? measureWidth.value + 26 : 0
		const clampedX = Math.max(0, Math.min(measureWidth.value, edgeX))
		const opacity = t < 0.65 ? wave * 0.42 : Math.max(0, (1 - t) / 0.35) * 0.25
		return {
			left: (baseLeft + Math.max(0, clampedX - 42)).toFixed(1) + 'px',
			opacity: opacity.toFixed(3)
		}
	})

	// 横屏左页被翻过纸张覆盖时的压暗投影
	const leftShadowStyle = computed(() => {
		const { t, wave } = stripComputation.value
		const opacity = t > 0.35 ? wave * 0.36 : 0
		return {
			opacity: opacity.toFixed(3)
		}
	})

	function screenPagesAt(index: number): string[][] {
		const start = index * columns.value
		const result: string[][] = []
		for (let i = 0; i < columns.value; i++) {
			const page = pagerPages.value[start + i]
			result.push(page == null ? [] : page)
		}
		return result
	}

	function stopFlipTimer() {
		if (flipTimer != null) {
			clearInterval(flipTimer)
			flipTimer = null
		}
	}

	// Three.js WebGL 60fps 翻页引擎状态（高频拖动与动画变量保持非响应式，确保翻页过程 0 次 setData）
	const glReady = ref(false)
	const glActive = ref(false)
	let glEngine: ThreePageFlipEngine | null = null
	let glInitRunning = false
	let glProgress = 0
	let glAnimating = false
	let glSceneReady = false
	let glOriginY = 50
	let devicePixelRatio = 2

	function getGlConfig(): FlipConfig {
		const boardW = pageWidth.value * columns.value + (landscape.value ? 26 : 0)
		const boardH = pagerHeight.value
		return {
			boardWidth: boardW,
			boardHeight: boardH,
			pageWidth: pageWidth.value,
			pageHeight: boardH,
			landscape: landscape.value,
			fontSize: fontSize.value,
			dpr: devicePixelRatio,
			renderScale: quality.value,
			padX: padX.value,
			padTop: pagerTop.value,
			palette: {
				bg: vars.value.bg,
				text: vars.value.text,
				sub: vars.value.sub,
				isNight: theme.value === 'night'
			}
		}
	}

	function bootGlEngine(canvas: any) {
		const engine = new ThreePageFlipEngine(canvas, getGlConfig())
		glEngine = engine
		engine.init().then((ok) => {
			glInitRunning = false
			if (ok && glEngine === engine) {
				glReady.value = true
				console.log('[reader] WebGL 翻页引擎已就绪')
				return
			}
			console.warn('[reader] WebGL 翻页引擎初始化失败，降级为 CSS 3D 折带')
			if (glEngine === engine) {
				engine.dispose()
				glEngine = null
				glReady.value = false
			}
		}).catch((error: any) => {
			glInitRunning = false
			console.warn('[reader] WebGL 翻页引擎初始化异常，降级为 CSS 3D 折带', error)
			if (glEngine === engine) {
				engine.dispose()
				glEngine = null
				glReady.value = false
			}
		})
	}

	// 按需懒加载 Three.js 引擎：在分页测量完成后才触发，不阻塞首屏与滚动模式
	function initGlEngine() {
		if (mode.value !== 'page' || loading.value || errorText.value.length > 0) {
			return
		}
		if (glEngine != null || glInitRunning) {
			return
		}
		glInitRunning = true
		// #ifdef MP-WEIXIN
		const instance = getCurrentInstance()
		const query = instance == null
			? uni.createSelectorQuery()
			: uni.createSelectorQuery().in(instance.proxy)
		query.select('#flipGlCanvas').fields({ node: true, size: true }, () => {})
		query.exec((res: any[]) => {
			const item = res == null ? null : res[0]
			const canvas = item == null ? null : item.node
			if (canvas == null) {
				glInitRunning = false
				console.warn('[reader] 未获取到 WebGL canvas 节点，翻页降级为 CSS 3D 折带', res)
				return
			}
			bootGlEngine(canvas)
		})
		// #endif
		// #ifdef H5
		const doc: any = (globalThis as any).document
		const el = doc == null ? null : doc.getElementById('flipGlCanvas')
		const canvas = el == null
			? null
			: (el.tagName === 'CANVAS' ? el : (el.querySelector ? el.querySelector('canvas') : null))
		if (canvas == null) {
			glInitRunning = false
			return
		}
		bootGlEngine(canvas)
		// #endif
	}

	function syncGlConfig() {
		if (glEngine != null && glReady.value) {
			glEngine.resize(getGlConfig())
		}
	}

	function resetGlFlip() {
		if (glEngine != null) {
			glEngine.stopAnimation()
		}
		glAnimating = false
		glSceneReady = false
		glProgress = 0
		glActive.value = false
	}

	function disposeGlEngine() {
		resetGlFlip()
		glInitRunning = false
		if (glEngine != null) {
			glEngine.dispose()
			glEngine = null
		}
		glReady.value = false
	}

	function makeFlipPage(screenIdx: number, colIdx: number, list: string[], isEnd: boolean): FlipPageData {
		return {
			key: chapterId.value + ':' + screenIdx + ':' + colIdx + (isEnd ? ':end' : ''),
			paragraphs: list == null ? [] : list,
			isEnd
		}
	}

	// 预热：在用户开始拖动前完成纹理生成与一帧渲染，消除首次翻页的首帧抖动
	function warmupGlScene() {
		if (mode.value !== 'page' || !glReady.value || glEngine == null || glAnimating || glActive.value) {
			return
		}
		if (pagerPages.value.length === 0) {
			return
		}
		try {
			const ok = glEngine.setPages(buildScenePages(pagerIndex.value))
			if (!ok) {
				return
			}
			glEngine.renderState(0, 50)
		} catch (e) {
			// 预热失败不影响正常翻页
		}
	}

	function buildScenePages(fromIdx: number): FlipScenePages {
		const toIdx = fromIdx + 1
		const fromPages = screenPagesAt(fromIdx)
		const toPages = screenPagesAt(toIdx)

		if (landscape.value) {
			const fromInlineEnd = hasInlineLandscapeEnd.value && fromIdx === screenTotal.value - 1
			const toInlineEnd = hasInlineLandscapeEnd.value && toIdx === screenTotal.value - 1
			const toFullEnd = !hasInlineLandscapeEnd.value && toIdx * 2 >= pagerPages.value.length
			return {
				staticLeft: makeFlipPage(fromIdx, 0, fromPages[0] || [], false),
				front: makeFlipPage(fromIdx, 1, fromPages[1] || [], fromInlineEnd),
				back: makeFlipPage(toIdx, 0, toPages[0] || [], toFullEnd),
				under: makeFlipPage(toIdx, 1, toPages[1] || [], toInlineEnd || toFullEnd)
			}
		}

		const fromIsEnd = !hasInlineLandscapeEnd.value && fromIdx >= pagerPages.value.length
		const toIsEnd = !hasInlineLandscapeEnd.value && toIdx >= pagerPages.value.length
		const nextPage = makeFlipPage(toIdx, 0, toPages[0] || [], toIsEnd)
		return {
			front: makeFlipPage(fromIdx, 0, fromPages[0] || [], fromIsEnd),
			back: nextPage,
			under: nextPage
		}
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
		devicePixelRatio = info == null || info.pixelRatio == null ? 2 : info.pixelRatio
		refreshPagerSize(width, height)
	})()

	;(uni as any).onWindowResize((res: any) => {
		if (res == null || res.size == null) {
			return
		}
		stopFlipTimer()
		resetGlFlip()
		flipAnimating.value = false
		flipDirection.value = 'next'
		flipProgress.value = 0
		refreshPagerSize(res.size.windowWidth, res.size.windowHeight)
		pagerPages.value = []
		pagerIndex.value = 0
		nextTick(() => {
			syncGlConfig()
			setTimeout(() => measurePager(0), 140)
		})
	})

	watch([paragraphs, fontSize, mode], () => {
		if (mode.value !== 'page') {
			return
		}
		nextTick(() => {
			setTimeout(() => measurePager(0), 80)
		})
	})

	watch([theme, fontSize], () => {
		if (mode.value === 'page' && glReady.value) {
			nextTick(() => {
				syncGlConfig()
				// 纸张配色变化后纹理需要重建，否则静止画布仍是旧底色
				if (glEngine != null) {
					glEngine.clearTexCache()
				}
				glSceneReady = false
				setTimeout(warmupGlScene, 60)
			})
		}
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
			stopFlipTimer()
			resetGlFlip()
			flipAnimating.value = false
			flipDirection.value = 'next'
			pagerPages.value = pages
			pagerIndex.value = 0
			flipProgress.value = 0
			if (glEngine != null && glReady.value) {
				glEngine.clearTexCache()
				syncGlConfig()
				// 静止页也由画布渲染：章节/字号/横竖屏变化后必须重建场景，否则会停在旧页面
				glSceneReady = false
				setTimeout(warmupGlScene, 60)
			} else {
				nextTick(() => {
					initGlEngine()
					// 静止时预热一帧：提前完成着色器编译与当前/下一屏纹理生成，避免首次翻页首帧卡顿
					setTimeout(warmupGlScene, 500)
				})
			}
		})
	}

	let touchStartX = 0
	let touchStartY = 0
	let touchStartAt = 0
	let lastMoveAt = 0
	let lastTouchX = 0
	let lastTouchAt = 0
	let velocityX = 0 // px/ms：>0 向右滑（上一页），<0 向左滑（下一页）
	let dragLocked: '' | 'next' | 'prev' = ''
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
		lastMoveAt = 0
		lastTouchX = touch.clientX
		lastTouchAt = touchStartAt
		velocityX = 0
		dragLocked = ''
		glSceneReady = false
		// 翻页轴心与弯曲形态跟随手指高度（WebGL 模式写纯 JS 变量避免无谓 setData）
		const originY = Math.min(88, Math.max(12, (touch.clientY / pagerHeight.value) * 100))
		glOriginY = originY
		if (!glReady.value) {
			touchOriginY.value = originY
		}
		// 顶部栏、底部栏与设置面板区域内不参与翻页，点击交给按钮自己处理
		const inTopBar = touch.clientY < 120
		const panelHeight = settingsVisible.value ? 360 : 140
		const inBottomBar = touch.clientY > pagerHeight.value - panelHeight
		ignoreTouch = (chromeVisible.value || settingsVisible.value) && (inTopBar || inBottomBar)
	}

	// 手指跟手翻起纸页：WebGL 模式全程 0 setData 实时渲染，降级态走 22ms 节流 CSS 折带
	function onPagerTouchMove(event: any) {
		if (ignoreTouch || flipAnimating.value || glAnimating) {
			return
		}
		const touch = event.touches == null ? null : event.touches[0]
		if (touch == null) {
			return
		}
		const now = Date.now()
		const dt = now - lastTouchAt
		if (dt > 0 && dt < 120) {
			const instV = (touch.clientX - lastTouchX) / dt
			velocityX = velocityX * 0.4 + instV * 0.6
		}
		lastTouchX = touch.clientX
		lastTouchAt = now

		const movedX = touch.clientX - touchStartX
		const movedY = touch.clientY - touchStartY

		// 放宽水平锁定容差（0.65 倍纵向位移），解决单手拇指斜向往右滑不易触发上一页的问题
		if (dragLocked === '') {
			if (Math.abs(movedX) < 6 || Math.abs(movedX) < Math.abs(movedY) * 0.65) {
				return
			}
			if (movedX < 0) {
				if (!canFlipNext.value) {
					return
				}
				dragLocked = 'next'
			} else if (movedX > 0) {
				if (pagerIndex.value <= 0) {
					return
				}
				dragLocked = 'prev'
			} else {
				return
			}
		}

		// WebGL 快路径：先渲染好当前首帧再显示画布，消除起手瞬间旧帧闪烁；整个拖动过程 0 次 setData
		if (glReady.value && glEngine != null) {
			const dragRange = pagerWidth.value * 0.68
			const fromIdx = dragLocked === 'prev' ? pagerIndex.value - 1 : pagerIndex.value
			let justPrepared = false
			if (!glSceneReady) {
				const ok = glEngine.setPages(buildScenePages(fromIdx))
				if (ok) {
					glSceneReady = true
					justPrepared = true
				}
			}
			if (glSceneReady) {
				glProgress = dragLocked === 'next'
					? Math.min(1, Math.max(0, -movedX / dragRange))
					: Math.min(1, Math.max(0, 1 - movedX / dragRange))
				glOriginY = Math.min(88, Math.max(12, (touch.clientY / pagerHeight.value) * 100))
				glEngine.renderState(glProgress, glOriginY)
				if (justPrepared && !glActive.value) {
					glActive.value = true
				}
				return
			}
		}

		// CSS 10 段折带降级路径
		if (now - lastMoveAt < MOVE_THROTTLE_MS) {
			return
		}
		const dragRange = pagerWidth.value * 0.72
		if (dragLocked === 'next') {
			const nextProgress = Math.min(1, Math.max(0, -movedX / dragRange))
			if (flipDirection.value === 'next' && Math.abs(nextProgress - flipProgress.value) < 0.012) {
				return
			}
			lastMoveAt = now
			flipDirection.value = 'next'
			flipProgress.value = nextProgress
			return
		}
		if (dragLocked === 'prev') {
			const nextProgress = Math.min(1, Math.max(0, 1 - movedX / dragRange))
			if (flipDirection.value === 'prev' && Math.abs(nextProgress - flipProgress.value) < 0.012) {
				return
			}
			lastMoveAt = now
			flipDirection.value = 'prev'
			flipProgress.value = nextProgress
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
		const locked = dragLocked
		dragLocked = ''

		// 轻点：左三分之一上一页，右三分之一下一页，中间呼出工具栏
		if (locked === '' && Math.abs(movedX) <= 12 && Math.abs(movedY) <= 12 && elapsed < 400) {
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

		// 上一页判定：降低往右滑门槛（16% 屏宽 / 0.22 进度）并支持轻拂惯性（velocityX > 0.28）
		if (locked === 'prev' || (locked === '' && movedX > 0)) {
			if (pagerIndex.value <= 0) {
				if (movedX / pagerWidth.value > 0.18 || velocityX > 0.35) {
					prevChapter()
				}
				return
			}
			if (glReady.value && glEngine != null && glSceneReady) {
				const prevProgress = 1 - glProgress
				const passedPrev = prevProgress > 0.22 || movedX / pagerWidth.value > 0.16 || velocityX > 0.28
				if (passedPrev) {
					completeGlFlipPrev()
					return
				}
				cancelGlFlipPrev()
				return
			}
			const prevProgress = 1 - flipProgress.value
			const passedPrev = prevProgress > 0.22 || movedX / pagerWidth.value > 0.16 || velocityX > 0.28
			if (passedPrev) {
				completeFlipPrev()
				return
			}
			cancelFlipPrev()
			return
		}

		// 下一页判定：22% 屏宽 / 0.28 进度 / 轻拂速度 -0.32
		if (!canFlipNext.value) {
			if (Math.abs(movedX) / pagerWidth.value > 0.20 || velocityX < -0.35) {
				nextChapter()
			}
			return
		}
		if (glReady.value && glEngine != null && glSceneReady) {
			const passed = glProgress > 0.28 || -movedX / pagerWidth.value > 0.22 || -velocityX > 0.32
			if (passed) {
				completeGlFlipNext()
				return
			}
			cancelGlFlipNext()
			return
		}
		const passed = flipProgress.value > 0.28 || Math.abs(movedX) / pagerWidth.value > 0.22 || -velocityX > 0.32
		if (passed) {
			completeFlip()
			return
		}
		cancelFlip()
	}

	function completeGlFlipNext() {
		if (glAnimating || glEngine == null) {
			return
		}
		if (!canFlipNext.value) {
			nextChapter()
			return
		}
		if (!glSceneReady) {
			const ok = glEngine.setPages(buildScenePages(pagerIndex.value))
			if (!ok) {
				completeFlip()
				return
			}
			glSceneReady = true
			glProgress = 0
			glEngine.renderState(0, glOriginY)
			glActive.value = true
		}
		glAnimating = true
		glEngine.animateTo(1, 380, () => {
			pagerIndex.value = pagerIndex.value + 1
			glAnimating = false
			glSceneReady = false
			glProgress = 0
			// 等小程序 WebView 完成新页 DOM 重绘后再隐去 WebGL 画布，避免翻页结束瞬间闪帧抖动
			nextTick(() => {
				setTimeout(() => {
					if (!glAnimating && !glSceneReady) {
						glActive.value = false
						setTimeout(warmupGlScene, 160)
					}
				}, 32)
			})
		})
	}

	function cancelGlFlipNext() {
		if (glAnimating || glEngine == null) {
			return
		}
		glAnimating = true
		glEngine.animateTo(0, 220, () => {
			glAnimating = false
			glSceneReady = false
			glProgress = 0
			glActive.value = false
		})
	}

	function completeGlFlipPrev() {
		if (glAnimating || glEngine == null) {
			return
		}
		if (pagerIndex.value <= 0) {
			prevChapter()
			return
		}
		if (!glSceneReady) {
			const ok = glEngine.setPages(buildScenePages(pagerIndex.value - 1))
			if (!ok) {
				completeFlipPrev()
				return
			}
			glSceneReady = true
			glProgress = 1
			glEngine.renderState(1, glOriginY)
			glActive.value = true
		}
		glAnimating = true
		glEngine.animateTo(0, 380, () => {
			pagerIndex.value = pagerIndex.value - 1
			glAnimating = false
			glSceneReady = false
			glProgress = 0
			nextTick(() => {
				setTimeout(() => {
					if (!glAnimating && !glSceneReady) {
						glActive.value = false
						setTimeout(warmupGlScene, 160)
					}
				}, 32)
			})
		})
	}

	function cancelGlFlipPrev() {
		if (glAnimating || glEngine == null) {
			return
		}
		glAnimating = true
		glEngine.animateTo(1, 220, () => {
			glAnimating = false
			glSceneReady = false
			glProgress = 0
			glActive.value = false
		})
	}

	// CSS 降级态：帧步进缓动推进 flipProgress，确保 10 段折带每一帧都在真实三角圆弧上
	function animateFlipTo(target: number, duration: number, onDone: () => void) {
		stopFlipTimer()
		const startVal = flipProgress.value
		const delta = target - startVal
		if (Math.abs(delta) < 0.005) {
			flipProgress.value = target
			flipAnimating.value = false
			onDone()
			return
		}
		flipAnimating.value = true
		const startTime = Date.now()
		const scaledDuration = Math.max(120, Math.round(duration * Math.max(0.35, Math.abs(delta))))
		flipTimer = setInterval(() => {
			const elapsed = Date.now() - startTime
			const raw = Math.min(1, elapsed / scaledDuration)
			// easeOutCubic：起势轻快、落纸柔和
			const eased = 1 - Math.pow(1 - raw, 3)
			flipProgress.value = startVal + delta * eased
			if (raw >= 1) {
				stopFlipTimer()
				flipProgress.value = target
				flipAnimating.value = false
				onDone()
			}
		}, 20)
	}

	function completeFlip() {
		if (flipAnimating.value) {
			return
		}
		if (!canFlipNext.value) {
			nextChapter()
			return
		}
		flipDirection.value = 'next'
		animateFlipTo(1, FLIP_DURATION_MS, () => {
			pagerIndex.value = pagerIndex.value + 1
			flipProgress.value = 0
		})
	}

	function cancelFlip() {
		if (flipAnimating.value) {
			return
		}
		flipDirection.value = 'next'
		animateFlipTo(0, CANCEL_DURATION_MS, () => {
			flipProgress.value = 0
		})
	}

	function completeFlipPrev() {
		if (flipAnimating.value) {
			return
		}
		if (pagerIndex.value <= 0) {
			prevChapter()
			return
		}
		if (flipDirection.value !== 'prev') {
			flipDirection.value = 'prev'
			flipProgress.value = 1
		}
		animateFlipTo(0, FLIP_DURATION_MS, () => {
			pagerIndex.value = pagerIndex.value - 1
			flipDirection.value = 'next'
			flipProgress.value = 0
		})
	}

	function cancelFlipPrev() {
		if (flipAnimating.value) {
			return
		}
		flipDirection.value = 'prev'
		animateFlipTo(1, CANCEL_DURATION_MS, () => {
			flipDirection.value = 'next'
			flipProgress.value = 0
		})
	}

	function previousScreen() {
		if (pagerIndex.value <= 0) {
			prevChapter()
			return
		}
		if (glReady.value && glEngine != null) {
			completeGlFlipPrev()
			return
		}
		completeFlipPrev()
	}

	function turnPage(delta: number) {
		if (delta < 0) {
			previousScreen()
			return
		}
		if (!canFlipNext.value) {
			nextChapter()
			return
		}
		if (glReady.value && glEngine != null) {
			completeGlFlipNext()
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
		disposeGlEngine()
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
		stopFlipTimer()
		disposeGlEngine()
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
		stopFlipTimer()
		disposeGlEngine()
		flipAnimating.value = false
		flipDirection.value = 'next'
		flipProgress.value = 0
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

	// 画质：1.5 标准 / 2 高清 / 3 极清，切换后重建纹理并重新预热
	function selectQuality(value: number) {
		if (quality.value === value) {
			return
		}
		setQuality(value)
		if (glEngine != null && glReady.value) {
			glEngine.clearTexCache()
			glSceneReady = false
			warmupGlScene()
		}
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
		border-radius: 0;
	}

	.book-spread {
		flex-direction: row;
		/* 横屏两页贴左右两侧，中间留出书脊/铁圈的中缝，避免文字压到装订区 */
		justify-content: space-between;
		overflow: hidden;
		border-radius: 0;
	}

	.book-page {
		box-sizing: border-box;
		padding: 0;
		overflow: hidden;
	}

	.book-page .paragraph {
		display: block;
		margin-bottom: 16px;
		/* 不做两端对齐：浏览器 justify 会压缩中文标点间距，与 canvas 排版不一致，翻页时文字会跳 */
		text-align: left;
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
		height: 100%;
	}

	/* WebGL 翻页画布层级：高于纸页(.book-sheet z-index: 6)，严格低于书脊(14)与装订铁圈(20) */
	.book-gl-canvas {
		position: absolute;
		left: 0;
		top: 0;
		z-index: 8;
		pointer-events: none;
		background-color: transparent;
		/* canvas 缓冲区是 CSS 尺寸 × dpr，显示尺寸必须锁回 100%，否则会被放大 dpr 倍导致发虚、颗粒感 */
		width: 100%;
		height: 100%;
	}

	.book-gl-idle {
		opacity: 0;
		pointer-events: none;
	}

	.book-gl-active {
		opacity: 1;
	}

	.book-sheet {
		position: absolute;
		left: 0;
		top: 0;
		z-index: 6;
		width: 100%;
		height: 100%;
		transform-style: preserve-3d;
	}

	.book-static-front {
		position: absolute;
		left: 0;
		top: 0;
		height: 100%;
		border-radius: 6px;
	}

	.book-strips {
		position: absolute;
		left: 0;
		top: 0;
		width: 100%;
		height: 100%;
		transform-style: preserve-3d;
	}

	.book-strip {
		position: absolute;
		left: 0;
		top: 0;
		height: 100%;
		transform-style: preserve-3d;
		will-change: transform;
	}

	.strip-face {
		position: absolute;
		left: 0;
		top: 0;
		width: 100%;
		height: 100%;
		overflow: hidden;
		backface-visibility: hidden;
		-webkit-backface-visibility: hidden;
	}

	.strip-back {
		transform: rotateY(180deg);
	}

	.strip-slice {
		height: 100%;
		overflow: hidden;
	}

	.strip-shade {
		position: absolute;
		left: 0;
		top: 0;
		right: 0;
		bottom: 0;
		pointer-events: none;
	}

	.book-under-shadow {
		position: absolute;
		top: 0;
		bottom: 0;
		width: 72px;
		z-index: 4;
		pointer-events: none;
		background-image: linear-gradient(90deg, rgba(0, 0, 0, 0.28), rgba(0, 0, 0, 0.1) 48%, rgba(0, 0, 0, 0));
	}

	.book-left-shadow {
		position: absolute;
		top: 0;
		bottom: 0;
		right: 0;
		width: 68%;
		z-index: 4;
		pointer-events: none;
		background-image: linear-gradient(270deg, rgba(0, 0, 0, 0.22), rgba(0, 0, 0, 0.06) 55%, rgba(0, 0, 0, 0));
	}

	.book-inline-end {
		width: 100%;
		height: 100%;
		align-items: center;
		justify-content: center;
	}

	.book-landscape .book-sheet {
		left: calc(50% + 13px);
		width: calc(50% - 13px);
	}

	.book-end {
		position: absolute;
		left: 0;
		top: 0;
		z-index: 12;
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
		z-index: 14;
		background-image: linear-gradient(90deg, rgba(0, 0, 0, 0.14), rgba(0, 0, 0, 0.02) 44%, rgba(0, 0, 0, 0.02) 56%, rgba(0, 0, 0, 0.14));
		pointer-events: none;
	}

	/* 铁圈层级严格位于纸页(.book-sheet z-index: 6)与书脊之上 */
	.book-rings {
		position: absolute;
		left: 50%;
		top: 10px;
		bottom: 10px;
		width: 30px;
		margin-left: -15px;
		z-index: 20;
		flex-direction: column;
		justify-content: space-between;
		align-items: center;
		pointer-events: none;
	}

	.book-ring {
		width: 30px;
		height: 12px;
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		position: relative;
	}

	.book-ring-hole {
		width: 5px;
		height: 5px;
		border-radius: 50%;
		background-color: rgba(24, 20, 15, 0.36);
		box-shadow: inset 0 1px 1px rgba(0, 0, 0, 0.45);
	}

	.book-ring-wire {
		position: absolute;
		left: 3px;
		right: 3px;
		top: 1px;
		height: 9px;
		border-radius: 6px;
		border: 2px solid #9A8B74;
		border-bottom-color: #6E604C;
		border-top-color: #C7B9A2;
		background-color: transparent;
		box-shadow: 0 2px 3px rgba(0, 0, 0, 0.18);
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
