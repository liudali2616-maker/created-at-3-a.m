<template>
	<view class="gs-page cr-page" :style="themeStyle">
		<view class="gs-shell cr-shell">
			<view class="cr-head">
				<text class="cr-head-title gs-serif">{{ novel == null ? '章节管理' : novel.title }}</text>
				<text class="cr-head-sub">{{ chapters.length }} 章 · {{ novel == null ? '' : statusText(novel.status) }} · 点击编辑，长按拖动排序</text>
			</view>

			<view class="tool-row">
				<view class="tool" @click="goNewChapter">+ 章节</view>
				<view class="tool" @click="openVolumeModal(null)">+ 卷</view>
				<view class="tool" @click="openSmartSort">智能排序</view>
			</view>

			<view v-if="chapters.length === 0" class="gs-empty">
				<text class="gs-empty-title">还没有章节</text>
				<text class="gs-empty-text">新增章节手写，或回到作品列表用 TXT 导入自动分章</text>
				<view class="gs-btn gs-btn-primary gs-mt16" @click="goNewChapter">
					<text>新增第一章</text>
				</view>
			</view>

			<view v-else class="cr-body">
				<scroll-view class="cr-vol-scroll" :style="'height:' + volListHeight + 'px'" scroll-y>
					<view v-for="group in groups" :key="group.key"
						:class="group.key === expandedKey ? 'cr-vol-head cr-vol-active' : 'cr-vol-head'"
						@click="toggleGroup(group.key)">
						<text class="cr-vol-toggle">{{ group.key === expandedKey ? '▾' : '▸' }}</text>
						<text class="cr-vol-title gs-serif">{{ groupTitle(group) }}</text>
						<text class="cr-vol-count">{{ group.chapters.length }} 章</text>
					</view>
				</scroll-view>

				<view v-if="activeGroup == null" class="cr-hint">
					<text class="cr-hint-text">点击上方卷名查看该卷章节</text>
				</view>
				<view v-else class="cr-panel">
					<view class="cr-panel-head">
						<view class="cr-panel-info">
							<text class="cr-panel-title gs-serif">{{ groupTitle(activeGroup) }}</text>
							<text class="cr-panel-count">已显示 {{ loadedCount(activeGroup) }} / {{ activeGroup.chapters.length }} 章</text>
						</view>
						<view class="cr-panel-acts">
							<text v-if="activeGroup.volume != null" class="act" @click="openVolumeModal(activeGroup.volume)">重命名</text>
							<text v-if="activeGroup.volume != null" class="act act-danger" @click="removeVolume(activeGroup.volume)">删除卷</text>
							<text class="act" @click="closeActive">收起</text>
						</view>
					</view>

					<view v-if="activeGroup.chapters.length === 0" class="cr-list-empty">
						<text>该卷暂无章节</text>
					</view>
					<view v-else class="cr-ch-wrap">
						<scroll-view class="cr-ch-scroll" :scroll-y="dragId.length === 0" @scrolltolower="loadMore(activeGroup)">
							<view v-for="chapter in visibleChapters(activeGroup)" :key="chapter.id"
								:id="'ch-' + chapter.id"
								:class="rowClass(chapter)"
								@longpress="startDrag(activeGroup, chapter, $event)"
								@touchmove="onDragMove(activeGroup, $event)"
								@touchend="endDrag"
								@touchcancel="endDrag"
								@click="onRowTap(chapter)">
								<view class="cr-ch-main">
									<text class="cr-ch-seq gs-num">{{ chapter.seq }}</text>
									<view class="cr-ch-info">
										<text class="cr-ch-title">{{ chapter.title }}</text>
										<text class="cr-ch-meta">{{ formatWords(chapter.wordCount) }}</text>
									</view>
								</view>
								<text class="cr-ch-handle">⠿</text>
								<text class="cr-ch-more" @click.stop="openRowActions(chapter)">⋯</text>
							</view>
							<view v-if="!allLoaded(activeGroup)" class="cr-load-more">
								<text class="cr-load-more-text">上滑加载更多 · 已显示 {{ loadedCount(activeGroup) }} / {{ activeGroup.chapters.length }} 章</text>
							</view>
						</scroll-view>
					</view>
				</view>
			</view>
		</view>

		<!-- 卷名输入 -->
		<view v-if="volumeModalVisible" class="mask" @click="volumeModalVisible = false">
			<view class="modal" @click.stop>
				<text class="modal-title">{{ volumeEditingId == null ? '新增卷' : '重命名卷' }}</text>
				<input class="modal-input" v-model="volumeTitle" maxlength="60" placeholder="例如：第一卷 雾起" />
				<view class="modal-actions">
					<view class="gs-btn" @click="volumeModalVisible = false">
						<text>取消</text>
					</view>
					<view class="gs-btn gs-btn-primary gs-ml8" @click="saveVolume">
						<text>{{ volumeSaving ? '保存中…' : '保存' }}</text>
					</view>
				</view>
			</view>
		</view>

		<!-- 智能排序确认 -->
		<view v-if="sortVisible" class="mask" @click="sortVisible = false">
			<view class="modal" @click.stop>
				<text class="modal-title">智能排序</text>
				<text class="modal-text">按标题中的章节号在每卷内重排，共 {{ sortMoved }} 章位置会变化。卷的先后顺序不变。</text>
				<view class="sort-list">
					<view v-for="(item, idx) in sortPreview" :key="idx" class="sort-row">
						<text class="sort-from gs-num">{{ item.from }}</text>
						<text class="sort-arrow">→</text>
						<text class="sort-to gs-num">{{ item.to }}</text>
						<text class="sort-title">{{ item.title }}</text>
					</view>
				</view>
				<view class="modal-actions">
					<view class="gs-btn" @click="sortVisible = false">
						<text>取消</text>
					</view>
					<view class="gs-btn gs-btn-primary gs-ml8" @click="applySmartSort">
						<text>{{ sorting ? '排序中…' : '确认排序' }}</text>
					</view>
				</view>
			</view>
		</view>
	</view>
