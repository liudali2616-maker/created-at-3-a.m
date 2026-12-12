<template>
	<gs-shell title="小说管理" subtitle="书库内容与发布状态" active="novels">
		<view class="gs-page">
			<view class="gs-card">
				<view class="toolbar">
					<view class="search-box">
						<input class="gs-input search-input" v-model="keyword" placeholder="搜索书名、作者或简介" @confirm="search" />
						<view class="gs-btn gs-btn-primary gs-ml8" @click="search">
							<text class="btn-text-light">搜索</text>
						</view>
					</view>
					<view class="toolbar-right">
						<picker :range="categoryLabels" :value="categoryIndex" @change="onCategoryChange">
							<view class="filter-chip">
								<text class="filter-text">{{ categoryLabels[categoryIndex] }}</text>
							</view>
						</picker>
						<picker :range="statusLabels" :value="statusIndex" @change="onStatusChange">
							<view class="filter-chip">
								<text class="filter-text">{{ statusLabels[statusIndex] }}</text>
							</view>
						</picker>
						<view class="gs-btn gs-btn-gold" @click="createNovel">
							<text class="btn-text-dark">+ 新建小说</text>
						</view>
					</view>
				</view>

				<view class="table">
					<view class="gs-table-header">
						<text class="gs-th col-title">作品</text>
						<text class="gs-th col-author">作者</text>
						<text class="gs-th col-category">分类</text>
						<text class="gs-th col-num">章节</text>
						<text class="gs-th col-num">字数</text>
						<text class="gs-th col-status">状态</text>
						<text class="gs-th col-time">更新时间</text>
						<text class="gs-th col-actions">操作</text>
					</view>
					<view v-if="novels.length === 0" class="gs-empty">
						<text class="empty-symbol">◌</text>
						<text class="gs-empty-text">没有找到小说</text>
						<text class="empty-hint">试试调整筛选条件，或导入一本新小说</text>
					</view>
					<view v-for="novel in novels" :key="novel.id" class="gs-table-row">
						<view class="gs-td col-title">
							<view class="cover">
								<text class="cover-text">{{ novel.title.substring(0, 1) }}</text>
							</view>
							<view class="title-box">
								<text class="novel-title">{{ novel.title }}</text>
								<text class="novel-sub">{{ novel.latestChapterTitle == null ? '暂无章节' : novel.latestChapterTitle }}</text>
							</view>
						</view>
						<text class="gs-td col-author">{{ novel.authorName }}</text>
						<text class="gs-td col-category">{{ categoryName(novel.categoryId) }}</text>
						<text class="gs-td col-num">{{ novel.chapterCount }}</text>
						<text class="gs-td col-num">{{ formatNumber(novel.wordCount) }}</text>
						<view class="gs-td col-status">
							<text :class="statusClass(novel.status)">{{ statusText(novel.status) }}</text>
						</view>
						<text class="gs-td col-time">{{ formatDate(novel.updatedAt) }}</text>
						<view class="gs-td col-actions">
							<text class="row-link" @click="editNovel(novel.id)">编辑</text>
							<text class="row-link" @click="openChapters(novel.id)">章节</text>
							<text v-if="novel.status === 'PUBLISHED'" class="row-link" @click="offline(novel)">下线</text>
							<text v-else class="row-link" @click="publish(novel)">发布</text>
							<text v-if="novel.status === 'DRAFT'" class="row-link row-link-danger" @click="remove(novel)">删除</text>
						</view>
					</view>
				</view>

				<gs-pagination :page="page" :pages="pages" :total="total" @change="changePage"></gs-pagination>
			</view>
		</view>
	</gs-shell>
</template>

