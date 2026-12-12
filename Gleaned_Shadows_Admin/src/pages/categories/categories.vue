<template>
	<gs-shell title="分类管理" subtitle="书库分类与排序" active="categories">
		<view class="gs-page">
			<view class="gs-card">
				<view class="toolbar">
					<view class="toolbar-left">
						<text class="gs-title">全部分类</text>
						<text class="gs-subtitle">共 {{ categories.length }} 个分类</text>
					</view>
					<view class="gs-btn gs-btn-gold" @click="openAdd">
						<text class="btn-text-light">+ 新建分类</text>
					</view>
				</view>

				<view class="gs-table-header">
					<text class="gs-th name-col">分类名称</text>
					<text class="gs-th sort-col">排序</text>
					<text class="gs-th count-col">小说数</text>
					<text class="gs-th status-col">状态</text>
					<text class="gs-th action-col">操作</text>
				</view>
				<view v-if="categories.length === 0" class="gs-empty">
					<gs-icon name="folder" :size="30" color="#ccc5b8"></gs-icon>
					<text class="gs-empty-text">还没有分类</text>
					<text class="empty-hint">新建分类后即可在导入与编辑小说时选择</text>
				</view>
				<view v-for="category in categories" :key="category.id" class="gs-table-row">
					<text class="gs-td name-col category-name">{{ category.name }}</text>
					<text class="gs-td sort-col seq-text">{{ category.sort }}</text>
					<text class="gs-td count-col seq-text">{{ category.novelCount }}</text>
					<view class="gs-td status-col">
						<text :class="category.status === 1 ? 'gs-badge gs-badge-green' : 'gs-badge gs-badge-gray'">
							{{ category.status === 1 ? '启用' : '停用' }}
						</text>
					</view>
					<view class="gs-td action-col">
						<text class="row-link" @click="openEdit(category)">编辑</text>
						<text class="row-link" @click="toggleStatus(category)">{{ category.status === 1 ? '停用' : '启用' }}</text>
						<text class="row-link row-link-danger" @click="remove(category)">删除</text>
					</view>
				</view>
			</view>
		</view>

		<gs-modal :visible="modalVisible" :title="editingId == null ? '新建分类' : '编辑分类'" @close="closeModal">
			<view class="field">
				<text class="label">分类名称</text>
				<input class="gs-input" v-model="formName" maxlength="20" placeholder="例如：悬疑" />
			</view>
			<view class="field">
				<text class="label">排序（数字越小越靠前）</text>
				<input class="gs-input" v-model="formSort" type="number" placeholder="0" />
			</view>
			<view class="field">
				<text class="label">状态</text>
				<view class="status-row">
					<view :class="formStatus === 1 ? 'status-chip status-chip-on' : 'status-chip'" @click="formStatus = 1">
						<text :class="formStatus === 1 ? 'status-chip-text status-chip-text-on' : 'status-chip-text'">启用</text>
					</view>
					<view :class="formStatus === 0 ? 'status-chip status-chip-on' : 'status-chip'" @click="formStatus = 0">
						<text :class="formStatus === 0 ? 'status-chip-text status-chip-text-on' : 'status-chip-text'">停用</text>
					</view>
				</view>
			</view>
			<view v-if="errorText.length > 0" class="error-box">
				<text class="error-text">{{ errorText }}</text>
			</view>
			<view class="modal-actions">
				<view class="gs-btn" @click="closeModal">
					<text class="btn-text">取消</text>
				</view>
				<view :class="saving ? 'gs-btn gs-btn-primary gs-ml8 btn-disabled' : 'gs-btn gs-btn-primary gs-ml8'" @click="save">
					<text class="btn-text-light">{{ saving ? '保存中…' : '保存' }}</text>
				</view>
			</view>
		</gs-modal>
	</gs-shell>
</template>

