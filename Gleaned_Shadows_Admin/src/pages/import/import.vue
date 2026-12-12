<template>
	<gs-shell title="导入小说" subtitle="TXT / Markdown 自动分章" active="import">
		<view class="gs-page">
			<view class="steps">
				<view :class="stepIndex(1)"><text :class="step === 1 ? 'step-num step-num-active' : 'step-num'">1</text><text :class="step === 1 ? 'step-label step-label-active' : 'step-label'">选择文件</text></view>
				<view class="step-line"></view>
				<view :class="stepIndex(2)"><text :class="step === 2 ? 'step-num step-num-active' : 'step-num'">2</text><text :class="step === 2 ? 'step-label step-label-active' : 'step-label'">预览分章</text></view>
				<view class="step-line"></view>
				<view :class="stepIndex(3)"><text :class="step === 3 ? 'step-num step-num-active' : 'step-num'">3</text><text :class="step === 3 ? 'step-label step-label-active' : 'step-label'">完善信息</text></view>
				<view class="step-line"></view>
				<view :class="stepIndex(4)"><text :class="step === 4 ? 'step-num step-num-active' : 'step-num'">4</text><text :class="step === 4 ? 'step-label step-label-active' : 'step-label'">完成</text></view>
			</view>

			<view v-if="step === 1" class="gs-card">
				<view class="upload-zone" @click="chooseFile">
					<text class="upload-icon">⇩</text>
					<text class="upload-title">{{ fileName.length === 0 ? '点击选择 TXT / Markdown 文件' : fileName }}</text>
					<text class="upload-hint">{{ fileName.length === 0 ? '支持 .txt / .md / .markdown，单个文件不超过 20MB' : formatFileSize(fileSize) }}</text>
					<view class="gs-btn gs-btn-gold gs-mt16">
						<text class="btn-text-dark">{{ fileName.length === 0 ? '选择文件' : '重新选择' }}</text>
					</view>
				</view>
				<view v-if="errorText.length > 0" class="error-box">
					<text class="error-text">{{ errorText }}</text>
				</view>
				<view class="step-footer">
					<text v-if="!canParse()" class="step-hint">选择文件后可开始解析</text>
					<view :class="canParse() ? 'gs-btn gs-btn-primary' : 'gs-btn gs-btn-primary btn-disabled'" @click="startPreview">
						<text class="btn-text-light">{{ parsing ? '正在解析…' : '开始解析' }}</text>
					</view>
				</view>
			</view>

			<view v-if="step === 2" class="step-content">
				<view class="gs-card">
					<view class="summary-row">
						<view class="summary-item">
							<text class="summary-label">文件名</text>
							<text class="summary-value small">{{ preview == null ? '-' : preview.fileName }}</text>
						</view>
						<view class="summary-item">
							<text class="summary-label">编码</text>
							<text class="summary-value small">{{ preview == null ? '-' : preview.encoding }}</text>
						</view>
						<view class="summary-item">
							<text class="summary-label">总字数</text>
							<text class="summary-value">{{ formatNumber(preview == null ? 0 : preview.totalChars) }}</text>
						</view>
						<view class="summary-item">
							<text class="summary-label">章节数</text>
							<text class="summary-value">{{ preview == null ? 0 : preview.chapterCount }}</text>
						</view>
						<view class="summary-item">
							<text class="summary-label">平均章字数</text>
							<text class="summary-value">{{ preview == null ? 0 : preview.averageChapterChars }}</text>
						</view>
					</view>
					<view v-if="preview != null && preview.warnings.length > 0" class="warning-box">
						<text class="warning-title">解析提示</text>
						<view v-for="(warning, index) in preview.warnings" :key="index" class="warning-row">
							<text class="warning-dot">•</text>
							<text class="warning-text">{{ warning }}</text>
						</view>
					</view>
				</view>

				<view class="gs-card gs-mt16">
					<view class="card-head">
						<text class="card-title">章节预览</text>
						<text class="gs-muted">已选 {{ includedCount }} / {{ chapters.length }} 章 · {{ formatNumber(includedWords) }} 字</text>
					</view>
					<view class="chapter-table-head">
						<text class="chk-col">收录</text>
						<text class="seq-col">序号</text>
						<text class="title-col">章节标题（可修改）</text>
						<text class="words-col">字数</text>
						<text class="preview-col">开头预览</text>
					</view>
					<scroll-view class="chapter-scroll" scroll-y="true">
						<view v-for="(chapter, index) in chapters" :key="chapter.tempId" class="chapter-row">
							<view class="chk-col" @click="toggleChapter(index)">
								<view :class="chapter.included ? 'chk chk-on' : 'chk'">
									<text v-if="chapter.included" class="chk-mark">✓</text>
								</view>
							</view>
							<text class="seq-col seq-text">{{ index + 1 }}</text>
							<input class="title-col chapter-input" v-model="chapter.title" maxlength="120" />
							<text class="words-col seq-text">{{ chapter.wordCount }}</text>
							<text class="preview-col preview-text">{{ chapter.preview }}</text>
						</view>
					</scroll-view>
					<view class="step-footer">
						<view class="gs-btn" @click="reset">
							<text class="btn-text">重新选择</text>
						</view>
						<view class="gs-btn gs-btn-primary gs-ml8" @click="goMeta">
							<text class="btn-text-light">下一步：完善信息</text>
						</view>
					</view>
				</view>
			</view>

			<view v-if="step === 3" class="step-content">
				<view class="gs-card form-card">
					<text class="card-title">作品信息</text>
					<view class="form-grid">
						<view class="field">
							<text class="label">书名 <text class="required">*</text></text>
							<input class="gs-input" v-model="title" maxlength="80" placeholder="请输入书名" />
						</view>
						<view class="field">
							<text class="label">作者 <text class="required">*</text></text>
							<input class="gs-input" v-model="authorName" maxlength="40" placeholder="请输入作者" />
						</view>
					</view>
					<view class="form-grid">
						<view class="field">
							<text class="label">分类 <text class="required">*</text></text>
							<picker :range="categoryLabels" :value="categoryIndex" @change="onCategoryChange">
								<view class="picker-input">
									<text class="picker-text">{{ categoryLabels[categoryIndex] }}</text>
									<text class="picker-arrow">▾</text>
								</view>
							</picker>
						</view>
						<view class="field">
							<text class="label">标签</text>
							<input class="gs-input" v-model="tagsText" placeholder="用英文逗号分隔，最多 5 个" />
						</view>
					</view>
					<view class="field">
						<text class="label">封面地址</text>
						<input class="gs-input" v-model="coverUrl" placeholder="选填，一期可使用默认封面" />
					</view>
					<view class="field">
						<text class="label">简介</text>
						<textarea class="gs-textarea" v-model="summary" maxlength="1200" placeholder="选填，一段话介绍这个故事" />
					</view>
					<view class="publish-summary">
						<text class="publish-text">将导入 {{ includedCount }} 章，约 {{ formatNumber(includedWords) }} 字</text>
					</view>
					<view v-if="errorText.length > 0" class="error-box">
						<text class="error-text">{{ errorText }}</text>
					</view>
					<view class="step-footer">
						<view class="gs-btn" @click="step = 2">
							<text class="btn-text">返回调整</text>
						</view>
						<view :class="publishing ? 'gs-btn gs-ml8 btn-disabled' : 'gs-btn gs-ml8'" @click="confirm(false)">
							<text class="btn-text">保存草稿</text>
						</view>
						<view :class="publishing ? 'gs-btn gs-btn-gold gs-ml8 btn-disabled' : 'gs-btn gs-btn-gold gs-ml8'" @click="confirm(true)">
							<text class="btn-text-dark">{{ publishing ? '正在导入…' : '确认并发布' }}</text>
						</view>
					</view>
				</view>
			</view>

			<view v-if="step === 4" class="gs-card success-card">
				<view class="success-mark">
					<text class="success-mark-text">✓</text>
				</view>
				<text class="success-title">导入完成</text>
				<text class="success-sub">《{{ title }}》已成功入库</text>
				<view class="result-row">
					<view class="result-item">
						<text class="result-label">章节</text>
						<text class="result-value">{{ result == null ? 0 : result.chapterCount }}</text>
					</view>
					<view class="result-item">
						<text class="result-label">字数</text>
						<text class="result-value">{{ formatNumber(result == null ? 0 : result.totalWords) }}</text>
					</view>
					<view class="result-item">
						<text class="result-label">状态</text>
						<text class="result-value small">{{ result == null ? '-' : statusText(result.status) }}</text>
					</view>
				</view>
				<view class="success-actions">
					<view class="gs-btn gs-btn-gold" @click="openChapters">
						<text class="btn-text-dark">查看章节</text>
					</view>
					<view class="gs-btn gs-ml8" @click="goNovels">
						<text class="btn-text">小说列表</text>
					</view>
					<view class="gs-btn gs-ml8" @click="reset">
						<text class="btn-text">继续导入</text>
					</view>
				</view>
			</view>
		</view>
	</gs-shell>