</template>

<script setup lang="ts">
	import { computed, ref } from 'vue'
	import { onLoad, onShow } from '@dcloudio/uni-app'
	import { themeStyle } from '../../stores/theme'
	import { formatWords } from '../../common/format'
	import {
		deleteMyChapter,
		deleteMyVolume,
		getMyNovel,
		listMyChapters,
		listMyVolumes,
		moveMyChapter,
		reorderMyChapters,
		renameMyVolume,
		createMyVolume,
		statusText
	} from '../../common/creator-api'
	import type { Chapter, Novel, Volume } from '../../common/types'

	interface VolumeGroup {
		key: string
		volume: Volume | null
		chapters: Chapter[]
	}

	interface Rect {
		top: number
		bottom: number
		height: number
	}

	const PAGE_SIZE = 20

	const novelId = ref('')
	const novel = ref<Novel | null>(null)
	const chapters = ref<Chapter[]>([])
	const volumes = ref<Volume[]>([])

	// 默认全部折叠，点卷头才展开
	const expandedKey = ref('')
	const loadedCounts = ref<Record<string, number>>({})

	const dragId = ref('')
	const dragGroupKey = ref('')
	const dragRects = ref<Rect[]>([])
	let dragChanged = false
	let suppressClick = false

	const volumeModalVisible = ref(false)
	const volumeEditingId = ref<string | null>(null)
	const volumeTitle = ref('')
	const volumeSaving = ref(false)

	const sortVisible = ref(false)
	const sorting = ref(false)
	const sortTargetIds = ref<string[]>([])
	const sortMoved = ref(0)
	const sortPreview = ref<{ from: number; to: number; title: string }[]>([])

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
		novelId.value = options == null || options.novelId == null ? '' : String(options.novelId)
	})

	onShow(() => {
		loadAll()
	})

	function loadAll() {
		if (novelId.value.length === 0) {
			return
		}
		getMyNovel(novelId.value)
			.then((data) => {
				novel.value = data
			})
			.catch(showError)
		listMyChapters(novelId.value)
			.then((data) => {
				chapters.value = data
			})
			.catch(showError)
		listMyVolumes(novelId.value)
			.then((data) => {
				volumes.value = data
			})
			.catch(showError)
	}

	function showError(error: any) {
		uni.showToast({ title: error == null ? '操作失败' : error.message, icon: 'none' })
	}

	function groupTitle(group: VolumeGroup): string {
		if (group.volume == null) {
			return group.key === 'loose' ? '未分卷' : '全部章节'
		}
		return '卷 ' + group.volume.seq + ' · ' + group.volume.title
	}

	// 展开的卷；卷头固定在章节列表上方，只有章节列表滚动
	const activeGroup = computed<VolumeGroup | null>(() => {
		if (expandedKey.value.length === 0) {
			return null
		}
		return groups.value.find((group) => group.key === expandedKey.value) ?? null
	})

	// 卷头列表高度随卷数增长，最多 180px，超出在该区域内滚动
	const volListHeight = computed<number>(() => {
		return Math.min(groups.value.length * 60 + 8, 180)
	})

	function toggleGroup(key: string) {
		expandedKey.value = expandedKey.value === key ? '' : key
	}

	function closeActive() {
		expandedKey.value = ''
	}

	// 滚动分页：先展示 20 条，滑到底部自动追加下一批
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

	function loadMore(group: VolumeGroup | null) {
		if (group == null || allLoaded(group)) {
			return
		}
		loadedCounts.value = Object.assign({}, loadedCounts.value, {
			[group.key]: loadedCount(group) + PAGE_SIZE
		})
	}

	function rowClass(chapter: Chapter): string {
		return dragId.value === chapter.id ? 'cr-ch cr-ch-dragging' : 'cr-ch'
	}

	function onRowTap(chapter: Chapter) {
		if (suppressClick) {
			return
		}
		editChapter(chapter)
	}

	function openRowActions(chapter: Chapter) {
		uni.showActionSheet({
			itemList: ['编辑', '上移', '下移', '删除'],
			success: (res: any) => {
				const index = res.tapIndex
				if (index === 0) {
					editChapter(chapter)
				} else if (index === 1) {
					move(chapter, 'UP')
				} else if (index === 2) {
					move(chapter, 'DOWN')
				} else if (index === 3) {
					removeChapter(chapter)
				}
			}
		})
	}

	function startDrag(group: VolumeGroup, chapter: Chapter, event: any) {
		if (group.chapters.length < 2) {
			return
		}
		const page = visibleChapters(group)
		if (page.length < 2) {
			return
		}
		dragId.value = chapter.id
		dragGroupKey.value = group.key
		dragChanged = false
		try {
			uni.vibrateShort({ fail: () => {} } as any)
		} catch (e) {
			// 部分环境不支持震动，忽略
		}
		const query = uni.createSelectorQuery()
		for (const item of page) {
			query.select('#ch-' + item.id).boundingClientRect()
		}
		query.exec((result: any[]) => {
			const rects: Rect[] = []
			for (const rect of result == null ? [] : result) {
				if (rect != null && rect.top != null) {
					rects.push({ top: rect.top, bottom: rect.bottom, height: rect.height })
				}
			}
			dragRects.value = rects
		})
	}

	function dragIndexAt(clientY: number, count: number): number {
		const rects = dragRects.value
		if (rects.length < count || count === 0) {
			return -1
		}
		for (let index = 0; index < count; index++) {
			if (clientY >= rects[index].top && clientY <= rects[index].bottom) {
				return index
			}
		}
		return clientY < rects[0].top ? 0 : count - 1
	}

	function onDragMove(group: VolumeGroup, event: any) {
		if (dragId.value.length === 0 || group.key !== dragGroupKey.value) {
			return
		}
		const touch = event.touches == null || event.touches.length === 0 ? null : event.touches[0]
		if (touch == null) {
			return
		}
		const current = groups.value.find((item) => item.key === dragGroupKey.value)
		if (current == null) {
			return
		}
		const page = visibleChapters(current)
		const from = page.findIndex((item) => item.id === dragId.value)
		if (from < 0) {
			return
		}
		const target = dragIndexAt(touch.clientY, page.length)
		if (target < 0 || target === from) {
			return
		}
		const next = page.slice()
		const moved = next.splice(from, 1)[0]
		next.splice(target, 0, moved)
		commitPageOrder(next)
		dragChanged = true
	}

	/**
	 * 把某一页内的新顺序回填到全书章节序列，其他卷的章节位置保持不变。
	 */
	function commitPageOrder(orderedPage: Chapter[]) {
		const next = chapters.value.slice()
		let cursor = 0
		for (let index = 0; index < next.length && cursor < orderedPage.length; index++) {
			const current = next[index]
			for (const item of orderedPage) {
				if (item.id === current.id) {
					next[index] = orderedPage[cursor]
					cursor++
					break
				}
			}
		}
		chapters.value = next
	}

	function endDrag() {
		if (dragId.value.length === 0) {
			return
		}
		dragId.value = ''
		dragGroupKey.value = ''
		dragRects.value = []
		suppressClick = true
		setTimeout(() => {
			suppressClick = false
		}, 260)
		if (!dragChanged) {
			return
		}
		dragChanged = false
		saveOrder()
	}

	function saveOrder() {
		reorderMyChapters(novelId.value, chapters.value.map((chapter) => chapter.id))
			.then(() => {
				uni.showToast({ title: '顺序已保存', icon: 'success' })
				loadAll()
			})
			.catch((error: any) => {
				showError(error)
				loadAll()
			})
	}

	function goNewChapter() {
		uni.navigateTo({ url: '/pages/creator/chapter-edit?novelId=' + novelId.value })
	}

	function editChapter(chapter: Chapter) {
		uni.navigateTo({
			url: '/pages/creator/chapter-edit?novelId=' + novelId.value + '&chapterId=' + chapter.id
		})
	}

	function move(chapter: Chapter, direction: string) {
		moveMyChapter(novelId.value, chapter.id, direction)
			.then(() => {
				loadAll()
			})
			.catch(showError)
	}

	function removeChapter(chapter: Chapter) {
		uni.showModal({
			title: '删除章节',
			content: '确定删除「' + chapter.title + '」吗？删除后序号会自动重排。',
			success: (res: any) => {
				if (!res.confirm) {
					return
				}
				deleteMyChapter(novelId.value, chapter.id)
					.then(() => {
						uni.showToast({ title: '已删除', icon: 'success' })
						loadAll()
					})
					.catch(showError)
			}
		})
	}

	function openVolumeModal(volume: Volume | null) {
		volumeEditingId.value = volume == null ? null : volume.id
		volumeTitle.value = volume == null ? '' : volume.title
		volumeModalVisible.value = true
	}

	function saveVolume() {
		if (volumeSaving.value) {
			return
		}
		const title = volumeTitle.value.trim()
		if (title.length === 0) {
			uni.showToast({ title: '卷名不能为空', icon: 'none' })
			return
		}
		volumeSaving.value = true
		const editingId = volumeEditingId.value
		const task = editingId == null
			? createMyVolume(novelId.value, title)
			: renameMyVolume(novelId.value, editingId, title)
		task.then(() => {
			volumeModalVisible.value = false
			uni.showToast({ title: '已保存', icon: 'success' })
			loadAll()
		}).catch(showError).finally(() => {
			volumeSaving.value = false
		})
	}

	function removeVolume(volume: Volume) {
		uni.showModal({
			title: '删除卷',
			content: '删除后卷内章节会保留并变为未分卷，确定删除「' + volume.title + '」吗？',
			success: (res: any) => {
				if (!res.confirm) {
					return
				}
				deleteMyVolume(novelId.value, volume.id)
					.then(() => {
						uni.showToast({ title: '已删除', icon: 'success' })
						loadAll()
					})
					.catch(showError)
			}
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

	/**
	 * 从标题中解析章节号：支持「第12章」「第十二章」「Chapter 12」「12. 标题」等写法。
	 * 无法识别时返回 NaN，排序时退回原序号，保持相对顺序。
	 */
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
			const sorted = group.chapters.slice().sort((first, second) => {
				const diff = smartOrderKey(first) - smartOrderKey(second)
				return diff === 0 ? first.seq - second.seq : diff
			})
			for (const chapter of sorted) {
				ordered.push(chapter)
			}
		}
		const moved = ordered.filter((chapter, index) => chapter.id !== chapters.value[index].id)
		if (moved.length === 0) {
			uni.showToast({ title: '当前已是正确顺序', icon: 'none' })
			return
		}
		sortTargetIds.value = ordered.map((chapter) => chapter.id)
		sortMoved.value = moved.length
		sortPreview.value = moved.slice(0, 6).map((chapter) => ({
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
		reorderMyChapters(novelId.value, sortTargetIds.value)
			.then(() => {
				uni.showToast({ title: '已按章节号排序', icon: 'success' })
				sortVisible.value = false
				loadAll()
			})
			.catch(showError)
			.finally(() => {
				sorting.value = false
			})
	}
</script>

<style>
	.cr-page {
		height: 100vh;
		min-height: 100vh;
		overflow: hidden;
		padding-bottom: 0;
		flex-direction: column;
	}

	.cr-shell {
		flex: 1;
		height: 100%;
		min-height: 0;
		overflow: hidden;
		flex-direction: column;
	}

	.cr-head {
		padding: 12px 0 14px;
		flex-shrink: 0;
	}

	.cr-head-title {
		font-size: 20px;
		font-weight: 700;
		color: var(--gs-text);
		letter-spacing: 1px;
	}

	.cr-head-sub {
		font-size: 11px;
		color: var(--gs-muted);
		margin-top: 6px;
	}

	.tool-row {
		flex-direction: row;
		align-items: center;
		margin-bottom: 12px;
		flex-shrink: 0;
	}

	.tool {
		height: 32px;
		padding: 0 14px;
		border-radius: 16px;
		border: 1px solid rgba(var(--gs-text-rgb), 0.14);
		background-color: var(--gs-surface);
		align-items: center;
		justify-content: center;
		font-size: 12px;
		color: var(--gs-text);
		margin-right: 8px;
	}

	.cr-body {
		flex: 1;
		min-height: 0;
		overflow: hidden;
		flex-direction: column;
	}

	.cr-vol-scroll {
		flex-shrink: 0;
	}

	.cr-vol-head {
		flex-direction: row;
		align-items: center;
		height: 52px;
		padding: 0 12px;
		box-sizing: border-box;
		border-radius: 14px;
		border: 1px solid rgba(var(--gs-text-rgb), 0.1);
		background-color: var(--gs-surface);
		margin-bottom: 8px;
	}

	.cr-vol-active {
		border-color: var(--gs-accent);
	}

	.cr-vol-toggle {
		width: 18px;
		font-size: 12px;
		color: var(--gs-accent);
	}

	.cr-vol-title {
		flex: 1;
		min-width: 0;
		font-size: 14px;
		font-weight: 600;
		color: var(--gs-text);
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.cr-vol-count {
		font-size: 11px;
		color: var(--gs-muted);
		margin-right: 8px;
	}

	.cr-hint {
		flex: 1;
		align-items: center;
		justify-content: center;
	}

	.cr-hint-text {
		font-size: 12px;
		color: var(--gs-faint);
	}

	.cr-panel {
		flex: 1;
		min-height: 0;
		overflow: hidden;
		flex-direction: column;
	}

	.cr-panel-head {
		flex-direction: row;
		align-items: center;
		padding: 4px 2px 10px;
		flex-shrink: 0;
	}

	.cr-panel-info {
		flex: 1;
		min-width: 0;
		flex-direction: column;
	}

	.cr-panel-title {
		font-size: 13px;
		font-weight: 600;
		color: var(--gs-text);
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.cr-panel-count {
		font-size: 11px;
		color: var(--gs-faint);
		margin-top: 3px;
	}

	.cr-panel-acts {
		flex-direction: row;
		align-items: center;
		flex-shrink: 0;
	}

	.cr-ch-wrap {
		flex: 1;
		min-height: 0;
		overflow: hidden;
	}

	.cr-ch-scroll {
		height: 100%;
	}

	.cr-load-more {
		padding: 12px 0 16px;
		align-items: center;
		justify-content: center;
	}

	.cr-load-more-text {
		font-size: 11px;
		color: var(--gs-faint);
	}

	.cr-list-empty {
		padding: 14px 4px;
	}

	.cr-list-empty text {
		font-size: 12px;
		color: var(--gs-faint);
	}

	.cr-ch {
		flex-direction: row;
		align-items: center;
		height: 54px;
		padding: 0 10px;
		box-sizing: border-box;
		border-radius: 12px;
		border: 1px solid rgba(var(--gs-text-rgb), 0.1);
		background-color: var(--gs-surface);
		margin-bottom: 8px;
	}

	.cr-ch-dragging {
		border-color: var(--gs-accent);
		background-color: var(--gs-surface);
		opacity: 0.94;
		box-shadow: 0 10px 20px rgba(0, 0, 0, 0.18);
		transform: scale(1.02);
	}

	.cr-ch-main {
		flex: 1;
		min-width: 0;
		flex-direction: row;
		align-items: center;
	}

	.cr-ch-seq {
		width: 30px;
		font-size: 12px;
		color: var(--gs-accent);
		font-weight: 600;
	}

	.cr-ch-info {
		flex: 1;
		min-width: 0;
		flex-direction: column;
	}

	.cr-ch-title {
		font-size: 14px;
		color: var(--gs-text);
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.cr-ch-meta {
		font-size: 11px;
		color: var(--gs-faint);
		margin-top: 3px;
	}

	.cr-ch-handle {
		font-size: 16px;
		color: var(--gs-faint);
		padding: 6px 8px;
	}

	.cr-ch-more {
		font-size: 16px;
		color: var(--gs-muted);
		padding: 4px 4px 4px 6px;
	}

	.act {
		font-size: 12px;
		color: var(--gs-accent);
		margin-left: 12px;
	}

	.act-danger {
		color: #C07A6E;
	}

	.mask {
		position: fixed;
		left: 0;
		right: 0;
		top: 0;
		bottom: 0;
		background-color: rgba(20, 18, 16, 0.45);
		align-items: center;
		justify-content: center;
		z-index: 200;
	}

	.modal {
		width: 86%;
		max-width: 420px;
		background-color: var(--gs-surface);
		border-radius: 16px;
		padding: 18px;
		flex-direction: column;
	}

	.modal-title {
		font-size: 16px;
		font-weight: 600;
		color: var(--gs-text);
		margin-bottom: 12px;
	}

	.modal-text {
		font-size: 12px;
		color: var(--gs-sub);
		line-height: 20px;
		margin-bottom: 10px;
	}

	.modal-input {
		height: 42px;
		border: 1px solid rgba(var(--gs-text-rgb), 0.16);
		border-radius: 10px;
		padding: 0 12px;
		font-size: 14px;
		color: var(--gs-text);
		background-color: var(--gs-bg);
	}

	.modal-actions {
		flex-direction: row;
		align-items: center;
		margin-top: 18px;
	}

	.modal-actions .gs-btn {
		flex: 1;
	}

	.sort-list {
		max-height: 240px;
		overflow-y: auto;
		margin-top: 6px;
	}

	.sort-row {
		flex-direction: row;
		align-items: center;
		padding: 6px 0;
	}

	.sort-from,
	.sort-to {
		font-size: 12px;
		color: var(--gs-accent);
		width: 26px;
	}

	.sort-arrow {
		font-size: 12px;
		color: var(--gs-muted);
		width: 18px;
	}

	.sort-title {
		flex: 1;
		min-width: 0;
		font-size: 12px;
		color: var(--gs-sub);
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
</style>
