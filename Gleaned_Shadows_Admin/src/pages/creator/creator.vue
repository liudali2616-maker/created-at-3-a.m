<template>
	<view class="creator-page">
		<view class="creator-card">
			<view class="brand-mark">
				<text class="brand-mark-text gs-serif">拾</text>
			</view>
			<text class="creator-title gs-serif">{{ failed ? '无法进入创作中心' : '正在进入创作中心' }}</text>
			<text class="creator-desc">{{ message }}</text>
			<view v-if="failed" class="creator-btn" @click="backToLogin">
				<text class="creator-btn-text">返回登录</text>
			</view>
		</view>
	</view>
</template>

<script setup lang="ts">
	import { ref } from 'vue'
	import { onLoad } from '@dcloudio/uni-app'
	import { getAdmin, getToken, request, saveAuth } from '../../common/api'
	import type { LoginResult } from '../../common/types'

	const failed = ref(false)
	const message = ref('正在校验创作身份，请稍候…')

	onLoad((query: any) => {
		const ticket = query != null && typeof query.ticket === 'string' ? query.ticket : ''
		// 已有创作身份时直接进入，避免票据失效后无法回到作品列表
		const existing = getAdmin()
		if (getToken().length > 0 && existing != null && existing.role === 'CREATOR') {
			uni.reLaunch({ url: '/pages/novels/novels' })
			return
		}
		if (ticket.length === 0) {
			failed.value = true
			message.value = '缺少创作票据，请从小程序「我的 · 创作中心」重新进入。'
			return
		}
		request<LoginResult>('POST', '/admin/v1/auth/creator-login', { ticket: ticket })
			.then((result) => {
				saveAuth(result.token, result.admin)
				message.value = '已进入创作中心，正在打开作品列表…'
				uni.reLaunch({ url: '/pages/novels/novels' })
			})
			.catch((error: any) => {
				failed.value = true
				message.value = error == null || error.message == null
					? '创作入口已失效，请从小程序重新进入。'
					: error.message
			})
	})

	function backToLogin() {
		uni.reLaunch({ url: '/pages/login/login' })
	}
</script>

<style>
	.creator-page {
		height: 100vh;
		align-items: center;
		justify-content: center;
		background-color: var(--paper);
		padding: 24px;
		box-sizing: border-box;
	}

	.creator-card {
		width: 360px;
		max-width: 100%;
		padding: 34px 28px 30px;
		box-sizing: border-box;
		align-items: center;
		background-color: var(--paper-card);
		border: 1px solid var(--line);
		border-radius: var(--radius-lg);
		box-shadow: var(--shadow-sm);
	}

	.brand-mark {
		width: 46px;
		height: 46px;
		border-radius: 12px;
		background-color: var(--gold);
		align-items: center;
		justify-content: center;
	}

	.brand-mark-text {
		font-size: 20px;
		color: var(--accent-contrast);
		line-height: 1;
	}

	.creator-title {
		margin-top: 18px;
		font-size: 18px;
		font-weight: 600;
		color: var(--ink);
		letter-spacing: 0.02em;
	}

	.creator-desc {
		margin-top: 10px;
		font-size: 13px;
		line-height: 1.7;
		color: var(--muted);
		text-align: center;
	}

	.creator-btn {
		margin-top: 22px;
		height: 38px;
		padding-left: 22px;
		padding-right: 22px;
		border-radius: var(--radius-sm);
		background-color: var(--ink);
		align-items: center;
		justify-content: center;
		cursor: pointer;
	}

	.creator-btn-text {
		font-size: 13px;
		font-weight: 500;
		color: #ffffff;
	}
</style>
