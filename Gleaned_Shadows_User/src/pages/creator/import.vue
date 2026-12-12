<template>
	<view class="gs-page" :style="themeStyle">
		<view class="gs-shell">
			<view class="cr-head">
				<text class="cr-head-title gs-serif">导入小说</text>
				<text class="cr-head-sub">支持 TXT / Markdown，自动按章节标题分章</text>
			</view>

			<view class="pick-card" @click="pickFile">
				<text class="pick-title">{{ parsing ? '正在解析…' : (preview == null ? '选择本地文件' : '重新选择文件') }}</text>
				<text class="pick-hint">从聊天文件或手机目录中选择 .txt / .md</text>
			</view>

			<view class="rule-card">
				<view class="rule-head" @click="rulesOpen = !rulesOpen">
					<text class="rule-title">导入规则 · 点击{{ rulesOpen ? '收起' : '展开' }}</text>
					<text class="rule-toggle">{{ rulesOpen ? '−' : '+' }}</text>
				</view>
				<view v-if="rulesOpen" class="rule-body">
					<view v-for="(item, idx) in IMPORT_RULES" :key="idx" class="rule-row">
						<text class="rule-index">{{ idx + 1 }}</text>
						<text class="rule-text">{{ item }}</text>
					</view>
					<view class="rule-example">
						<text class="rule-example-title">文件示例：</text>
						<text class="rule-example-line">第一章 夜行的列车</text>
						<text class="rule-example-line">（正文第一段……）</text>
						<text class="rule-example-line"> </text>
						<text class="rule-example-line">第二章 没有人下车</text>
						<text class="rule-example-line">（正文第二段……）</text>
					</view>
				</view>
			</view>

			<block v-if="preview != null">
				<view class="info-card">
					<view class="info-row">
						<text class="info-label">文件</text>
						<text class="info-value">{{ preview.fileName }}</text>
					</view>
					<view class="info-row">
						<text class="info-label">编码</text>
						<text class="info-value">{{ preview.encoding }}</text>
					</view>
					<view class="info-row">
						<text class="info-label">规模</text>
						<text class="info-value">{{ preview.chapterCount }} 章 · {{ formatWords(preview.totalChars) }}</text>
					</view>
					<view v-if="preview.warnings.length > 0" class="warn-box">
						<text v-for="(item, idx) in preview.warnings" :key="idx" class="warn-text">· {{ item }}</text>
					</view>
				</view>

				<view class="form-card">
					<view class="field">
						<text class="label">书名</text>
						<input class="input" v-model="title" maxlength="80" placeholder="请输入书名" />
					</view>
					<view class="field">
						<text class="label">作者名</text>
						<input class="input" v-model="authorName" maxlength="40" placeholder="读者看到的署名" />
					</view>
					<view class="field">
						<text class="label">分类</text>
						<view class="chip-row">
							<view
								v-for="item in categories"
								:key="item.id"
								:class="categoryId === item.id ? 'chip chip-active' : 'chip'"
								@click="categoryId = item.id"
							>
								<text :class="categoryId === item.id ? 'chip-text chip-text-active' : 'chip-text'">{{ item.name }}</text>
							</view>
						</view>
					</view>
					<view class="field">
						<text class="label">导入后</text>
						<view class="chip-row">
							<view :class="publish ? 'chip' : 'chip chip-active'" @click="publish = false">
								<text :class="publish ? 'chip-text' : 'chip-text chip-text-active'">存为草稿</text>
							</view>
							<view :class="publish ? 'chip chip-active' : 'chip'" @click="publish = true">
								<text :class="publish ? 'chip-text chip-text-active' : 'chip-text'">直接发布</text>
							</view>
						</view>
					</view>
				</view>

				<view class="chapter-preview">
					<text class="preview-title">章节预览</text>
					<view v-for="item in preview.chapters.slice(0, 6)" :key="item.tempId" class="preview-row">
						<text class="preview-name">{{ item.title }}</text>
						<text class="preview-words">{{ item.wordCount }} 字</text>
					</view>
					<text v-if="preview.chapters.length > 6" class="preview-more">
						… 还有 {{ preview.chapters.length - 6 }} 章
					</text>
				</view>

				<view class="save-bar">
					<view class="gs-btn gs-flex1" @click="reset">
						<text>重选</text>
					</view>
					<view class="gs-btn gs-btn-primary gs-flex1 gs-ml8" @click="confirm">
						<text>{{ importing ? '导入中…' : '确认导入' }}</text>
					</view>
				</view>
			</block>
			<view class="foot-space"></view>
		</view>
	</view>
</template>

