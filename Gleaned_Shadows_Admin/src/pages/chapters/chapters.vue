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

			<view class="gs-card">
				<view class="gs-table-header">
					<text class="gs-th seq-col">序号</text>
					<text class="gs-th title-col">章节标题</text>
					<text class="gs-th words-col">字数</text>
					<text class="gs-th time-col">更新时间</text>
					<text class="gs-th action-col">操作</text>
				</view>
				<view v-if="chapters.length === 0" class="gs-empty">
					<text class="empty-symbol">◌</text>
					<text class="gs-empty-text">还没有章节</text>
					<text class="empty-hint">可以新增章节、导入单个文件，或导入整个文件夹自动按卷分章</text>
				</view>
				<view v-for="group in groups" :key="group.key">
					<view v-if="group.volume != null" class="vol-head">
						<text class="vol-seq">卷 {{ group.volume.seq }}</text>
						<text class="vol-title">{{ group.volume.title }}</text>
						<text class="vol-count">{{ group.chapters.length }} 章</text>
						<view class="vol-actions">
							<text class="row-link" @click="openRenameVolume(group.volume)">重命名</text>
							<text class="row-link row-link-danger" @click="removeVolume(group.volume)">删除卷</text>
						</view>
					</view>
					<view v-for="chapter in group.chapters" :key="chapter.id" class="gs-table-row">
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
					<view v-if="group.volume != null && group.chapters.length === 0" class="vol-empty">
						<text class="vol-empty-text">该卷暂无章节</text>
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
	</gs-shell>
</template>

<script setup lang="ts">
	import { computed, ref } from 'vue'
	import { onLoad } from '@dcloudio/uni-app'
	import { requireLogin, request } from '../../common/api'
	import { formatDate, formatNumber, statusClass, statusText } from '../../common/format'
	import type { Chapter, ChapterDetail, Novel, Volume } from '../../common/types'

	interface VolumeGroup {
		key: string
		volume: Volume | null
		chapters: Chapter[]
	}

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

	function globalIndex(chapter: Chapter): number {
		return chapters.value.findIndex((item) => item.id === chapter.id)
	}

	function sameVolume(first: Chapter, second: Chapter): boolean {
		return (first.volumeId == null ? '' : first.volumeId) === (second.volumeId == null ? '' : second.volumeId)
	}

	function canMoveUp(chapter: Chapter): boolean {
		const index = globalIndex(chapter)
		return index > 0 && sameVolume(chapters.value[index - 1], chapter)
	}

	function canMoveDown(chapter: Chapter): boolean {
		const index = globalIndex(chapter)
		return index >= 0 && index < chapters.value.length - 1 && sameVolume(chapters.value[index + 1], chapter)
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

	async function importFolder(files: any[]) {
		const docs = files
			.filter((file) => file.name != null && /\.(txt|md|markdown)$/i.test(file.name))
			.filter((file) => typeof file.webkitRelativePath === 'string' && file.webkitRelativePath.indexOf('/') >= 0)
			.sort((first, second) => first.webkitRelativePath.localeCompare(second.webkitRelativePath))
		if (docs.length === 0) {
			uni.showToast({ title: '文件夹里没有 TXT / MD 文件', icon: 'none' })
			return
		}
		const folderName = docs[0].webkitRelativePath.split('/')[0].trim().slice(0, 60)
		const volumeName = folderName.length === 0 ? '导入卷' : folderName
		importing.value = true
		importProgress.value = '准备导入「' + volumeName + '」，共 ' + docs.length + ' 个文件…'
		try {
			let volume = volumes.value.find((item) => item.title === volumeName)
			if (volume == null) {
				volume = await request<Volume>('POST', '/admin/v1/novels/' + novelId.value + '/volumes', { title: volumeName })
			}
			let ok = 0
			let failed = 0
			for (let index = 0; index < docs.length; index++) {
				const file = docs[index]
				importProgress.value = '正在导入 ' + (index + 1) + '/' + docs.length + '：' + file.name
				const parsed = parseDocument(decodeText(await file.arrayBuffer()), file.name)
				const title = parsed.title.length === 0 ? file.name.replace(/\.[^.]+$/, '') : parsed.title
				if (parsed.content.length === 0) {
					failed++
					continue
				}
				try {
					await request('POST', '/admin/v1/novels/' + novelId.value + '/chapters', {
						title: title,
						content: parsed.content,
						volumeId: volume.id
					})
					ok++
				} catch (error) {
					failed++
				}
			}
			importProgress.value = '「' + volumeName + '」导入完成：成功 ' + ok + ' 章，失败 ' + failed + ' 章'
			loadAll()
		} catch (error: any) {
			importProgress.value = '导入失败：' + error.message
		} finally {
			importing.value = false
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

	.seq-col {
		width: 70px;
	}

	.title-col {
		flex: 1;
	}

	.words-col {
		width: 90px;
	}

	.time-col {
		width: 150px;
	}

	.action-col {
		width: 220px;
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