<script setup lang="ts">
	import { ref } from 'vue'
	import { onShow } from '@dcloudio/uni-app'
	import { requireLogin, request } from '../../common/api'
	import { formatDate, formatNumber, statusClass, statusText } from '../../common/format'
	import type { Category, Novel, PageResult } from '../../common/types'

	const novels = ref<Novel[]>([])
	const categories = ref<Category[]>([])
	const page = ref(1)
	const pages = ref(1)
	const total = ref(0)
	const size = 10
	const keyword = ref('')
	const categoryIndex = ref(0)
	const statusIndex = ref(0)
	const statusValues = ['', 'PUBLISHED', 'DRAFT', 'OFFLINE']
	const statusLabels = ['全部状态', '已发布', '草稿', '已下线']
	const categoryLabels = ref<string[]>(['全部分类'])

	onShow(() => {
		if (!requireLogin()) {
			return
		}
		loadCategories()
		load()
	})

	function loadCategories() {
		request<Category[]>('GET', '/admin/v1/categories').then((list) => {
			categories.value = list
			const labels: string[] = ['全部分类']
			list.forEach((item: Category) => {
				labels.push(item.name)
			})
			categoryLabels.value = labels
		}).catch(() => {
		})
	}

	function load() {
		let url = '/admin/v1/novels?page=' + page.value + '&size=' + size
		if (keyword.value.trim().length > 0) {
			url = url + '&keyword=' + encodeURIComponent(keyword.value.trim())
		}
		const status = statusValues[statusIndex.value]
		if (status.length > 0) {
			url = url + '&status=' + status
		}
		if (categoryIndex.value > 0) {
			const selected = categories.value[categoryIndex.value - 1]
			if (selected != null) {
				url = url + '&categoryId=' + selected.id
			}
		}
		request<PageResult<Novel>>('GET', url).then((result) => {
			novels.value = result.records
			pages.value = result.pages
			total.value = result.total
		}).catch((error: any) => {
			uni.showToast({ title: error.message, icon: 'none' })
		})
	}

	function search() {
		page.value = 1
		load()
	}

	function onCategoryChange(event: any) {
		categoryIndex.value = Number(event.detail.value)
		page.value = 1
		load()
	}

	function onStatusChange(event: any) {
		statusIndex.value = Number(event.detail.value)
		page.value = 1
		load()
	}

	function changePage(next: number) {
		page.value = next
		load()
	}

	function categoryName(categoryId: string): string {
		const found = categories.value.find((item: Category) => item.id === categoryId)
		return found == null ? '未分类' : found.name
	}

	function createNovel() {
		uni.redirectTo({ url: '/pages/novel-edit/novel-edit' })
	}

	function editNovel(id: string) {
		uni.redirectTo({ url: '/pages/novel-edit/novel-edit?id=' + id })
	}

	function openChapters(id: string) {
		uni.redirectTo({ url: '/pages/chapters/chapters?novelId=' + id })
	}

	function publish(novel: Novel) {
		uni.showModal({
			title: '发布小说',
			content: '发布后读者即可在书库中看到《' + novel.title + '》，确定发布吗？',
			success: (res: any) => {
				if (!res.confirm) {
					return
				}
				request<any>('POST', '/admin/v1/novels/' + novel.id + '/publish').then(() => {
					uni.showToast({ title: '已发布', icon: 'success' })
					load()
				}).catch((error: any) => {
					uni.showToast({ title: error.message, icon: 'none' })
				})
			}
		})
	}

	function offline(novel: Novel) {
		uni.showModal({
			title: '下线小说',
			content: '下线后读者将无法继续阅读《' + novel.title + '》，确定下线吗？',
			success: (res: any) => {
				if (!res.confirm) {
					return
				}
				request<any>('POST', '/admin/v1/novels/' + novel.id + '/offline').then(() => {
					uni.showToast({ title: '已下线', icon: 'success' })
					load()
				}).catch((error: any) => {
					uni.showToast({ title: error.message, icon: 'none' })
				})
			}
		})
	}

	function remove(novel: Novel) {
		uni.showModal({
			title: '删除草稿',
			content: '删除后不可恢复，确定删除《' + novel.title + '》吗？',
			success: (res: any) => {
				if (!res.confirm) {
					return
				}
				request<any>('DELETE', '/admin/v1/novels/' + novel.id).then(() => {
					uni.showToast({ title: '已删除', icon: 'success' })
					load()
				}).catch((error: any) => {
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

	.search-box {
		flex-direction: row;
		align-items: center;
		flex: 1;
		margin-right: 16px;
	}

	.search-input {
		width: 300px;
	}

	.toolbar-right {
		flex-direction: row;
		align-items: center;
	}

	.filter-chip {
		height: 34px;
		padding-left: 12px;
		padding-right: 12px;
		border-radius: 8px;
		border-width: 1px;
		border-style: solid;
		border-color: #ddd6c9;
		background-color: #ffffff;
		align-items: center;
		justify-content: center;
		flex-direction: row;
		margin-right: 10px;
	}

	.filter-text {
		font-size: 12px;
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

	.table {
		flex-direction: column;
	}

	.col-title {
		flex: 2.4;
	}

	.col-author {
		flex: 1;
	}

	.col-category {
		flex: 0.8;
	}

	.col-num {
		flex: 0.7;
	}

	.col-status {
		flex: 0.8;
	}

	.col-time {
		flex: 1.2;
	}

	.col-actions {
		flex: 1.6;
	}

	.cover {
		width: 38px;
		height: 50px;
		border-radius: 5px;
		background-color: #241f18;
		align-items: center;
		justify-content: center;
		margin-right: 10px;
	}

	.cover-text {
		font-size: 16px;
		color: #d8c39a;
		font-weight: 700;
	}

	.title-box {
		flex-direction: column;
		flex: 1;
	}

	.novel-title {
		font-size: 13px;
		font-weight: 600;
		color: #1d1b17;
	}

	.novel-sub {
		font-size: 11px;
		color: #a39b8e;
		margin-top: 4px;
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
</style>