<script setup lang="ts">
	import { ref, watch } from 'vue'
	import { onLoad } from '@dcloudio/uni-app'
	import { themeStyle } from '../../stores/theme'
	import { session } from '../../stores/session'
	import { formatWords } from '../../common/format'
	import {
		confirmImport,
		listCategories,
		uploadForPreview
	} from '../../common/creator-api'
	import type { ImportPreview } from '../../common/creator-api'
	import type { Category } from '../../common/types'

	const preview = ref<ImportPreview | null>(null)
	const parsing = ref(false)
	const importing = ref(false)
	const title = ref('')
	const authorName = ref('')
	const categoryId = ref('')
	const publish = ref(false)
	const categories = ref<Category[]>([])
	const rulesOpen = ref(true)

	const IMPORT_RULES = [
		'支持 .txt / .md 文件，单个不超过 20MB，编码自动识别（UTF-8、GBK 均可）',
		'微信里请先把文件发给「文件传输助手」，再点上方按钮从聊天文件中选择',
		'章节标题必须独占一行、不超过 60 字，例如：第一章 夜行、第12章、# 第一章',
		'支持序章、楔子、引子、前言、尾声、后记、番外等特殊章节',
		'标题行不要带句号、问号等句末标点，否则会被当成正文',
		'单章不足 200 字会自动并入相邻章节；超过 2 万字会拆成上/中/下',
		'全文没有章节标题时，会按约 3000 字自动分节',
		'同一文件只能导入一次，书名也不能与已有作品重名'
	]

	// 解析完成后收起规则，把空间留给书名与分类
	watch(preview, (value) => {
		if (value != null) {
			rulesOpen.value = false
		}
	})

	onLoad(() => {
		authorName.value = session.member == null ? '' : session.member.nickname
		listCategories()
			.then((list) => {
				categories.value = list
				if (list.length > 0) {
					categoryId.value = list[0].id
				}
			})
			.catch(() => {
			})
	})

	function pickFile() {
		if (parsing.value) {
			return
		}
		// #ifdef MP-WEIXIN
		uni.chooseMessageFile({
			count: 1,
			type: 'file',
			extension: ['txt', 'md', 'markdown'],
			success: (res: any) => {
				const file = res.tempFiles == null ? null : res.tempFiles[0]
				if (file != null) {
					doUpload(file.path, file.name)
				}
			}
		})
		// #endif
		// #ifdef H5
		const chooseFile = (uni as any).chooseFile
		if (typeof chooseFile !== 'function') {
			uni.showToast({ title: '当前环境不支持选择文件', icon: 'none' })
			return
		}
		chooseFile({
			count: 1,
			extension: ['.txt', '.md', '.markdown'],
			success: (res: any) => {
				const file = res.tempFiles == null ? null : res.tempFiles[0]
				if (file != null) {
					doUpload(file.path, file.name)
				}
			}
		})
		// #endif
	}

	function doUpload(filePath: string, fileName: string) {
		parsing.value = true
		uploadForPreview(filePath)
			.then((data) => {
				preview.value = data
				title.value = stripExtension(data.fileName.length > 0 ? data.fileName : fileName)
			})
			.catch(showError)
			.finally(() => {
				parsing.value = false
			})
	}

	function stripExtension(name: string): string {
		const dot = name.lastIndexOf('.')
		return dot > 0 ? name.substring(0, dot) : name
	}

	function confirm() {
		if (importing.value || preview.value == null) {
			return
		}
		if (title.value.trim().length === 0) {
			uni.showToast({ title: '请填写书名', icon: 'none' })
			return
		}
		if (categoryId.value.length === 0) {
			uni.showToast({ title: '请选择分类', icon: 'none' })
			return
		}
		importing.value = true
		confirmImport({
			fileKey: preview.value.fileKey,
			novelId: null,
			title: title.value.trim(),
			authorName: authorName.value.trim().length === 0 ? '佚名' : authorName.value.trim(),
			coverUrl: '',
			summary: '',
			categoryId: categoryId.value,
			tags: [],
			publish: publish.value
		}).then((result) => {
			uni.showToast({ title: '已导入 ' + result.chapterCount + ' 章', icon: 'success' })
			setTimeout(() => {
				uni.navigateBack()
			}, 500)
		}).catch(showError).finally(() => {
			importing.value = false
		})
	}

	function reset() {
		preview.value = null
		title.value = ''
		pickFile()
	}

	function showError(error: any) {
		uni.showToast({ title: error == null ? '导入失败' : error.message, icon: 'none' })
	}

	function back() {
		uni.navigateBack()
	}
</script>

