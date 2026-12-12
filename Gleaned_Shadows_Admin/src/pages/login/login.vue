<template>
	<view class="login-page">
		<view class="hero">
			<view class="hero-glow"></view>
			<view class="hero-top">
				<view class="hero-mark">
					<text class="hero-mark-text gs-serif">拾</text>
				</view>
				<text class="hero-name gs-serif">页间拾影</text>
			</view>
			<view class="hero-content">
				<text class="hero-quote gs-serif">每个故事，都值得被认真读完。</text>
				<text class="hero-desc">集中管理书库内容、自动分章导入与章节编排，让阅读体验保持克制与专注。</text>
			</view>
			<text class="hero-footer">Gleaned Shadows · 内容管理台</text>
		</view>

		<view class="form-side">
			<view class="login-card">
				<text class="login-title">管理员登录</text>
				<text class="login-sub">请输入管理员账号与密码以继续</text>

				<view class="field">
					<text class="label">账号</text>
					<input class="gs-input login-input" v-model="username" placeholder="请输入管理员账号" />
				</view>
				<view class="field">
					<text class="label">密码</text>
					<input class="gs-input login-input" v-model="password" :password="true" placeholder="请输入密码" @confirm="submit" />
				</view>

				<view v-if="errorText.length > 0" class="error-box">
					<text class="error-text">{{ errorText }}</text>
				</view>

				<view :class="loading ? 'login-btn login-btn-loading' : 'login-btn'" @click="submit">
					<text class="login-btn-text">{{ loading ? '正在登录…' : '进入管理台' }}</text>
				</view>
				<text class="login-hint">初始账号由数据库迁移脚本创建，首次登录后建议及时修改密码。</text>
			</view>
			<text class="copyright">© 2026 页间拾影</text>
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
		--autofill-bg: #ffffff;
		flex-direction: row;
		height: 100vh;
		overflow: hidden;
		background-color: var(--paper);
	}

	.hero {
		position: relative;
		width: 46%;
		height: 100vh;
		padding: 48px 56px 40px;
		box-sizing: border-box;
		overflow: hidden;
		flex-direction: column;
		justify-content: space-between;
		background: linear-gradient(160deg, #1b1916 0%, #131210 100%);
	}

	.hero-glow {
		position: absolute;
		left: -120px;
		top: -80px;
		width: 440px;
		height: 440px;
		border-radius: 50%;
		background: radial-gradient(circle, rgba(169, 123, 58, 0.22) 0%, transparent 70%);
	}

	.hero-top {
		position: relative;
		z-index: 2;
		flex-direction: row;
		align-items: center;
	}

	.hero-mark {
		width: 34px;
		height: 34px;
		border-radius: 9px;
		background-color: rgba(255, 255, 255, 0.08);
		border: 1px solid rgba(255, 255, 255, 0.14);
		align-items: center;
		justify-content: center;
	}

	.hero-mark-text {
		font-size: 16px;
		color: #f3eadb;
	}

	.hero-name {
		margin-left: 12px;
		font-size: 18px;
		font-weight: 700;
		color: #f5f2ec;
		letter-spacing: 0.06em;
	}

	.hero-content {
		position: relative;
		z-index: 2;
		max-width: 420px;
		flex-direction: column;
	}

	.hero-quote {
		font-size: 32px;
		font-weight: 600;
		color: #f5f1e8;
		line-height: 1.45;
		letter-spacing: 0.02em;
	}

	.hero-desc {
		margin-top: 20px;
		font-size: 14px;
		color: #9e978c;
		line-height: 1.8;
	}

	.hero-footer {
		position: relative;
		z-index: 2;
		font-size: 12px;
		color: #6b655c;
	}

	.form-side {
		flex: 1;
		height: 100vh;
		align-items: center;
		justify-content: center;
		flex-direction: column;
		padding: 24px;
		box-sizing: border-box;
	}

	.login-card {
		width: 410px;
		max-width: 100%;
		padding: 36px 34px 32px;
		box-sizing: border-box;
		flex-direction: column;
		background-color: var(--paper-card);
		border: 1px solid var(--line);
		border-radius: var(--radius-lg);
		box-shadow: var(--shadow-sm);
	}

	.login-title {
		font-size: 22px;
		font-weight: 600;
		color: var(--ink);
		letter-spacing: -0.01em;
	}

	.login-sub {
		font-size: 13px;
		color: var(--muted);
		margin-top: 6px;
		margin-bottom: 26px;
	}

	.field {
		flex-direction: column;
		margin-bottom: 18px;
	}

	.label {
		font-size: 12.5px;
		font-weight: 500;
		color: var(--ink-soft);
		margin-bottom: 7px;
	}

	.login-input {
		height: 42px;
	}

	.error-box {
		border-radius: 8px;
		background-color: var(--danger-soft);
		border: 1px solid rgba(184, 66, 56, 0.2);
		padding: 10px 12px;
		margin-bottom: 16px;
	}

	.error-text {
		font-size: 12.5px;
		color: var(--danger);
	}

	.login-btn {
		height: 44px;
		border-radius: 8px;
		background-color: var(--ink);
		align-items: center;
		justify-content: center;
		flex-direction: row;
		margin-top: 6px;
		cursor: pointer;
		transition: background-color 0.16s ease;
	}

	.login-btn:hover {
		background-color: #2d2b27;
	}

	.login-btn-loading {
		opacity: 0.7;
	}

	.login-btn-text {
		font-size: 14px;
		font-weight: 500;
		color: #ffffff;
	}

	.login-hint {
		font-size: 11.5px;
		color: var(--faint);
		margin-top: 18px;
		line-height: 1.6;
	}

	.copyright {
		font-size: 12px;
		color: var(--faint);
		margin-top: 22px;
	}

	@media (max-width: 960px) {
		.hero {
			display: none;
		}
	}
</style>
