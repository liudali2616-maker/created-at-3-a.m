<template>
	<gs-shell title="章节管理" :subtitle="novel == null ? '正在加载…' : novel.title + ' · ' + novel.chapterCount + ' 章'" active="novels">
		<view class="gs-page">
			<view class="top-row">
				<view class="back-row" @click="back">
					<text class="back-text">← 返回小说列表</text>
				</view>
				<view class="top-actions">
					<view v-if="novel != null" :class="statusClass(novel.status)">
						<text class="status-text">{{ statusText(novel.status) }}</text>
					</view>
					<view class="gs-btn gs-btn-sm gs-ml8" @click="editNovel">
						<text class="btn-text">编辑作品信息</text>
					</view>
					<view class="gs-btn gs-btn-sm gs-ml8" @click="openAddVolume">
						<text class="btn-text">+ 新增卷</text>
					</view>
					<view class="gs-btn gs-btn-sm gs-ml8" @click="openSmartSort">
						<text class="btn-text">智能排序</text>
					</view>
					<view class="gs-btn gs-btn-sm gs-ml8" @click="pickFolder">
						<text class="btn-text">导入文件夹</text>
					</view>
					<view class="gs-btn gs-btn-gold gs-btn-sm gs-ml8" @click="openAdd">
						<text class="btn-text-dark">+ 新增章节</text>
					</view>
				</view>
			</view>

			<view v-if="importProgress.length > 0" class="import-progress">
				<text class="import-progress-text">{{ importProgress }}</text>
			</view>

			<view class="gs-card scroll-x">
				<view v-if="chapters.length === 0" class="gs-empty">
					<text class="empty-symbol">◌</text>
					<text class="gs-empty-text">还没有章节</text>
					<text class="empty-hint">可以新增章节、导入单个文件，或导入整个文件夹自动按卷分章</text>
				</view>
				<view v-for="group in groups" :key="group.key" class="vol-group">
					<view v-if="group.volume != null || group.key === 'loose'" class="vol-head" @click="toggleGroup(group.key)">
						<text class="vol-toggle">{{ isExpanded(group.key) ? '▾' : '▸' }}</text>
						<text v-if="group.volume != null" class="vol-seq">卷 {{ group.volume.seq }}</text>
						<text class="vol-title">{{ group.volume == null ? '未分卷' : group.volume.title }}</text>
						<text class="vol-count">{{ group.chapters.length }} 章</text>
						<view v-if="group.volume != null" class="vol-actions" @click.stop>
							<text class="row-link" @click="openRenameVolume(group.volume)">重命名</text>
							<text class="row-link row-link-danger" @click="removeVolume(group.volume)">删除卷</text>
						</view>
					</view>
					<view v-if="isExpanded(group.key)">
						<view class="gs-table-header">
							<text class="gs-th drag-col"></text>
							<text class="gs-th seq-col">序号</text>
							<text class="gs-th title-col">章节标题</text>
							<text class="gs-th words-col">字数</text>
							<text class="gs-th time-col">更新时间</text>
							<text class="gs-th action-col">操作</text>
						</view>
						<scroll-view v-if="group.chapters.length > 0" scroll-y class="chapter-scroll" :style="scrollStyle(group)" @scrolltolower="loadMore(group)">
							<view v-for="chapter in visibleChapters(group)" :key="chapter.id" :data-chapter-id="chapter.id" :class="draggingId === chapter.id ? 'gs-table-row row-dragging' : 'gs-table-row'">
								<view class="gs-td drag-col">
									<text class="drag-handle" :data-drag-handle="chapter.id">⠿</text>
								</view>
								<text class="gs-td seq-col seq-text">{{ chapter.seq }}</text>
								<text class="gs-td title-col chapter-title">{{ chapter.title }}</text>
								<text class="gs-td words-col seq-text">{{ formatNumber(chapter.wordCount) }}</text>
								<text class="gs-td time-col seq-text">{{ formatDate(chapter.updatedAt) }}</text>
								<view class="gs-td action-col">
									<text class="row-link" @click="openEdit(chapter)">编辑</text>
									<text v-if="canMoveUp(chapter)" class="row-link" @click="move(chapter, 'UP')">上移</text>
									<text v-if="canMoveDown(chapter)" class="row-link" @click="move(chapter, 'DOWN')">下移</text>
									<text class="row-link row-link-danger" @click="remove(chapter)">删除</text>
								</view>
							</view>
							<view v-if="!allLoaded(group)" class="load-more">
								<text class="load-more-text">已显示 {{ loadedCount(group) }} / {{ group.chapters.length }} 章，继续滚动自动加载</text>
							</view>
						</scroll-view>
						<view v-else class="vol-empty">
							<text class="vol-empty-text">该卷暂无章节</text>
						</view>
					</view>
				</view>
			</view>
		</view>

		<gs-modal :visible="modalVisible" :title="editingId == null ? '新增章节' : '编辑章节'" @close="closeModal">
			<view v-if="editingId == null" class="field">
				<text class="label">从文件导入</text>
				<view class="import-row">
					<view class="gs-btn gs-btn-sm" @click="pickFile">
						<text class="btn-text">选择 TXT / MD</text>
					</view>
					<text class="import-hint">{{ importHint }}</text>
				</view>
			</view>
			<view class="field">
				<text class="label">所属卷</text>
				<view v-if="volumes.length === 0" class="import-row">
					<text class="hint-text">还没有卷，章节将保持未分卷</text>
				</view>
				<view v-else class="chip-row">
					<view :class="formVolumeId.length === 0 ? 'chip chip-active' : 'chip'" @click="formVolumeId = ''">
						<text :class="formVolumeId.length === 0 ? 'chip-text chip-text-active' : 'chip-text'">未分卷</text>
					</view>
					<view v-for="volume in volumes" :key="volume.id"
						:class="formVolumeId === volume.id ? 'chip chip-active' : 'chip'"
						@click="formVolumeId = volume.id">
						<text :class="formVolumeId === volume.id ? 'chip-text chip-text-active' : 'chip-text'">{{ volume.title }}</text>
					</view>
				</view>
			</view>
			<view class="field">
				<text class="label">章节标题</text>
				<input class="gs-input" v-model="formTitle" maxlength="120" placeholder="例如：第一章 雨夜来客" />
			</view>
			<view class="field">
				<text class="label">正文</text>
				<textarea class="gs-textarea content-area" v-model="formContent" placeholder="请输入章节正文" />
			</view>
			<view v-if="errorText.length > 0" class="error-box">
				<text class="error-text">{{ errorText }}</text>
			</view>
			<view class="modal-actions">
				<view class="gs-btn" @click="closeModal">
					<text class="btn-text">取消</text>
				</view>
				<view :class="saving ? 'gs-btn gs-btn-primary gs-ml8 btn-disabled' : 'gs-btn gs-btn-primary gs-ml8'" @click="saveChapter">
					<text class="btn-text-light">{{ saving ? '保存中…' : '保存' }}</text>
				</view>
			</view>
		</gs-modal>

		<gs-modal :visible="volumeModalVisible" :title="volumeEditingId == null ? '新增卷' : '重命名卷'" @close="closeVolumeModal">
			<view class="field">
				<text class="label">卷名</text>
				<input class="gs-input" v-model="volumeTitle" maxlength="60" placeholder="例如：第一卷 雾起" />
			</view>
			<view v-if="volumeError.length > 0" class="error-box">
				<text class="error-text">{{ volumeError }}</text>
			</view>
			<view class="modal-actions">
				<view class="gs-btn" @click="closeVolumeModal">
					<text class="btn-text">取消</text>
				</view>
				<view :class="volumeSaving ? 'gs-btn gs-btn-primary gs-ml8 btn-disabled' : 'gs-btn gs-btn-primary gs-ml8'" @click="saveVolume">
					<text class="btn-text-light">{{ volumeSaving ? '保存中…' : '保存' }}</text>
				</view>
			</view>
		</gs-modal>

		<gs-modal :visible="sortVisible" title="智能排序预览" @close="sortVisible = false">
			<view class="field">
				<text class="conflict-text">将按标题中的章节号在每卷内重排，共 {{ sortTotalMoved }} 章位置会变化。</text>
				<text class="conflict-hint">卷的先后顺序不变，确认后全章序号重排为 1 至 {{ chapters.length }}，小程序目录按新顺序展示。</text>
			</view>
			<view class="sort-list">
				<view v-for="(item, index) in sortPreview" :key="index" class="sort-row">
					<text class="sort-from">{{ item.from }}</text>
					<text class="sort-arrow">→</text>
					<text class="sort-to">{{ item.to }}</text>
					<text class="sort-title">{{ item.title }}</text>
				</view>
				<text v-if="sortTotalMoved > sortPreview.length" class="sort-more">…另有 {{ sortTotalMoved - sortPreview.length }} 章位置变化</text>
			</view>
			<view class="modal-actions">
				<view class="gs-btn" @click="sortVisible = false">
					<text class="btn-text">取消</text>
				</view>
				<view :class="sorting ? 'gs-btn gs-btn-primary gs-ml8 btn-disabled' : 'gs-btn gs-btn-primary gs-ml8'" @click="applySmartSort">
					<text class="btn-text-light">{{ sorting ? '排序中…' : '确认排序' }}</text>
				</view>
			</view>
		</gs-modal>

		<gs-modal :visible="conflictVisible" title="存在同名章节" @close="resolveConflict('cancel')">
			<view class="field">
				<text class="conflict-text">当前卷下已存在章节「{{ conflictTitle }}」。</text>
				<text class="conflict-hint">覆盖会用导入文件的内容替换原章节，跳过则保留原章节。</text>
			</view>
			<view class="check-row" @click="conflictApplyAll = !conflictApplyAll">
				<view :class="conflictApplyAll ? 'checkbox checkbox-on' : 'checkbox'">
					<text v-if="conflictApplyAll" class="checkbox-mark">✓</text>
				</view>
				<text class="check-text">后续同名章节都按本次选择处理</text>
			</view>
			<view class="modal-actions">
				<view class="gs-btn" @click="resolveConflict('cancel')">
					<text class="btn-text">取消导入</text>
				</view>
				<view class="gs-btn gs-ml8" @click="resolveConflict('skip')">
					<text class="btn-text">跳过</text>
				</view>
				<view class="gs-btn gs-btn-primary gs-ml8" @click="resolveConflict('overwrite')">
					<text class="btn-text-light">覆盖</text>
				</view>
			</view>
		</gs-modal>
	</gs-shell>