<script setup lang="ts">
	import { ref } from 'vue'
	import { onShow } from '@dcloudio/uni-app'
	import gsIcon from '../../components/gs-icon/gs-icon.vue'
	import { requireLogin, request } from '../../common/api'
	import type { Category } from '../../common/types'

	const categories = ref<Category[]>([])
	const modalVisible = ref(false)
	const editingId = ref<number | null>(null)
	const formName = ref('')
	const formSort = ref('0')
	const formStatus = ref(1)
	const saving = ref(false)
	const errorText = ref('')

	onShow(() => {
		if (!requireLogin()) {
			return
		}
		load()
	})

	function load() {
		request<Category[]>('GET', '/admin/v1/categories').then((data) => {
			categories.value = data
		}).catch((error: any) => {
			uni.showToast({ title: error.message, icon: 'none' })
		})
	}

	function openAdd() {
		editingId.value = null
		formName.value = ''
		formSort.value = '0'
		formStatus.value = 1
		errorText.value = ''
		modalVisible.value = true
	}

	function openEdit(category: Category) {
		editingId.value = category.id
		formName.value = category.name
		formSort.value = category.sort.toString()
		formStatus.value = category.status
		errorText.value = ''
		modalVisible.value = true
	}

	function closeModal() {
		modalVisible.value = false
	}

	function save() {
		if (saving.value) {
			return
		}
		errorText.value = ''
		if (formName.value.trim().length === 0) {
			errorText.value = '请填写分类名称'
			return
		}
		const sortValue = parseInt(formSort.value)
		const body = {
			name: formName.value.trim(),
			sort: isNaN(sortValue) ? 0 : sortValue,
			status: formStatus.value
		}
		saving.value = true
		const editing = editingId.value
		const promise = editing == null
			? request<Category>('POST', '/admin/v1/categories', body)
			: request<Category>('PUT', '/admin/v1/categories/' + editing, body)
		promise.then(() => {
			uni.showToast({ title: '已保存', icon: 'success' })
			modalVisible.value = false
			load()
		}).catch((error: any) => {
			errorText.value = error.message
		}).finally(() => {
			saving.value = false
		})
	}

	function toggleStatus(category: Category) {
		const next = category.status === 1 ? 0 : 1
		request<Category>('POST', '/admin/v1/categories/' + category.id + '/status', {
			status: next
		}).then(() => {
			load()
		}).catch((error: any) => {
			uni.showToast({ title: error.message, icon: 'none' })
		})
	}

	function remove(category: Category) {
		uni.showModal({
			title: '删除分类',
			content: '确定删除分类「' + category.name + '」吗？分类下有小说时无法删除。',
			success: (res: any) => {
				if (!res.confirm) {
					return
				}
				request<any>('DELETE', '/admin/v1/categories/' + category.id)
					.then(() => {
						uni.showToast({ title: '已删除', icon: 'success' })
						load()
					})
					.catch((error: any) => {
						uni.showToast({ title: error.message, icon: 'none' })
					})
			}
		})
	}
</script>

<style>
	.toolbar {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		margin-bottom: 18px;
	}

	.toolbar-left {
		flex-direction: row;
		align-items: baseline;
	}

	.gs-subtitle {
		margin-left: 10px;
	}

	.name-col {
		flex: 1.4;
	}

	.sort-col {
		width: 100px;
	}

	.count-col {
		width: 100px;
	}

	.status-col {
		width: 110px;
	}

	.action-col {
		width: 200px;
	}

	.category-name {
		font-size: 13px;
		font-weight: 600;
		color: #1d1b17;
	}

	.seq-text {
		font-size: 12px;
		color: #6f685d;
	}

	.row-link {
		font-size: 13px;
		color: var(--gold-deep);
		letter-spacing: 0.03em;
		margin-right: 16px;
	}

	.row-link-danger {
		color: var(--danger);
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
		font-family: var(--font-mono);
		font-size: 9px;
		letter-spacing: 1.4px;
		text-transform: uppercase;
		color: var(--muted);
		margin-bottom: 8px;
	}

	.status-row {
		flex-direction: row;
	}

	.status-chip {
		height: 34px;
		padding-left: 18px;
		padding-right: 18px;
		border-radius: 3px;
		border-width: 1px;
		border-style: solid;
		border-color: var(--line-strong);
		background-color: transparent;
		align-items: center;
		justify-content: center;
		flex-direction: row;
		margin-right: 10px;
	}

	.status-chip-on {
		background-color: var(--ink);
		border-color: var(--gold);
	}

	.status-chip-text {
		font-size: 13px;
		color: #6f685d;
	}

	.status-chip-text-on {
		color: var(--gold-soft);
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
