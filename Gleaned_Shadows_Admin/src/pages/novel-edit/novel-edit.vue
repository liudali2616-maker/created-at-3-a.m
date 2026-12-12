<template>
	<gs-shell :title="isEdit ? '编辑小说' : '新建小说'" subtitle="作品元信息" active="novels">
		<view class="gs-page">
			<view class="back-row" @click="back">
				<text class="back-text">← 返回小说列表</text>
			</view>
			<view class="gs-card form-card">
				<view class="form-head">
					<view class="form-title-box">
						<text class="form-title">{{ isEdit ? '编辑作品信息' : '创建一本新小说' }}</text>
						<text class="form-sub">书名与作者会展示在读者端，请认真填写</text>
					</view>
					<view v-if="isEdit" class="head-actions">
						<text :class="statusClass(status)">{{ statusText(status) }}</text>
					</view>
				</view>

				<view class="form-grid">
					<view class="field">
						<text class="label">书名 <text class="required">*</text></text>
						<input class="gs-input" v-model="title" placeholder="例如：凌晨三点" maxlength="80" />
					</view>
					<view class="field">
						<text class="label">作者 <text class="required">*</text></text>
						<input class="gs-input" v-model="authorName" placeholder="作者笔名" maxlength="40" />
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
					<input class="gs-input" v-model="coverUrl" placeholder="https://…（一期可留空，使用默认封面）" />
				</view>

				<view class="field">
					<text class="label">简介</text>
					<textarea class="gs-textarea" v-model="summary" placeholder="用一段话介绍这个故事（不超过 1200 字）" maxlength="1200" />
					<text class="counter">{{ summary.length }} / 1200</text>
				</view>

				<view v-if="errorText.length > 0" class="error-box">
					<text class="error-text">{{ errorText }}</text>
				</view>

				<view class="form-footer">
					<view class="gs-btn" @click="back">
						<text class="btn-text">取消</text>
					</view>
					<view :class="saving ? 'gs-btn gs-btn-primary gs-ml8 saving' : 'gs-btn gs-btn-primary gs-ml8'" @click="save">
						<text class="btn-text-light">{{ saving ? '保存中…' : '保存' }}</text>
					</view>
					<view v-if="isEdit" class="gs-btn gs-ml8" @click="openChapters">
						<text class="btn-text">章节管理</text>
					</view>
				</view>
			</view>
		</view>
	</gs-shell>
</template>

