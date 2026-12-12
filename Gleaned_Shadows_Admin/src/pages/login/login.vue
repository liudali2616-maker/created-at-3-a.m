<template>
	<view class="login-page">
		<view class="hero">
			<view class="hero-glow"></view>
			<view class="hero-content">
				<text class="hero-brand">页间拾影</text>
				<text class="hero-en">GLEANED SHADOWS</text>
				<view class="hero-line"></view>
				<text class="hero-quote">「每个故事，都值得被认真读完。」</text>
				<text class="hero-desc">内容管理后台 · 小说导入 · 章节编排 · 发布管理</text>
			</view>
			<text class="hero-footer">Gleaned Shadows Studio · Phase 1</text>
		</view>
		<view class="form-side">
			<view class="login-card">
				<text class="login-title">管理员登录</text>
				<text class="login-sub">使用部署时创建的账号进入管理后台</text>
				<view class="field">
					<text class="label">账号</text>
					<input class="input" v-model="username" placeholder="请输入管理员账号" />
				</view>
				<view class="field">
					<text class="label">密码</text>
					<input class="input" v-model="password" :password="true" placeholder="请输入密码" @confirm="submit" />
				</view>
				<view v-if="errorText.length > 0" class="error-box">
					<text class="error-text">{{ errorText }}</text>
				</view>
				<view :class="loading ? 'login-btn login-btn-loading' : 'login-btn'" @click="submit">
					<text class="login-btn-text">{{ loading ? '正在登录…' : '进入后台' }}</text>
				</view>
				<text class="login-hint">初始账号由 V3 迁移脚本创建，首次登录后请及时修改密码。</text>
			</view>
			<text class="copyright">© 2026 页间拾影 · 内容管理后台</text>
		</view>
	</view>
</template>

<script setup lang="ts">
	import { ref } from 'vue'
	import { onLoad } from '@dcloudio/uni-app'
	import { request, saveAuth, getToken } from '../../common/api'
	import type { LoginResult } from '../../common/types'

	const username = ref('')
	const password = ref('')
	const loading = ref(false)
	const errorText = ref('')

	onLoad(() => {
		if (getToken().length > 0) {
			uni.redirectTo({ url: '/pages/index/index' })
		}
	})

	function submit() {
		if (loading.value) {
			return
		}
		errorText.value = ''
		if (username.value.trim().length === 0) {
			errorText.value = '请输入管理员账号'
			return
		}
		if (password.value.length === 0) {
			errorText.value = '请输入密码'
			return
		}
		loading.value = true
		request<LoginResult>('POST', '/admin/v1/auth/login', {
			username: username.value.trim(),
			password: password.value
		}).then((result) => {
			saveAuth(result.token, result.admin)
			uni.redirectTo({ url: '/pages/index/index' })
		}).catch((error: any) => {
			errorText.value = error.message == null ? '登录失败，请稍后重试' : error.message
		}).finally(() => {
			loading.value = false
		})
	}
</script>

<style>
	.login-page {
		flex-direction: row;
		height: 100vh;
		background-color: #f5f3ee;
	}

	.hero {
		width: 46%;
		height: 100vh;
		background-image: linear-gradient(160deg, #15130f 0%, #241f18 55%, #3a3025 100%);
		padding: 56px;
		flex-direction: column;
		justify-content: space-between;
	}

	.hero-glow {
		position: absolute;
		width: 320px;
		height: 320px;
		border-radius: 160px;
		background-color: rgba(200, 169, 110, 0.12);
		top: 18%;
		right: -80px;
	}

	.hero-content {
		flex-direction: column;
		margin-top: 12%;
	}

	.hero-brand {
		font-size: 44px;
		font-weight: 700;
		color: #f2e9d8;
		letter-spacing: 6px;
	}

	.hero-en {
		font-size: 12px;
		color: #8a7f6c;
		letter-spacing: 5px;
		margin-top: 12px;
	}

	.hero-line {
		width: 56px;
		height: 2px;
		background-color: #c8a96e;
		margin-top: 36px;
		margin-bottom: 36px;
	}

	.hero-quote {
		font-size: 20px;
		color: #e6dcc9;
		line-height: 34px;
	}

	.hero-desc {
		font-size: 13px;
		color: #8a7f6c;
		margin-top: 20px;
		letter-spacing: 1px;
	}

	.hero-footer {
		font-size: 11px;
		color: #6f6656;
		letter-spacing: 2px;
	}

	.form-side {
		flex: 1;
		height: 100vh;
		align-items: center;
		justify-content: center;
		flex-direction: column;
	}

	.login-card {
		width: 400px;
		max-width: 82%;
		background-color: #ffffff;
		border-radius: 16px;
		border-width: 1px;
		border-style: solid;
		border-color: #e7e2d8;
		padding: 36px;
		flex-direction: column;
	}

	.login-title {
		font-size: 26px;
		font-weight: 700;
		color: #1d1b17;
	}

	.login-sub {
		font-size: 13px;
		color: #978f82;
		margin-top: 10px;
		margin-bottom: 28px;
	}

	.field {
		flex-direction: column;
		margin-bottom: 18px;
	}

	.label {
		font-size: 12px;
		color: #6f685d;
		margin-bottom: 8px;
	}

	.input {
		height: 44px;
		border-radius: 9px;
		border-width: 1px;
		border-style: solid;
		border-color: #ddd6c9;
		background-color: #fdfcf9;
		padding-left: 14px;
		padding-right: 14px;
		font-size: 14px;
		color: #26221c;
	}

	.error-box {
		background-color: #f8e7e3;
		border-radius: 8px;
		padding: 10px 12px;
		margin-bottom: 16px;
	}

	.error-text {
		font-size: 12px;
		color: #a5463a;
	}

	.login-btn {
		height: 46px;
		border-radius: 9px;
		background-color: #1d1b17;
		align-items: center;
		justify-content: center;
		flex-direction: row;
		margin-top: 6px;
	}

	.login-btn-loading {
		opacity: 0.7;
	}

	.login-btn-text {
		font-size: 15px;
		color: #f7f1e3;
		letter-spacing: 2px;
	}

	.login-hint {
		font-size: 11px;
		color: #a39b8e;
		margin-top: 20px;
		line-height: 18px;
	}

	.copyright {
		font-size: 11px;
		color: #b3ab9d;
		margin-top: 24px;
	}
</style>