</template>

<script setup lang="ts">
	import { ref, computed } from 'vue'
	import { onLoad } from '@dcloudio/uni-app'
	import { requireLogin, request, upload } from '../../common/api'
	import { formatFileSize, formatNumber, statusText } from '../../common/format'
	import type { Category, ImportConfirmResult, ImportPreview } from '../../common/types'

	interface EditableChapter {
		tempId: string
		title: string
		wordCount: number
		preview: string
		included: boolean
	}

	const step = ref(1)
	const fileName = ref('')
	const filePath = ref('')
	const fileSize = ref(0)
	const parsing = ref(false)
	const publishing = ref(false)
	const preview = ref<ImportPreview | null>(null)
	const chapters = ref<EditableChapter[]>([])
	const result = ref<ImportConfirmResult | null>(null)
	const errorText = ref('')
	const title = ref('')
	const authorName = ref('')
	const coverUrl = ref('')
	const summary = ref('')
	const tagsText = ref('')
	const categories = ref<Category[]>([])
	const categoryLabels = ref<string[]>(['加载中…'])
	const categoryIndex = ref(0)

	const includedCount = computed(() => {
		let count = 0
		chapters.value.forEach((chapter: EditableChapter) => {
			if (chapter.included) {
				count++
			}
		})
		return count
	})

	const includedWords = computed(() => {
		let words = 0
		chapters.value.forEach((chapter: EditableChapter) => {
			if (chapter.included) {
				words += chapter.wordCount
			}
		})
		return words
	})

	onLoad(() => {
		if (!requireLogin()) {
			return
		}
		loadCategories()
	})

	function loadCategories() {
		request<Category[]>('GET', '/admin/v1/categories').then((list) => {
			categories.value = list
			const labels: string[] = []
			list.forEach((item: Category) => {
				labels.push(item.name)
			})
			categoryLabels.value = labels.length === 0 ? ['暂无分类'] : labels
		}).catch(() => {
		})
	}

	function stepIndex(current: number): string {
		return current === step.value ? 'step-item step-item-active' : 'step-item'
	}

	function canParse(): boolean {
		return fileName.value.length > 0 && !parsing.value
	}

	function chooseFile() {
		errorText.value = ''
		;(uni as any).chooseFile({
			count: 1,
			extension: ['.txt', '.md', '.markdown'],
			success: (res: any) => {
				const paths = res.tempFilePaths as string[]
				if (paths == null || paths.length === 0) {
					return
				}
				const file = res.tempFiles == null ? null : res.tempFiles[0]
				const name = file == null ? extractName(paths[0]) : file.name
				const size = file == null ? 0 : file.size
				filePath.value = paths[0]
				fileName.value = name
				fileSize.value = size
				title.value = name.substring(0, name.lastIndexOf('.') > 0 ? name.lastIndexOf('.') : name.length)
				if (size > 20 * 1024 * 1024) {
					errorText.value = '文件超过 20MB，请拆分后再上传'
				}
			},
			fail: (err: any) => {
				errorText.value = err.errMsg == null ? '选择文件失败' : err.errMsg
			}
		})
	}

	function extractName(path: string): string {
		const index = path.lastIndexOf('/')
		return index < 0 ? path : path.substring(index + 1)
	}

	function startPreview() {
		if (!canParse()) {
			return
		}
		if (fileSize.value > 20 * 1024 * 1024) {
			errorText.value = '文件超过 20MB，请拆分后再上传'
			return
		}
		errorText.value = ''
		parsing.value = true
		upload<ImportPreview>('/admin/v1/novels/import/preview', filePath.value)
			.then((data) => {
				preview.value = data
				const editable: EditableChapter[] = []
				data.chapters.forEach((chapter: any) => {
					editable.push({
						tempId: chapter.tempId,
						title: chapter.title,
						wordCount: chapter.wordCount,
						preview: chapter.preview,
						included: true
					})
				})
				chapters.value = editable
				step.value = 2
			})
			.catch((error: any) => {
				errorText.value = error.message
			})
			.finally(() => {
				parsing.value = false
			})
	}

	function toggleChapter(index: number) {
		const chapter = chapters.value[index]
		chapter.included = !chapter.included
	}

	function onCategoryChange(event: any) {
		categoryIndex.value = Number(event.detail.value)
	}

	function goMeta() {
		errorText.value = ''
		if (includedCount.value === 0) {
			errorText.value = '请至少保留一个章节'
			return
		}
		step.value = 3
	}

	function confirm(publishNow: boolean) {
		if (publishing.value) {
			return
		}
		errorText.value = ''
		if (title.value.trim().length === 0) {
			errorText.value = '请填写书名'
			return
		}
		if (authorName.value.trim().length === 0) {
			errorText.value = '请填写作者'
			return
		}
		if (categories.value.length === 0) {
			errorText.value = '请先在分类管理中创建分类'
			return
		}
		const tags: string[] = []
		tagsText.value.split(',').forEach((tag: string) => {
			const safe = tag.trim()
			if (safe.length > 0) {
				tags.push(safe)
			}
		})
		const overrides: any[] = []
		chapters.value.forEach((chapter: EditableChapter) => {
			overrides.push({
				tempId: chapter.tempId,
				title: chapter.title,
				included: chapter.included
			})
		})
		const category = categories.value[categoryIndex.value]
		const body = {
			fileKey: preview.value == null ? '' : preview.value.fileKey,
			title: title.value.trim(),
			authorName: authorName.value.trim(),
			coverUrl: coverUrl.value.trim(),
			summary: summary.value.trim(),
			categoryId: category.id,
			tags: tags,
			publish: publishNow,
			chapters: overrides
		}
		publishing.value = true
		request<ImportConfirmResult>('POST', '/admin/v1/novels/import/confirm', body)
			.then((data) => {
				result.value = data
				step.value = 4
			})
			.catch((error: any) => {
				errorText.value = error.message
				if (error.code === 60004 && error.detail != null && error.detail.novelId != null) {
					const existingId = error.detail.novelId
					uni.showModal({
						title: '文件已导入',
						content: '该文件此前已经确认导入，可以直接查看已有作品。',
						confirmText: '去查看',
						success: (res: any) => {
							if (res.confirm) {
								uni.redirectTo({ url: '/pages/chapters/chapters?novelId=' + existingId })
							}
						}
					})
				}
			})
			.finally(() => {
				publishing.value = false
			})
	}

	function openChapters() {
		uni.redirectTo({ url: '/pages/chapters/chapters?novelId=' + (result.value == null ? '' : result.value.novelId) })
	}

	function goNovels() {
		uni.redirectTo({ url: '/pages/novels/novels' })
	}

	function reset() {
		step.value = 1
		fileName.value = ''
		filePath.value = ''
		fileSize.value = 0
		preview.value = null
		chapters.value = []
		result.value = null
		errorText.value = ''
		title.value = ''
		authorName.value = ''
		coverUrl.value = ''
		summary.value = ''
		tagsText.value = ''
		categoryIndex.value = 0
	}