<script setup lang="ts">
	import { ref } from 'vue'
	import { onLoad } from '@dcloudio/uni-app'
	import { requireLogin, request } from '../../common/api'
	import { statusClass, statusText } from '../../common/format'
	import type { Category, Novel } from '../../common/types'

	const novelId = ref<string | null>(null)
	const isEdit = ref(false)
	const title = ref('')
	const authorName = ref('')
	const coverUrl = ref('')
	const summary = ref('')
	const tagsText = ref('')
	const status = ref('DRAFT')
	const categories = ref<Category[]>([])
	const categoryLabels = ref<string[]>(['加载中…'])
	const categoryIndex = ref(0)
	const selectedCategoryId = ref<string | null>(null)
	const saving = ref(false)
	const errorText = ref('')

	onLoad((options: any) => {
		if (!requireLogin()) {
			return
		}
		if (options != null && options.id != null) {
			novelId.value = String(options.id)
			isEdit.value = true
		}
		loadCategories()
		if (isEdit.value && novelId.value != null) {
			loadNovel(novelId.value)
		}
	})

	function loadCategories() {
		request<Category[]>('GET', '/admin/v1/categories').then((list) => {
			categories.value = list
			const labels: string[] = []
			list.forEach((item: Category) => {
				labels.push(item.name)
			})
			categoryLabels.value = labels.length === 0 ? ['暂无分类'] : labels
			applyCategoryIndex()
		}).catch((error: any) => {
			errorText.value = error.message
		})
	}

	function loadNovel(id: string) {
		request<Novel>('GET', '/admin/v1/novels/' + id).then((novel) => {
			title.value = novel.title
			authorName.value = novel.authorName
			coverUrl.value = novel.coverUrl
			summary.value = novel.summary
			tagsText.value = novel.tags.join(', ')
			status.value = novel.status
			selectedCategoryId.value = novel.categoryId
			applyCategoryIndex()
		}).catch((error: any) => {
			uni.showToast({ title: error.message, icon: 'none' })
		})
	}

	function applyCategoryIndex() {
		if (categories.value.length === 0) {
			return
		}
		const current = categories.value.findIndex((item: Category) => item.id === selectedCategoryId.value)
		categoryIndex.value = current < 0 ? 0 : current
	}

	function onCategoryChange(event: any) {
		categoryIndex.value = Number(event.detail.value)
	}

	function save() {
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
		if (tags.length > 5) {
			errorText.value = '标签最多 5 个'
			return
		}
		const category = categories.value[categoryIndex.value]
		const body = {
			title: title.value.trim(),
			authorName: authorName.value.trim(),
			coverUrl: coverUrl.value.trim(),
			summary: summary.value.trim(),
			categoryId: category.id,
			tags: tags
		}
		saving.value = true
		const method = isEdit.value ? 'PUT' : 'POST'
		const path = isEdit.value ? '/admin/v1/novels/' + novelId.value : '/admin/v1/novels'
		request<Novel>(method, path, body).then(() => {
			uni.showToast({ title: '已保存', icon: 'success' })
			uni.redirectTo({ url: '/pages/novels/novels' })
		}).catch((error: any) => {
			errorText.value = error.message
		}).finally(() => {
			saving.value = false
		})
	}

	function openChapters() {
		uni.redirectTo({ url: '/pages/chapters/chapters?novelId=' + novelId.value })
	}

	function back() {
		uni.redirectTo({ url: '/pages/novels/novels' })
	}
</script>

<style>
	.back-row {
		margin-bottom: 14px;
		padding: 4px;
		flex-direction: row;
	}

	.back-text {
		font-size: 13px;
		color: #8a6420;
	}

	.form-card {
		padding: 28px;
	}

	.form-head {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		margin-bottom: 24px;
	}

	.form-title-box {
		flex-direction: column;
	}

	.form-title {
		font-size: 19px;
		font-weight: 700;
		color: #1d1b17;
	}

	.form-sub {
		font-size: 12px;
		color: #a39b8e;
		margin-top: 6px;
	}

	.head-actions {
		flex-direction: row;
		align-items: center;
	}

	.form-grid {
		flex-direction: row;
	}

	.field {
		flex: 1;
		flex-direction: column;
		margin-bottom: 18px;
		margin-right: 16px;
	}

	.label {
		font-size: 12px;
		color: #6f685d;
		margin-bottom: 8px;
	}

	.required {
		color: #a5463a;
	}

	.picker-input {
		height: 38px;
		border-width: 1px;
		border-style: solid;
		border-color: #ddd6c9;
		border-radius: 8px;
		background-color: #ffffff;
		padding-left: 12px;
		padding-right: 12px;
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
	}

	.picker-text {
		font-size: 14px;
		color: #26221c;
	}

	.picker-arrow {
		font-size: 12px;
		color: #a39b8e;
	}

	.counter {
		font-size: 11px;
		color: #b3ab9d;
		text-align: right;
		margin-top: 6px;
	}

	.error-box {
		background-color: #f8e7e3;
		border-radius: 8px;
		padding: 10px 12px;
		margin-top: 4px;
	}

	.error-text {
		font-size: 12px;
		color: #a5463a;
	}

	.form-footer {
		flex-direction: row;
		justify-content: flex-end;
		margin-top: 10px;
	}

	.btn-text {
		font-size: 13px;
		color: #4a443b;
	}

	.btn-text-light {
		font-size: 13px;
		color: #f7f1e3;
	}

	.saving {
		opacity: 0.7;
	}
</style>