<style>
	.cr-head {
		padding: 12px 0 14px;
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

	.pick-card {
		background-color: var(--gs-surface);
		border: 1px dashed rgba(var(--gs-accent-rgb), 0.5);
		border-radius: 16px;
		padding: 22px 16px;
		align-items: center;
		margin-bottom: 12px;
	}

	.pick-title {
		font-size: 14px;
		font-weight: 600;
		color: var(--gs-accent);
	}

	.pick-hint {
		font-size: 11px;
		color: var(--gs-muted);
		margin-top: 6px;
	}

	.rule-card {
		background-color: var(--gs-surface);
		border: 1px solid rgba(var(--gs-text-rgb), 0.07);
		border-radius: 16px;
		padding: 0 16px;
		margin-bottom: 12px;
	}

	.rule-head {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		height: 44px;
	}

	.rule-title {
		font-size: 13px;
		font-weight: 600;
		color: var(--gs-text);
	}

	.rule-toggle {
		font-size: 16px;
		color: var(--gs-muted);
	}

	.rule-body {
		padding-bottom: 14px;
	}

	.rule-row {
		flex-direction: row;
		align-items: flex-start;
		margin-bottom: 8px;
	}

	.rule-index {
		width: 16px;
		height: 16px;
		border-radius: 8px;
		font-size: 10px;
		line-height: 16px;
		text-align: center;
		color: var(--gs-accent);
		background-color: rgba(var(--gs-accent-rgb), 0.12);
		margin-top: 1px;
		margin-right: 8px;
		flex-shrink: 0;
	}

	.rule-text {
		flex: 1;
		font-size: 12px;
		line-height: 19px;
		color: var(--gs-sub);
	}

	.rule-example {
		margin-top: 4px;
		padding: 10px 12px;
		border-radius: 10px;
		background-color: var(--gs-bg);
		border: 1px dashed rgba(var(--gs-text-rgb), 0.14);
	}

	.rule-example-title {
		font-size: 11px;
		color: var(--gs-faint);
		margin-bottom: 4px;
	}

	.rule-example-line {
		font-size: 12px;
		line-height: 20px;
		color: var(--gs-sub);
	}

	.info-card,
	.form-card,
	.chapter-preview {
		background-color: var(--gs-surface);
		border: 1px solid rgba(var(--gs-text-rgb), 0.1);
		border-radius: 16px;
		padding: 16px;
		margin-bottom: 12px;
	}

	.info-row {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		padding: 6px 0;
	}

	.info-label {
		font-size: 12px;
		color: var(--gs-muted);
	}

	.info-value {
		font-size: 12.5px;
		color: var(--gs-text);
		max-width: 70%;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.warn-box {
		margin-top: 8px;
		padding-top: 8px;
		border-top: 1px solid rgba(var(--gs-text-rgb), 0.06);
	}

	.warn-text {
		font-size: 11px;
		color: #C08A4E;
		line-height: 18px;
	}

	.field {
		flex-direction: column;
		margin-bottom: 14px;
	}

	.label {
		font-size: 12px;
		color: var(--gs-sub);
		margin-bottom: 8px;
	}

	.input {
		height: 42px;
		border: 1px solid rgba(var(--gs-text-rgb), 0.16);
		border-radius: 10px;
		padding: 0 12px;
		font-size: 14px;
		color: var(--gs-text);
		background-color: var(--gs-bg);
	}

	.chip-row {
		flex-direction: row;
		flex-wrap: wrap;
	}

	.chip {
		height: 30px;
		padding: 0 14px;
		border-radius: 15px;
		border: 1px solid rgba(var(--gs-text-rgb), 0.14);
		background-color: var(--gs-bg);
		align-items: center;
		justify-content: center;
		margin: 0 8px 8px 0;
	}

	.chip-active {
		background-color: rgba(var(--gs-accent-rgb), 0.18);
		border-color: var(--gs-accent);
	}

	.chip-text {
		font-size: 12px;
		color: var(--gs-sub);
	}

	.chip-text-active {
		color: var(--gs-text);
		font-weight: 600;
	}

	.preview-title {
		font-size: 13px;
		font-weight: 600;
		color: var(--gs-text);
		margin-bottom: 8px;
	}

	.preview-row {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		padding: 6px 0;
	}

	.preview-name {
		font-size: 12.5px;
		color: var(--gs-sub);
		flex: 1;
		min-width: 0;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.preview-words {
		font-size: 11px;
		color: var(--gs-faint);
		margin-left: 10px;
	}

	.preview-more {
		font-size: 11px;
		color: var(--gs-faint);
		margin-top: 6px;
	}

	.save-bar {
		flex-direction: row;
		align-items: center;
		margin-top: 4px;
	}

	.foot-space {
		height: 24px;
	}
</style>