</script>

<style>
	.steps {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		max-width: 780px;
		margin: 0 auto 22px;
		padding: 14px 20px;
		box-sizing: border-box;
		background-color: rgba(255, 255, 255, 0.35);
		border-width: 1px;
		border-style: solid;
		border-color: var(--line);
		border-radius: 4px;
	}

	.step-item {
		flex-direction: row;
		align-items: center;
	}

	.step-num {
		width: 30px;
		height: 30px;
		border-radius: 15px;
		border-width: 1px;
		border-style: solid;
		border-color: var(--line-strong);
		background-color: transparent;
		color: var(--muted);
		font-family: var(--font-mono);
		font-size: 10px;
		text-align: center;
		line-height: 28px;
		margin-right: 8px;
		transition: all 0.2s ease;
	}

	.step-num-active {
		background-color: var(--ink);
		border-color: var(--gold);
		color: var(--gold-soft);
	}

	.step-label {
		font-size: 12px;
		color: var(--muted);
		letter-spacing: 0.04em;
	}

	.step-label-active {
		color: var(--ink);
		font-weight: 600;
	}

	.step-line {
		flex: 1;
		min-width: 24px;
		height: 1px;
		background-color: var(--line-strong);
		margin-left: 14px;
		margin-right: 14px;
	}

	.upload-zone {
		position: relative;
		overflow: hidden;
		border-width: 1px;
		border-style: dashed;
		border-color: rgba(198, 161, 94, 0.5);
		border-radius: 4px;
		background-color: rgba(255, 253, 248, 0.5);
		background-image: radial-gradient(520px 260px at 50% 0%, rgba(198, 161, 94, 0.1), transparent 70%);
		padding-top: 62px;
		padding-bottom: 62px;
		align-items: center;
		justify-content: center;
		flex-direction: column;
		transition: border-color 0.2s ease, background-color 0.2s ease;
	}

	.upload-zone:hover {
		border-color: var(--gold);
		background-color: rgba(255, 253, 248, 0.8);
	}

	.upload-zone::before {
		content: "TXT";
		position: absolute;
		right: 20px;
		bottom: -26px;
		font-family: var(--font-display);
		font-size: 120px;
		line-height: 1;
		color: rgba(198, 161, 94, 0.06);
		pointer-events: none;
	}

	.upload-icon {
		width: 56px;
		height: 56px;
		border-radius: 28px;
		border-width: 1px;
		border-style: solid;
		border-color: rgba(198, 161, 94, 0.5);
		background-color: rgba(198, 161, 94, 0.07);
		font-size: 24px;
		color: var(--gold-deep);
		text-align: center;
		line-height: 54px;
	}

	.upload-title {
		font-family: var(--font-display);
		font-size: 20px;
		color: var(--ink);
		margin-top: 18px;
		letter-spacing: 0.02em;
	}

	.upload-hint {
		font-family: var(--font-mono);
		font-size: 9px;
		color: var(--muted);
		letter-spacing: 1.1px;
		margin-top: 9px;
	}

	.step-footer {
		flex-direction: row;
		align-items: center;
		justify-content: flex-end;
		margin-top: 22px;
		padding-top: 18px;
		border-top-width: 1px;
		border-top-style: solid;
		border-top-color: var(--line);
	}

	.step-hint {
		font-size: 11px;
		color: var(--muted);
		letter-spacing: 0.04em;
		margin-right: auto;
	}

	.btn-disabled {
		opacity: 0.45;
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

	.error-box {
		border-left-width: 2px;
		border-left-style: solid;
		border-left-color: var(--danger);
		background-color: rgba(158, 68, 56, 0.06);
		border-radius: 0;
		padding: 10px 12px;
		margin-top: 14px;
	}

	.error-text {
		font-size: 12px;
		color: var(--danger);
	}

	.summary-row {
		flex-direction: row;
		flex-wrap: wrap;
	}

	.summary-item {
		flex: 1;
		min-width: 120px;
		flex-direction: column;
		padding: 4px 18px;
		border-right-width: 1px;
		border-right-style: solid;
		border-right-color: var(--line);
	}

	.summary-item:last-child {
		border-right-width: 0;
	}

	.summary-label {
		font-family: var(--font-mono);
		font-size: 9px;
		color: var(--muted);
		letter-spacing: 1.2px;
		text-transform: uppercase;
	}

	.summary-value {
		font-family: var(--font-display);
		font-size: 24px;
		font-weight: 700;
		color: var(--ink);
		margin-top: 8px;
		font-variant-numeric: tabular-nums;
	}

	.summary-value.small {
		font-size: 14px;
		font-weight: 500;
	}

	.warning-box {
		border-left-width: 2px;
		border-left-style: solid;
		border-left-color: var(--gold);
		background-color: rgba(198, 161, 94, 0.07);
		border-radius: 0;
		padding: 12px 14px;
		margin-top: 16px;
		flex-direction: column;
	}

	.warning-title {
		font-family: var(--font-mono);
		font-size: 9px;
		letter-spacing: 1.2px;
		color: var(--gold-deep);
		margin-bottom: 6px;
	}

	.warning-row {
		flex-direction: row;
		align-items: flex-start;
		margin-top: 3px;
	}

	.warning-dot {
		font-size: 12px;
		color: #b08c46;
		margin-right: 6px;
	}

	.warning-text {
		font-size: 12px;
		color: #7a6a4a;
		flex: 1;
	}

	.card-head {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		margin-bottom: 12px;
		padding-bottom: 12px;
		border-bottom-width: 1px;
		border-bottom-style: solid;
		border-bottom-color: var(--line);
	}

	.card-title {
		font-family: var(--font-display);
		font-size: 19px;
		font-weight: 700;
		color: var(--ink);
		letter-spacing: 0.03em;
	}

	.gs-muted {
		font-size: 12px;
		color: #8f887b;
	}

	.chapter-table-head {
		flex-direction: row;
		background-color: transparent;
		padding-top: 12px;
		padding-bottom: 12px;
		border-bottom-width: 1px;
		border-bottom-style: solid;
		border-bottom-color: var(--line-strong);
		border-radius: 0;
	}

	.chk-col {
		width: 50px;
		padding-left: 12px;
		font-family: var(--font-mono);
		font-size: 9px;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--muted);
	}

	.seq-col {
		width: 50px;
		font-family: var(--font-mono);
		font-size: 9px;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--muted);
	}

	.title-col {
		flex: 1.4;
		font-family: var(--font-mono);
		font-size: 9px;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--muted);
	}

	.words-col {
		width: 64px;
		font-family: var(--font-mono);
		font-size: 9px;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--muted);
		text-align: right;
	}

	.preview-col {
		flex: 1.6;
		font-family: var(--font-mono);
		font-size: 9px;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--muted);
		padding-right: 12px;
	}

	.chapter-scroll {
		height: 420px;
		flex-direction: column;
	}

	.chapter-row {
		flex-direction: row;
		align-items: center;
		border-bottom-width: 1px;
		border-bottom-style: solid;
		border-bottom-color: rgba(22, 19, 14, 0.06);
		padding-top: 10px;
		padding-bottom: 10px;
		transition: background-color 0.18s ease;
	}

	.chapter-row:hover {
		background-color: rgba(198, 161, 94, 0.06);
	}

	.chk {
		width: 18px;
		height: 18px;
		border-radius: 2px;
		border-width: 1px;
		border-style: solid;
		border-color: #cfc7b8;
		background-color: #ffffff;
		align-items: center;
		justify-content: center;
	}

	.chk-on {
		background-color: var(--ink);
		border-color: var(--ink);
	}

	.chk-mark {
		font-size: 11px;
		color: var(--gold-soft);
	}

	.chapter-input {
		height: 32px;
		border-width: 1px;
		border-style: solid;
		border-color: transparent;
		border-bottom-color: var(--line);
		border-radius: 0;
		padding-left: 6px;
		padding-right: 8px;
		font-size: 12px;
		color: #3a352d;
		background-color: transparent;
		margin-right: 10px;
		transition: border-color 0.2s ease, background-color 0.2s ease;
	}

	.chapter-input:focus,
	.chapter-input:focus-within {
		border-bottom-color: var(--gold);
		background-color: #ffffff;
	}

	.seq-text {
		font-family: var(--font-mono);
		font-size: 10px;
		color: #6f685d;
	}

	.preview-text {
		font-size: 11px;
		color: #a39b8e;
	}

	.form-card {
		padding: 26px;
	}

	.form-grid {
		flex-direction: row;
	}

	.field {
		flex: 1;
		flex-direction: column;
		margin-bottom: 16px;
		margin-right: 16px;
	}

	.label {
		font-family: var(--font-mono);
		font-size: 9px;
		letter-spacing: 1.4px;
		text-transform: uppercase;
		color: var(--muted);
		margin-bottom: 8px;
	}

	.required {
		color: var(--danger);
	}

	.picker-input {
		height: 42px;
		border-width: 1px;
		border-style: solid;
		border-color: #ded4c2;
		border-radius: 4px;
		background-color: #fcfaf4;
		padding-left: 13px;
		padding-right: 13px;
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
	}

	.picker-text {
		font-size: 14px;
		color: var(--ink);
	}

	.picker-arrow {
		font-size: 12px;
		color: var(--muted);
	}

	.publish-summary {
		border-left-width: 2px;
		border-left-style: solid;
		border-left-color: var(--gold);
		background-color: rgba(198, 161, 94, 0.07);
		border-radius: 0;
		padding: 12px 14px;
	}

	.publish-text {
		font-size: 12px;
		color: #6f685d;
		letter-spacing: 0.03em;
	}

	.success-card {
		align-items: center;
		padding-top: 48px;
		padding-bottom: 48px;
	}

	.success-mark {
		width: 64px;
		height: 64px;
		border-radius: 32px;
		border-width: 1px;
		border-style: solid;
		border-color: rgba(198, 161, 94, 0.5);
		background-color: rgba(198, 161, 94, 0.08);
		align-items: center;
		justify-content: center;
	}

	.success-mark-text {
		font-family: var(--font-display);
		font-size: 30px;
		color: var(--gold-deep);
	}

	.success-title {
		font-family: var(--font-display);
		font-size: 26px;
		font-weight: 700;
		color: var(--ink);
		margin-top: 18px;
		letter-spacing: 0.04em;
	}

	.success-sub {
		font-size: 12px;
		color: var(--muted);
		margin-top: 8px;
	}

	.result-row {
		flex-direction: row;
		margin-top: 28px;
	}

	.result-item {
		min-width: 120px;
		align-items: center;
		flex-direction: column;
	}

	.result-label {
		font-family: var(--font-mono);
		font-size: 9px;
		color: var(--muted);
		letter-spacing: 1.2px;
		text-transform: uppercase;
	}

	.result-value {
		font-family: var(--font-display);
		font-size: 24px;
		font-weight: 700;
		color: var(--ink);
		margin-top: 6px;
		font-variant-numeric: tabular-nums;
	}

	.result-value.small {
		font-size: 14px;
		font-weight: 500;
	}

	.success-actions {
		flex-direction: row;
		margin-top: 32px;
	}
</style>
