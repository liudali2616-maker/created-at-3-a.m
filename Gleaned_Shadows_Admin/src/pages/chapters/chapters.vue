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
					<view class="gs-btn gs-btn-gold gs-btn-sm gs-ml8" @click="openAdd">
						<text class="btn-text-dark">+ 新增章节</text>
					</view>
				</view>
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
					<text class="empty-hint">可以新增章节，或通过导入功能自动分章</text>
				</view>
				<view v-for="(chapter, index) in chapters" :key="chapter.id" class="gs-table-row">
					<text class="gs-td seq-col seq-text">{{ chapter.seq }}</text>
					<text class="gs-td title-col chapter-title">{{ chapter.title }}</text>
					<text class="gs-td words-col seq-text">{{ formatNumber(chapter.wordCount) }}</text>
					<text class="gs-td time-col seq-text">{{ formatDate(chapter.updatedAt) }}</text>
					<view class="gs-td action-col">
						<text class="row-link" @click="openEdit(chapter)">编辑</text>
						<text v-if="index > 0" class="row-link" @click="move(chapter, 'UP')">上移</text>
						<text v-if="index < chapters.length - 1" class="row-link" @click="move(chapter, 'DOWN')">下移</text>
						<text class="row-link row-link-danger" @click="remove(chapter)">删除</text>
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
	</gs-shell>
</template>

<script setup lang="ts">
	import { ref } from 'vue'
	import { onLoad } from '@dcloudio/uni-app'
	import { requireLogin, request } from '../../common/api'
	import { formatDate, formatNumber, statusClass, statusText } from '../../common/format'
	import type { Chapter, ChapterDetail, Novel } from '../../common/types'

	const novelId = ref('')
	const novel = ref<Novel | null>(null)
	const chapters = ref<Chapter[]>([])
	const modalVisible = ref(false)
	const editingId = ref<string | null>(null)
	const formTitle = ref('')
	const formContent = ref('')
	const saving = ref(false)
	const errorText = ref('')
	const importHint = ref('')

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
	}

	function openAdd() {
		editingId.value = null
		formTitle.value = ''
		formContent.value = ''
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

	function openEdit(chapter: Chapter) {
		errorText.value = ''
		request<ChapterDetail>('GET', '/admin/v1/novels/' + novelId.value + '/chapters/' + chapter.id)
			.then((detail) => {
				editingId.value = detail.id
				formTitle.value = detail.title
				formContent.value = detail.content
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
		const body = {
			title: formTitle.value.trim(),
			content: formContent.value
		}
		const editing = editingId.value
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
