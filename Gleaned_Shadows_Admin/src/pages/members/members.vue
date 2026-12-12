<template>
	<gs-shell title="成员列表" subtitle="微信登录用户（一期只读）" active="members">
		<view class="gs-page">
			<view class="gs-card">
				<view class="toolbar">
					<view class="search-box">
						<input class="gs-input search-input" v-model="keyword" placeholder="搜索昵称或 OpenID" @confirm="search" />
						<view class="gs-btn gs-btn-primary gs-ml8" @click="search">
							<text class="btn-text-light">搜索</text>
						</view>
					</view>
					<text class="gs-muted">共 {{ total }} 位成员</text>
				</view>

				<view class="gs-table-header">
					<text class="gs-th user-col">成员</text>
					<text class="gs-th status-col">状态</text>
					<text class="gs-th time-col">最近登录</text>
					<text class="gs-th time-col">注册时间</text>
				</view>
				<view v-if="members.length === 0" class="gs-empty">
					<gs-icon name="users" :size="30" color="#ccc5b8"></gs-icon>
					<text class="gs-empty-text">还没有成员</text>
					<text class="empty-hint">读者通过微信登录后会自动出现在这里</text>
				</view>
				<view v-for="member in members" :key="member.id" class="gs-table-row">
					<view class="gs-td user-col">
						<image v-if="member.avatarUrl.length > 0" class="avatar" :src="member.avatarUrl" mode="aspectFill"></image>
						<view v-else class="avatar avatar-fallback">
							<text class="avatar-text">{{ member.nickname.length === 0 ? '读' : member.nickname.substring(0, 1) }}</text>
						</view>
						<view class="user-info">
							<text class="user-name">{{ member.nickname.length === 0 ? '未设置昵称' : member.nickname }}</text>
							<text class="user-id">ID {{ member.id }}</text>
						</view>
					</view>
					<view class="gs-td status-col">
						<text :class="member.status === 1 ? 'gs-badge gs-badge-green' : 'gs-badge gs-badge-red'">
							{{ member.status === 1 ? '正常' : '禁用' }}
						</text>
					</view>
					<text class="gs-td time-col muted-text">{{ formatDate(member.lastLoginAt) }}</text>
					<text class="gs-td time-col muted-text">{{ formatDate(member.createdAt) }}</text>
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
	import { formatDate } from '../../common/format'
	import type { Member, PageResult } from '../../common/types'

	const members = ref<Member[]>([])
	const keyword = ref('')
	const page = ref(1)
	const pages = ref(1)
	const total = ref(0)
	const size = 10

	onShow(() => {
		if (!requireLogin()) {
			return
		}
		load()
	})

	function load() {
		let url = '/admin/v1/members?page=' + page.value + '&size=' + size
		if (keyword.value.trim().length > 0) {
			url = url + '&keyword=' + encodeURIComponent(keyword.value.trim())
		}
		request<PageResult<Member>>('GET', url).then((result) => {
			members.value = result.records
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
	}

	.search-input {
		width: 300px;
	}

	.gs-muted {
		font-size: 12px;
		color: #8f887b;
	}

	.user-col {
		flex: 1.4;
	}

	.status-col {
		width: 110px;
	}

	.time-col {
		width: 170px;
	}

	.avatar {
		width: 36px;
		height: 36px;
		border-radius: 18px;
		margin-right: 10px;
	}

	.avatar-fallback {
		background-color: #f0e8d8;
		align-items: center;
		justify-content: center;
	}

	.avatar-text {
		font-size: 14px;
		color: #8a6420;
	}

	.user-info {
		flex-direction: column;
	}

	.user-name {
		font-size: 13px;
		color: #1d1b17;
	}

	.user-id {
		font-size: 11px;
		color: #a39b8e;
		margin-top: 3px;
	}

	.muted-text {
		font-size: 12px;
		color: #8f887b;
	}

	.btn-text-light {
		font-size: 13px;
		color: #f7f1e3;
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
