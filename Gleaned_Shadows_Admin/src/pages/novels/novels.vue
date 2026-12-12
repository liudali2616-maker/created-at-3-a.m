<template>
	<gs-shell title="小说管理" subtitle="书库内容与发布状态" active="novels">
		<view class="gs-page" @click="closeMenus">
			<view class="gs-card">
				<view class="toolbar">
					<view class="search-box">
						<view class="search-input-wrap">
							<gs-icon name="search" :size="15" color="#9a948a"></gs-icon>
							<input class="search-raw-input" v-model="keyword" placeholder="搜索书名、作者或简介" @confirm="search" />
						</view>
						<view class="gs-btn gs-btn-primary gs-ml8" @click="search">
							<text class="btn-text-light">搜索</text>
						</view>
					</view>

					<view class="toolbar-right">
						<view class="dropdown-wrap" @click.stop="toggleMenu('category')">
							<view class="filter-chip">
								<text class="filter-text">{{ categoryLabels[categoryIndex] }}</text>
								<gs-icon name="chevron-down" :size="14" color="#7b766d"></gs-icon>
							</view>
							<view v-if="openMenu === 'category'" class="dropdown-menu">
								<view
									v-for="(label, idx) in categoryLabels"
									:key="label"
									:class="idx === categoryIndex ? 'dropdown-item dropdown-item-active' : 'dropdown-item'"
									@click.stop="selectCategory(idx)"
								>
									<text class="dropdown-item-text">{{ label }}</text>
								</view>
							</view>
						</view>

						<view class="dropdown-wrap" @click.stop="toggleMenu('status')">
							<view class="filter-chip">
								<text class="filter-text">{{ statusLabels[statusIndex] }}</text>
								<gs-icon name="chevron-down" :size="14" color="#7b766d"></gs-icon>
							</view>
							<view v-if="openMenu === 'status'" class="dropdown-menu">
								<view
									v-for="(label, idx) in statusLabels"
									:key="label"
									:class="idx === statusIndex ? 'dropdown-item dropdown-item-active' : 'dropdown-item'"
									@click.stop="selectStatus(idx)"
								>
									<text class="dropdown-item-text">{{ label }}</text>
								</view>
							</view>
						</view>

						<view class="gs-btn gs-btn-gold" @click="createNovel">
							<gs-icon name="plus" :size="15" color="#ffffff"></gs-icon>
							<text class="btn-text-light gs-ml6">新建小说</text>
						</view>
					</view>
				</view>

				<view class="table scroll-x">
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
						<gs-icon name="book" :size="32" color="#ccc5b8"></gs-icon>
						<text class="gs-empty-text">没有找到匹配的小说</text>
						<text class="empty-hint">调整筛选条件，或点击右上角新建与导入</text>
					</view>
					<view v-for="novel in novels" :key="novel.id" class="gs-table-row">
						<view class="gs-td col-title">
							<view class="cover">
								<image v-if="novel.coverUrl && novel.coverUrl.length > 0" class="cover-img" :src="novel.coverUrl" mode="aspectFill"></image>
								<text v-else class="cover-text gs-serif">{{ novel.title.substring(0, 1) }}</text>
							</view>
							<view class="title-box">
								<text class="novel-title">{{ novel.title }}</text>
								<text class="novel-sub">{{ novel.latestChapterTitle == null ? '暂无章节' : novel.latestChapterTitle }}</text>
							</view>
						</view>
						<text class="gs-td col-author">{{ novel.authorName }}</text>
						<text class="gs-td col-category">{{ categoryName(novel.categoryId) }}</text>
						<text class="gs-td col-num gs-num">{{ novel.chapterCount }}</text>
						<text class="gs-td col-num gs-num">{{ formatNumber(novel.wordCount) }}</text>
						<view class="gs-td col-status">
							<text :class="statusClass(novel.status)">{{ statusText(novel.status) }}</text>
						</view>
						<text class="gs-td col-time gs-num">{{ formatDate(novel.updatedAt) }}</text>
						<view class="gs-td col-actions">
							<text class="row-link" @click="editNovel(novel.id)">编辑</text>
							<text class="row-link" @click="openChapters(novel.id)">章节</text>
							<text v-if="novel.status === 'PUBLISHED'" class="row-link" @click="offline(novel)">下线</text>
							<text v-else class="row-link" @click="publish(novel)">发布</text>
							<text v-if="novel.status !== 'PUBLISHED'" class="row-link row-link-danger" @click="remove(novel)">删除</text>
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
	import gsIcon from '../../components/gs-icon/gs-icon.vue'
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
	const openMenu = ref('')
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

	function toggleMenu(name: string) {
		openMenu.value = openMenu.value === name ? '' : name
	}

	function closeMenus() {
		openMenu.value = ''
	}

	function selectCategory(idx: number) {
		categoryIndex.value = idx
		openMenu.value = ''
		page.value = 1
		load()
	}

	function selectStatus(idx: number) {
		statusIndex.value = idx
		openMenu.value = ''
		page.value = 1
		load()
	}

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
			title: '删除作品',
			content: '删除后不可恢复，章节会一并清除。确定删除《' + novel.title + '》吗？',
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
		gap: 12px;
	}

	.search-box {
		flex-direction: row;
		align-items: center;
		flex: 1;
	}

	.search-input-wrap {
		width: 300px;
		height: 36px;
		padding-left: 12px;
		padding-right: 12px;
		border: 1px solid var(--line-strong);
		border-radius: var(--radius-sm);
		background-color: var(--paper-card);
		flex-direction: row;
		align-items: center;
		gap: 8px;
	}

	.search-raw-input {
		flex: 1;
		height: 34px;
		font-size: 13.5px;
		color: var(--ink);
	}

	.toolbar-right {
		flex-direction: row;
		align-items: center;
		gap: 10px;
	}

	.dropdown-wrap {
		position: relative;
	}

	.filter-chip {
		height: 36px;
		padding-left: 12px;
		padding-right: 10px;
		border-radius: var(--radius-sm);
		border: 1px solid var(--line-strong);
		background-color: var(--paper-card);
		align-items: center;
		justify-content: center;
		flex-direction: row;
		gap: 8px;
		cursor: pointer;
		transition: border-color 0.15s ease, background-color 0.15s ease;
	}

	.filter-chip:hover {
		border-color: var(--gold);
		background-color: var(--hover-bg);
	}

	.filter-text {
		font-size: 13px;
		color: var(--ink-soft);
	}

	.dropdown-menu {
		position: absolute;
		top: 42px;
		right: 0;
		min-width: 148px;
		padding: 6px;
		border-radius: 10px;
		background-color: var(--paper-card);
		border: 1px solid var(--line);
		box-shadow: var(--shadow-md);
		z-index: 40;
	}

	.dropdown-item {
		padding: 8px 10px;
		border-radius: 6px;
		cursor: pointer;
	}

	.dropdown-item:hover {
		background-color: var(--hover-bg);
	}

	.dropdown-item-active {
		background-color: var(--gold-soft);
	}

	.dropdown-item-text {
		font-size: 13px;
		color: var(--ink);
	}

	.btn-text-light {
		font-size: 13px;
		font-weight: 500;
		color: #ffffff;
	}

	.gs-ml6 {
		margin-left: 6px;
	}

	.table {
		flex-direction: column;
	}

	.col-title { flex: 2.5; min-width: 0; }
	.col-author { flex: 1; }
	.col-category { flex: 0.8; }
	.col-num { flex: 0.7; }
	.col-status { flex: 0.85; }
	.col-time { flex: 1.25; }
	.col-actions { flex: 1.6; }

	.cover {
		width: 36px;
		height: 48px;
		border-radius: 5px;
		overflow: hidden;
		background: linear-gradient(145deg, #2b2722, #181613);
		align-items: center;
		justify-content: center;
		margin-right: 12px;
		flex-shrink: 0;
		box-shadow: 0 2px 6px rgba(24, 23, 21, 0.14);
	}

	.cover-img {
		width: 100%;
		height: 100%;
	}

	.cover-text {
		font-size: 15px;
		color: #e7d4b3;
		font-weight: 600;
	}

	.title-box {
		flex-direction: column;
		flex: 1;
		min-width: 0;
	}

	.novel-title {
		font-size: 13.5px;
		font-weight: 600;
		color: var(--ink);
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.novel-sub {
		font-size: 12px;
		color: var(--faint);
		margin-top: 3px;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.row-link {
		font-size: 12.5px;
		font-weight: 500;
		color: var(--gold-deep);
		margin-right: 12px;
		cursor: pointer;
	}

	.row-link:hover {
		color: var(--ink);
	}

	.row-link-danger {
		color: var(--danger);
	}

	.row-link-danger:hover {
		opacity: 0.8;
	}

	.empty-hint {
		font-size: 12.5px;
		color: var(--faint);
		margin-top: 4px;
	}
</style>