</template>

<script setup lang="ts">
	import { computed, onMounted, ref } from 'vue'
	import { onLoad } from '@dcloudio/uni-app'
	import { requireLogin, request } from '../../common/api'
	import { formatDate, formatNumber, statusClass, statusText } from '../../common/format'
	import type { Chapter, ChapterDetail, Novel, Volume } from '../../common/types'

	interface VolumeGroup {
		key: string
		volume: Volume | null
		chapters: Chapter[]
	}

	const PAGE_SIZE = 20

	const novelId = ref('')
	const novel = ref<Novel | null>(null)
	const chapters = ref<Chapter[]>([])
	const volumes = ref<Volume[]>([])
	const modalVisible = ref(false)
	const editingId = ref<string | null>(null)
	const formTitle = ref('')
	const formContent = ref('')
	const formVolumeId = ref('')
	const saving = ref(false)
	const errorText = ref('')
	const importHint = ref('')
	const volumeModalVisible = ref(false)
	const volumeEditingId = ref<string | null>(null)
	const volumeTitle = ref('')
	const volumeSaving = ref(false)
	const volumeError = ref('')
	const importing = ref(false)
	const importProgress = ref('')
	const collapsedGroups = ref<Record<string, boolean>>({})
	const loadedCounts = ref<Record<string, number>>({})
	const draggingId = ref('')
	const conflictVisible = ref(false)
	const conflictTitle = ref('')
	const conflictApplyAll = ref(false)
	const sortVisible = ref(false)
	const sorting = ref(false)
	const sortPreview = ref<{ from: number; to: number; title: string }[]>([])
	const sortTotalMoved = ref(0)
	const sortTargetIds = ref<string[]>([])

	let conflictResolver: ((action: string) => void) | null = null
	let conflictAutoAction = ''

	const groups = computed<VolumeGroup[]>(() => {
		if (volumes.value.length === 0) {
			return [{ key: 'all', volume: null, chapters: chapters.value }]
		}
		const result: VolumeGroup[] = volumes.value.map((volume) => ({
			key: volume.id,
			volume: volume,
			chapters: chapters.value.filter((chapter) => chapter.volumeId === volume.id)
		}))
		const loose = chapters.value.filter((chapter) => chapter.volumeId == null)
		if (loose.length > 0) {
			result.push({ key: 'loose', volume: null, chapters: loose })
		}
		return result
	})

	onLoad((options: any) => {
		if (!requireLogin()) {
			return
		}
		novelId.value = options == null || options.novelId == null ? '' : String(options.novelId)
		loadAll()
	})

	onMounted(() => {
		// #ifdef H5
		document.addEventListener('mousedown', onDocumentMouseDown)
		// #endif
	})

	function loadAll() {
		if (novelId.value.length === 0) {
			return
		}
		request<Novel>('GET', '/admin/v1/novels/' + novelId.value)
			.then((data) => {
				novel.value = data
			})
			.catch((error: any) => {
				uni.showToast({ title: error.message, icon: 'none' })
			})
		request<Chapter[]>('GET', '/admin/v1/novels/' + novelId.value + '/chapters')
			.then((data) => {
				chapters.value = data
			})
			.catch((error: any) => {
				uni.showToast({ title: error.message, icon: 'none' })
			})
		request<Volume[]>('GET', '/admin/v1/novels/' + novelId.value + '/volumes')
			.then((data) => {
				volumes.value = data
			})
			.catch(() => {
				volumes.value = []
			})
	}

	function isExpanded(key: string): boolean {
		return collapsedGroups.value[key] !== true
	}

	function toggleGroup(key: string) {
		collapsedGroups.value = Object.assign({}, collapsedGroups.value, { [key]: isExpanded(key) })
	}

	function loadedCount(group: VolumeGroup): number {
		const stored = loadedCounts.value[group.key]
		const count = stored == null ? PAGE_SIZE : stored
		return Math.min(Math.max(count, 0), group.chapters.length)
	}

	function visibleChapters(group: VolumeGroup): Chapter[] {
		return group.chapters.slice(0, loadedCount(group))
	}

	function allLoaded(group: VolumeGroup): boolean {
		return loadedCount(group) >= group.chapters.length
	}

	// 滚动分页：滚到该卷章节列表底部时自动追加下一批，不点按钮翻页
	function loadMore(group: VolumeGroup) {
		if (allLoaded(group)) {
			return
		}
		loadedCounts.value = Object.assign({}, loadedCounts.value, {
			[group.key]: loadedCount(group) + PAGE_SIZE
		})
	}

	// 每个卷的滚动区高度随已加载章节数增长，最多 8 行，超过后在该卷内部滚动
	function scrollStyle(group: VolumeGroup): string {
		const rows = Math.max(1, Math.min(visibleChapters(group).length, 8))
		return 'height:' + rows * 44 + 'px;'
	}

	function groupKeyOf(chapter: Chapter): string {
		return chapter.volumeId == null ? '' : chapter.volumeId
	}

	function globalIndex(chapter: Chapter): number {
		return chapters.value.findIndex((item) => item.id === chapter.id)
	}

	function canMoveUp(chapter: Chapter): boolean {
		const index = globalIndex(chapter)
		return index > 0 && groupKeyOf(chapters.value[index - 1]) === groupKeyOf(chapter)
	}

	function canMoveDown(chapter: Chapter): boolean {
		const index = globalIndex(chapter)
		return index >= 0 && index < chapters.value.length - 1
			&& groupKeyOf(chapters.value[index + 1]) === groupKeyOf(chapter)
	}

	let draggedId = ''
	let orderChanged = false

	function onDocumentMouseDown(event: any) {
		const target = event == null ? null : event.target
		if (target == null || typeof target.closest !== 'function') {
			return
		}
		const handle = target.closest('[data-drag-handle]')
		if (handle == null) {
			return
		}
		const chapterId = handle.getAttribute('data-drag-handle')
		if (chapterId == null || chapterId.length === 0) {
			return
		}
		if (event.preventDefault != null) {
			event.preventDefault()
		}
		draggedId = chapterId
		draggingId.value = chapterId
		orderChanged = false
		document.addEventListener('mousemove', onDragMove)
		document.addEventListener('mouseup', onDragEnd)
	}

	function onDragMove(event: any) {
		if (draggedId.length === 0) {
			return
		}
		const element = document.elementFromPoint(event.clientX, event.clientY) as any
		if (element == null || typeof element.closest !== 'function') {
			return
		}
		const row = element.closest('[data-chapter-id]')
		if (row == null) {
			return
		}
		const targetId = row.getAttribute('data-chapter-id')
		if (targetId == null || targetId === draggedId) {
			return
		}
		const from = chapters.value.findIndex((item) => item.id === draggedId)
		const to = chapters.value.findIndex((item) => item.id === targetId)
		if (from < 0 || to < 0 || from === to) {
			return
		}
		if (groupKeyOf(chapters.value[from]) !== groupKeyOf(chapters.value[to])) {
			return
		}
		const list = chapters.value.slice()
		const moved = list.splice(from, 1)[0]
		list.splice(to, 0, moved)
		chapters.value = list
		orderChanged = true
	}

	function onDragEnd() {
		document.removeEventListener('mousemove', onDragMove)
		document.removeEventListener('mouseup', onDragEnd)
		const chapterId = draggedId
		draggedId = ''
		draggingId.value = ''
		if (!orderChanged || chapterId.length === 0) {
			return
		}
		saveOrder()
	}

	function saveOrder() {
		const ids = chapters.value.map((item) => item.id)
		importProgress.value = '正在保存新顺序…'
		request<any>('PUT', '/admin/v1/novels/' + novelId.value + '/chapters/order', { ids: ids })
			.then(() => {
				uni.showToast({ title: '顺序已保存', icon: 'success' })
				importProgress.value = ''
				loadAll()
			})
			.catch((error: any) => {
				uni.showToast({ title: error.message, icon: 'none' })
				importProgress.value = ''
				loadAll()
			})
	}

	const CN_DIGITS: Record<string, number> = {
		零: 0, 〇: 0, 一: 1, 二: 2, 两: 2, 三: 3, 四: 4,
		五: 5, 六: 6, 七: 7, 八: 8, 九: 9
	}
	const CN_UNITS: Record<string, number> = { 十: 10, 百: 100, 千: 1000 }
	const CN_CHARS = '零〇一二三四五六七八九十百千两'

	function parseChineseNumber(text: string): number {
		let total = 0
		let current = 0
		for (const char of text) {
			if (CN_DIGITS[char] != null) {
				current = CN_DIGITS[char]
			} else if (CN_UNITS[char] != null) {
				total += (current === 0 ? 1 : current) * CN_UNITS[char]
				current = 0
			} else {
				return -1
			}
		}
		return total + current
	}

	function parseChapterNumber(title: string): number {
		const text = title.replace(/[０-９]/g, (char) => String.fromCharCode(char.charCodeAt(0) - 65248)).trim()
		if (text.length === 0) {
			return Number.NaN
		}
		if (/^(序章|序言|序|楔子|引子|前言|开篇)/.test(text)) {
			return 0
		}
		if (/^(尾声|后记|终章|大结局|番外)/.test(text)) {
			return 999999
		}
		const digitPattern = text.match(new RegExp('第\\s*([0-9]+)\\s*[章回节篇]'))
		if (digitPattern != null) {
			return Number(digitPattern[1])
		}
		const cnPattern = text.match(new RegExp('第\\s*([' + CN_CHARS + ']+)\\s*[章回节篇]'))
		if (cnPattern != null) {
			const parsed = parseChineseNumber(cnPattern[1])
			if (parsed >= 0) {
				return parsed
			}
		}
		const englishPattern = text.match(/[Cc]hapter\s*([0-9]+)/)
		if (englishPattern != null) {
			return Number(englishPattern[1])
		}
		const leadingDigit = text.match(/^\s*([0-9]{1,6})(?=\s|[.、,，:：_\-—]|$)/)
		if (leadingDigit != null) {
			return Number(leadingDigit[1])
		}
		const leadingCn = text.match(new RegExp('^\\s*([' + CN_CHARS + ']+)\\s*[、.\\s]'))
		if (leadingCn != null) {
			const parsed = parseChineseNumber(leadingCn[1])
			if (parsed >= 0) {
				return parsed
			}
		}
		return Number.NaN
	}

	function smartOrderKey(chapter: Chapter): number {
		const parsed = parseChapterNumber(chapter.title)
		return Number.isNaN(parsed) ? chapter.seq : parsed
	}

	function openSmartSort() {
		if (chapters.value.length < 2) {
			uni.showToast({ title: '章节太少，无需排序', icon: 'none' })
			return
		}
		const ordered: Chapter[] = []
		for (const group of groups.value) {
			const sortedGroup = group.chapters.slice().sort((first, second) => {
				const diff = smartOrderKey(first) - smartOrderKey(second)
				return diff === 0 ? first.seq - second.seq : diff
			})
			for (const chapter of sortedGroup) {
				ordered.push(chapter)
			}
		}
		const covered: Record<string, boolean> = {}
		for (const chapter of ordered) {
			covered[chapter.id] = true
		}
		for (const chapter of chapters.value) {
			if (covered[chapter.id] !== true) {
				ordered.push(chapter)
			}
		}
		const moved = ordered.filter((chapter, index) => chapter.id !== chapters.value[index].id)
		if (moved.length === 0) {
			uni.showToast({ title: '当前已是正确顺序', icon: 'none' })
			return
		}
		sortTargetIds.value = ordered.map((chapter) => chapter.id)
		sortTotalMoved.value = moved.length
		sortPreview.value = moved.slice(0, 8).map((chapter) => ({
			from: chapter.seq,
			to: ordered.findIndex((item) => item.id === chapter.id) + 1,
			title: chapter.title
		}))
		sortVisible.value = true
	}

	function applySmartSort() {
		if (sorting.value || sortTargetIds.value.length === 0) {
			return
		}
		sorting.value = true
		request<any>('PUT', '/admin/v1/novels/' + novelId.value + '/chapters/order', { ids: sortTargetIds.value })
			.then(() => {
				uni.showToast({ title: '已按章节号排序', icon: 'success' })
				sortVisible.value = false
				loadAll()
			})
			.catch((error: any) => {
				uni.showToast({ title: error.message, icon: 'none' })
			})
			.finally(() => {
				sorting.value = false
			})
	}

	function openAdd() {
		editingId.value = null
		formTitle.value = ''
		formContent.value = ''
		formVolumeId.value = ''
		errorText.value = ''
		importHint.value = ''
		modalVisible.value = true
	}

	function pickFile() {
		// #ifdef H5
		const chooseFile = (uni as any).chooseFile
		if (typeof chooseFile !== 'function') {
			importHint.value = '当前环境不支持选择本地文件'
			return
		}
		chooseFile({
			count: 1,
			type: 'all',
			extension: ['.txt', '.md', '.markdown'],
			success: (res: any) => {
				const file = res == null || res.tempFiles == null ? null : res.tempFiles[0]
				if (file != null) {
					readDocument(file)
				}
			},
			fail: () => {
				importHint.value = ''
			}
		})
		// #endif
	}

	function readDocument(file: any) {
		if (typeof file.arrayBuffer !== 'function') {
			importHint.value = '无法读取该文件'
			return
		}
		file.arrayBuffer().then((buffer: ArrayBuffer) => {
			const parsed = parseDocument(decodeText(buffer), file.name == null ? '' : file.name)
			if (parsed.content.length === 0) {
				importHint.value = '文件里没有正文内容'
				return
			}
			if (parsed.title.length > 0) {
				formTitle.value = parsed.title
			}
			formContent.value = parsed.content
			importHint.value = '已填入「' + formTitle.value + '」· 正文 ' + parsed.content.length + ' 字'
		}).catch(() => {
			importHint.value = '文件读取失败'
		})
	}

	function decodeText(buffer: ArrayBuffer): string {
		try {
			return new TextDecoder('utf-8', { fatal: true }).decode(buffer)
		} catch (error) {
			return new TextDecoder('gb18030').decode(buffer)
		}
	}

	function parseDocument(text: string, fileName: string) {
		const lines = text.replace(/^\uFEFF/, '').replace(/\r\n?/g, '\n').split('\n')
		const chapterPattern = /^(第[0-9零一二三四五六七八九十百千两]+[章回节卷]|序章|楔子|尾声|后记)/
		let title = ''
		let bodyStart = 0
		for (let index = 0; index < lines.length; index++) {
			const line = lines[index].trim()
			if (line.length === 0) {
				continue
			}
			const heading = line.match(/^#{1,6}\s+(.+?)\s*#*$/)
			if (heading != null) {
				title = heading[1].trim()
				bodyStart = index + 1
			} else if (chapterPattern.test(line)) {
				title = line
				bodyStart = index + 1
			} else {
				title = fileName.replace(/\.[^.]+$/, '').replace(/-/g, ' ').trim()
			}
			break
		}
		const content = lines.slice(bodyStart).join('\n').trim()
		return { title: title, content: content }
	}

	function pickFolder() {
		// #ifdef H5
		if (importing.value) {
			uni.showToast({ title: '正在导入，请稍候', icon: 'none' })
			return
		}
		const input = document.createElement('input')
		input.type = 'file'
		input.setAttribute('webkitdirectory', 'true')
		input.multiple = true
		input.onchange = () => {
			const selected = input.files == null ? [] : (Array.from(input.files) as any[])
			importFolder(selected)
		}
		input.click()
		// #endif
		// #ifndef H5
		uni.showToast({ title: '仅 H5 支持文件夹导入', icon: 'none' })
		// #endif
	}

	function askConflict(title: string): Promise<string> {
		if (conflictAutoAction.length > 0) {
			return Promise.resolve(conflictAutoAction)
		}
		conflictTitle.value = title
		conflictApplyAll.value = false
		conflictVisible.value = true
		return new Promise<string>((resolve) => {
			conflictResolver = (action: string) => {
				conflictVisible.value = false
				if (conflictApplyAll.value && action !== 'cancel') {
					conflictAutoAction = action
				}
				resolve(action)
			}
		})
	}

	function resolveConflict(action: string) {
		const resolver = conflictResolver
		conflictResolver = null
		if (resolver != null) {
			resolver(action)
		}
	}

	function noteFileNumber(fileName: string): number {
		const stem = fileName.replace(/\.[^.]+$/, '')
		const parsed = parseChapterNumber(stem)
		return Number.isNaN(parsed) ? Number.MAX_SAFE_INTEGER : parsed
	}

	async function importFolder(files: any[]) {
		const docs = files
			.filter((file) => file.name != null && /\.(txt|md|markdown)$/i.test(file.name))
			.filter((file) => typeof file.webkitRelativePath === 'string' && file.webkitRelativePath.indexOf('/') >= 0)
			.sort((first, second) => {
				const firstPath: string = first.webkitRelativePath
				const secondPath: string = second.webkitRelativePath
				const firstDir = firstPath.substring(0, firstPath.lastIndexOf('/'))
				const secondDir = secondPath.substring(0, secondPath.lastIndexOf('/'))
				if (firstDir !== secondDir) {
					return firstDir.localeCompare(secondDir)
				}
				const firstKey = noteFileNumber(first.name)
				const secondKey = noteFileNumber(second.name)
				if (firstKey !== secondKey) {
					return firstKey - secondKey
				}
				return firstPath.localeCompare(secondPath)
			})
		if (docs.length === 0) {
			uni.showToast({ title: '文件夹里没有 TXT / MD 文件', icon: 'none' })
			return
		}
		const folderName = docs[0].webkitRelativePath.split('/')[0].trim().slice(0, 60)
		const volumeName = folderName.length === 0 ? '导入卷' : folderName
		importing.value = true
		conflictAutoAction = ''
		importProgress.value = '准备导入「' + volumeName + '」，共 ' + docs.length + ' 个文件…'
		try {
			let volume = volumes.value.find((item) => item.title === volumeName)
			if (volume == null) {
				volume = await request<Volume>('POST', '/admin/v1/novels/' + novelId.value + '/volumes', { title: volumeName })
			}
			const existing: Record<string, Chapter> = {}
			for (const chapter of chapters.value) {
				if (chapter.volumeId === volume.id) {
					existing[chapter.title.trim().toLowerCase()] = chapter
				}
			}
			let created = 0
			let overwritten = 0
			let skipped = 0
			let failed = 0
			let cancelled = false
			for (let index = 0; index < docs.length; index++) {
				const file = docs[index]
				importProgress.value = '正在导入 ' + (index + 1) + '/' + docs.length + '：' + file.name
				const parsed = parseDocument(decodeText(await file.arrayBuffer()), file.name)
				const title = (parsed.title.length === 0 ? file.name.replace(/\.[^.]+$/, '') : parsed.title).trim()
				if (parsed.content.length === 0) {
					failed++
					continue
				}
				const key = title.toLowerCase()
				const hit = existing[key]
				if (hit != null) {
					const action = await askConflict(title)
					if (action === 'cancel') {
						cancelled = true
						break
					}
					if (action === 'skip') {
						skipped++
						continue
					}
					try {
						await request('PUT', '/admin/v1/novels/' + novelId.value + '/chapters/' + hit.id, {
							title: title,
							content: parsed.content
						})
						overwritten++
					} catch (error) {
						failed++
					}
					continue
				}
				try {
					const saved = await request<Chapter>('POST', '/admin/v1/novels/' + novelId.value + '/chapters', {
						title: title,
						content: parsed.content,
						volumeId: volume.id
					})
					existing[key] = saved
					created++
				} catch (error) {
					failed++
				}
			}
			let summary = '「' + volumeName + '」'
			if (cancelled) {
				summary += '已取消；'
			}
			summary += '新增 ' + created + ' 章，覆盖 ' + overwritten + ' 章，跳过 ' + skipped + ' 章'
			if (failed > 0) {
				summary += '，失败 ' + failed + ' 章'
			}
			importProgress.value = summary
			loadAll()
		} catch (error: any) {
			importProgress.value = '导入失败：' + error.message
		} finally {
			importing.value = false
			conflictAutoAction = ''
		}
	}

	function openEdit(chapter: Chapter) {
		errorText.value = ''
		request<ChapterDetail>('GET', '/admin/v1/novels/' + novelId.value + '/chapters/' + chapter.id)
			.then((detail) => {
				editingId.value = detail.id
				formTitle.value = detail.title
				formContent.value = detail.content
				formVolumeId.value = detail.volumeId == null ? '' : detail.volumeId
				modalVisible.value = true
			})
			.catch((error: any) => {
				uni.showToast({ title: error.message, icon: 'none' })
			})
	}

	function closeModal() {
		modalVisible.value = false
	}

	function saveChapter() {
		if (saving.value) {
			return
		}
		errorText.value = ''
		if (formTitle.value.trim().length === 0) {
			errorText.value = '请填写章节标题'
			return
		}
		if (formContent.value.trim().length === 0) {
			errorText.value = '请填写正文'
			return
		}
		saving.value = true
		const editing = editingId.value
		const body = {
			title: formTitle.value.trim(),
			content: formContent.value,
			volumeId: formVolumeId.value.length === 0 ? (editing == null ? null : 0) : formVolumeId.value
		}
		const promise = editing == null
			? request<any>('POST', '/admin/v1/novels/' + novelId.value + '/chapters', body)
			: request<any>('PUT', '/admin/v1/novels/' + novelId.value + '/chapters/' + editing, body)
		promise.then(() => {
			uni.showToast({ title: '已保存', icon: 'success' })
			modalVisible.value = false
			loadAll()
		}).catch((error: any) => {
			errorText.value = error.message
		}).finally(() => {
			saving.value = false
		})
	}

	function openAddVolume() {
		volumeEditingId.value = null
		volumeTitle.value = ''
		volumeError.value = ''
		volumeModalVisible.value = true
	}

	function openRenameVolume(volume: Volume) {
		volumeEditingId.value = volume.id
		volumeTitle.value = volume.title
		volumeError.value = ''
		volumeModalVisible.value = true
	}

	function closeVolumeModal() {
		volumeModalVisible.value = false
	}

	function saveVolume() {
		if (volumeSaving.value) {
			return
		}
		volumeError.value = ''
		const title = volumeTitle.value.trim()
		if (title.length === 0) {
			volumeError.value = '请填写卷名'
			return
		}
		volumeSaving.value = true
		const editing = volumeEditingId.value
		const promise = editing == null
			? request<Volume>('POST', '/admin/v1/novels/' + novelId.value + '/volumes', { title: title })
			: request<Volume>('PUT', '/admin/v1/novels/' + novelId.value + '/volumes/' + editing, { title: title })
		promise.then(() => {
			uni.showToast({ title: '已保存', icon: 'success' })
			volumeModalVisible.value = false
			loadAll()
		}).catch((error: any) => {
			volumeError.value = error.message
		}).finally(() => {
			volumeSaving.value = false
		})
	}

	function removeVolume(volume: Volume) {
		uni.showModal({
			title: '删除卷',
			content: '「' + volume.title + '」下的章节不会被删除，会变为未分卷。确定删除吗？',
			success: (res: any) => {
				if (!res.confirm) {
					return
				}
				request<any>('DELETE', '/admin/v1/novels/' + novelId.value + '/volumes/' + volume.id)
					.then(() => {
						uni.showToast({ title: '已删除', icon: 'success' })
						loadAll()
					})
					.catch((error: any) => {
						uni.showToast({ title: error.message, icon: 'none' })
					})
			}
		})
	}

	function move(chapter: Chapter, direction: string) {
		request<any>('POST', '/admin/v1/novels/' + novelId.value + '/chapters/' + chapter.id + '/move', {
			direction: direction
		}).then(() => {
			loadAll()
		}).catch((error: any) => {
			uni.showToast({ title: error.message, icon: 'none' })
		})
	}

	function remove(chapter: Chapter) {
		uni.showModal({
			title: '删除章节',
			content: '删除后序号会自动重排，确定删除「' + chapter.title + '」吗？',
			success: (res: any) => {
				if (!res.confirm) {
					return
				}
				request<any>('DELETE', '/admin/v1/novels/' + novelId.value + '/chapters/' + chapter.id)
					.then(() => {
						uni.showToast({ title: '已删除', icon: 'success' })
						loadAll()
					})
					.catch((error: any) => {
						uni.showToast({ title: error.message, icon: 'none' })
					})
			}
		})
	}

	function editNovel() {
		uni.redirectTo({ url: '/pages/novel-edit/novel-edit?id=' + novelId.value })
	}

	function back() {
		uni.redirectTo({ url: '/pages/novels/novels' })
	}
</script>

<style>
	.vol-group {
		margin-bottom: 10px;
	}

	/* 每卷自己的章节滚动区：宽度撑满表格，超出 8 行的部分只在本卷内部滚动 */
	.chapter-scroll {
		min-width: 720px;
	}

	.chapter-scroll .gs-table-row {
		align-items: center;
		height: 44px;
		box-sizing: border-box;
	}

	.load-more {
		padding: 10px 0;
		align-items: center;
		justify-content: center;
	}

	.load-more-text {
		font-size: 12px;
		color: #b3ab9d;
	}

	.top-row {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		margin-bottom: 14px;
	}

	.back-row {
		padding: 4px;
		flex-direction: row;
	}

	.back-text {
		font-size: 13px;
		color: #8a6420;
	}

	.top-actions {
		flex-direction: row;
		align-items: center;
	}

	.status-text {
		font-size: 11px;
	}

	.import-progress {
		background-color: #f5efdf;
		border-radius: 8px;
		padding: 10px 12px;
		margin-bottom: 12px;
	}

	.import-progress-text {
		font-size: 12px;
		color: #8a6420;
	}

	.vol-head {
		flex-direction: row;
		align-items: center;
		background-color: #f7f3ea;
		border-radius: 8px;
		padding: 8px 12px;
		margin: 10px 0 6px 0;
	}

	.vol-toggle {
		width: 18px;
		font-size: 12px;
		color: #8a6420;
	}

	.vol-seq {
		font-size: 11px;
		color: #8a6420;
		margin-right: 10px;
	}

	.vol-title {
		flex: 1;
		font-size: 13px;
		font-weight: 700;
		color: #1d1b17;
	}

	.vol-count {
		font-size: 11px;
		color: #6f685d;
		margin-right: 12px;
	}

	.vol-actions {
		flex-direction: row;
		align-items: center;
	}

	.vol-empty {
		padding: 10px 12px;
	}

	.vol-empty-text {
		font-size: 12px;
		color: #b3ab9d;
	}

	.drag-col {
		width: 34px;
		align-items: center;
		justify-content: center;
	}

	.drag-handle {
		font-size: 14px;
		color: #b3ab9d;
		padding: 4px 6px;
		cursor: move;
	}

	.row-dragging {
		background-color: #f5efdf;
	}

	.seq-col {
		width: 60px;
	}

	.title-col {
		flex: 1;
	}

	.words-col {
		width: 80px;
	}

	.time-col {
		width: 150px;
	}

	.action-col {
		width: 200px;
	}

	.seq-text {
		font-size: 12px;
		color: #6f685d;
	}

	.chapter-title {
		font-size: 13px;
		color: #1d1b17;
	}

	.row-link {
		font-size: 12px;
		color: #8a6420;
		margin-right: 12px;
	}

	.row-link-danger {
		color: #a5463a;
	}

	.empty-symbol {
		font-size: 32px;
		color: #d3cbbc;
	}

	.empty-hint {
		font-size: 12px;
		color: #b3ab9d;
		margin-top: 6px;
	}

	.field {
		flex-direction: column;
		margin-bottom: 14px;
	}

	.label {
		font-size: 12px;
		color: #6f685d;
		margin-bottom: 8px;
	}

	.import-row {
		flex-direction: row;
		align-items: center;
	}

	.import-hint {
		flex: 1;
		font-size: 12px;
		color: #8a6420;
		margin-left: 12px;
	}

	.hint-text {
		font-size: 12px;
		color: #b3ab9d;
	}

	.conflict-text {
		font-size: 13px;
		color: #1d1b17;
		margin-bottom: 8px;
	}

	.conflict-hint {
		font-size: 12px;
		color: #6f685d;
	}

	.sort-list {
		flex-direction: column;
		background-color: #f7f3ea;
		border-radius: 8px;
		padding: 8px 12px;
		max-height: 240px;
	}

	.sort-row {
		flex-direction: row;
		align-items: center;
		padding: 5px 0;
	}

	.sort-from {
		width: 34px;
		font-size: 12px;
		color: #b3ab9d;
	}

	.sort-arrow {
		width: 22px;
		font-size: 12px;
		color: #8a6420;
	}

	.sort-to {
		width: 34px;
		font-size: 12px;
		font-weight: 700;
		color: #8a6420;
	}

	.sort-title {
		flex: 1;
		font-size: 12px;
		color: #1d1b17;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.sort-more {
		font-size: 12px;
		color: #6f685d;
		margin-top: 8px;
	}

	.check-row {
		flex-direction: row;
		align-items: center;
		margin-bottom: 12px;
	}

	.checkbox {
		width: 16px;
		height: 16px;
		border-radius: 4px;
		border-width: 1px;
		border-style: solid;
		border-color: #ded6c6;
		align-items: center;
		justify-content: center;
		margin-right: 8px;
	}

	.checkbox-on {
		border-color: #8a6420;
		background-color: #f5efdf;
	}

	.checkbox-mark {
		font-size: 11px;
		color: #8a6420;
	}

	.check-text {
		font-size: 12px;
		color: #4a443b;
	}

	.chip-row {
		flex-direction: row;
		flex-wrap: wrap;
	}

	.chip {
		border-radius: 20px;
		border-width: 1px;
		border-style: solid;
		border-color: #ded6c6;
		padding: 5px 14px;
		margin-right: 8px;
		margin-bottom: 8px;
	}

	.chip-active {
		border-color: #8a6420;
		background-color: #f5efdf;
	}

	.chip-text {
		font-size: 12px;
		color: #6f685d;
	}

	.chip-text-active {
		color: #8a6420;
	}

	.content-area {
		min-height: 240px;
	}

	.modal-actions {
		flex-direction: row;
		justify-content: flex-end;
		margin-top: 8px;
	}

	.btn-text {
		font-size: 13px;
		color: #4a443b;
	}

	.btn-text-light {
		font-size: 13px;
		color: #f7f1e3;
	}

	.btn-text-dark {
		font-size: 13px;
		color: #241f17;
	}

	.btn-disabled {
		opacity: 0.5;
	}

	.error-box {
		background-color: #f8e7e3;
		border-radius: 8px;
		padding: 10px 12px;
	}

	.error-text {
		font-size: 12px;
		color: #a5463a;
	}
</style>
