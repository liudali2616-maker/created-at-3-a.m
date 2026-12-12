<template>
	<view class="login-page">
		<view class="hero">
			<view class="hero-glow"></view>
			<text class="hero-index">03</text>
			<text class="hero-vertical">GLEANED SHADOWS · STUDIO · 2026</text>
			<view class="hero-content">
				<text class="hero-eyebrow">NOCTURNAL EDITORIAL / 001</text>
				<text class="hero-brand">页间拾影</text>
				<text class="hero-en">GLEANED SHADOWS</text>
				<view class="hero-line"></view>
				<text class="hero-quote">「每个故事，都值得被认真读完。」</text>
				<text class="hero-desc">内容管理后台 · 小说导入 · 章节编排 · 发布管理</text>
			</view>
			<view class="hero-footer-row">
				<text class="hero-footer">GLEANED SHADOWS STUDIO · PHASE 1</text>
				<view class="hero-footer-line"></view>
			</view>
		</view>
		<view class="form-side">
			<text class="form-eyebrow">SECURE ACCESS / 01</text>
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
		--autofill-bg: #faf5ea;
		flex-direction: row;
		height: 100vh;
		overflow: hidden;
		background-color: var(--paper);
	}

	.hero {
		position: relative;
		width: 52%;
		height: 100vh;
		padding: 58px 62px 42px;
		box-sizing: border-box;
		overflow: hidden;
		flex-direction: column;
		justify-content: space-between;
		background-color: #12100c;
		background-image:
			radial-gradient(620px 420px at 18% 18%, rgba(198, 161, 94, 0.16), transparent 66%),
			linear-gradient(155deg, #17140f 0%, #100e0a 48%, #1b1710 100%),
			repeating-linear-gradient(0deg, rgba(255, 255, 255, 0.014) 0 1px, transparent 1px 3px);
		border-right-width: 1px;
		border-right-style: solid;
		border-right-color: rgba(198, 161, 94, 0.2);
	}

	.hero-glow {
		position: absolute;
		left: -140px;
		top: 18%;
		width: 520px;
		height: 520px;
		border-radius: 260px;
		background-color: rgba(198, 161, 94, 0.1);
		filter: blur(90px);
	}

	.hero-index {
		position: absolute;
		right: -26px;
		top: 8%;
		font-family: var(--font-display);
		font-size: 300px;
		line-height: 1;
		letter-spacing: -12px;
		color: rgba(198, 161, 94, 0.065);
	}

	.hero-vertical {
		position: absolute;
		right: 22px;
		top: 34%;
		writing-mode: vertical-rl;
		font-family: var(--font-mono);
		font-size: 8px;
		letter-spacing: 3px;
		color: rgba(198, 161, 94, 0.38);
	}

	.hero-content {
		position: relative;
		z-index: 2;
		max-width: 520px;
		margin-top: 5%;
		flex-direction: column;
	}

	.hero-eyebrow {
		font-family: var(--font-mono);
		font-size: 9px;
		color: var(--gold-soft);
		letter-spacing: 3px;
		margin-bottom: 20px;
	}

	.hero-brand {
		font-family: var(--font-display);
		font-size: 56px;
		font-weight: 700;
		color: #f2e9d8;
		letter-spacing: 8px;
		line-height: 1.12;
	}

	.hero-en {
		font-family: var(--font-mono);
		font-size: 10px;
		color: #8a7f6c;
		letter-spacing: 5px;
		margin-top: 16px;
	}

	.hero-line {
		width: 64px;
		height: 1px;
		background-color: var(--gold);
		margin-top: 38px;
		margin-bottom: 34px;
		opacity: 0.8;
	}

	.hero-quote {
		font-family: var(--font-display);
		font-size: 24px;
		color: #e6dcc9;
		line-height: 1.75;
		max-width: 420px;
		letter-spacing: 0.04em;
	}

	.hero-desc {
		font-size: 12px;
		color: #8a7f6c;
		letter-spacing: 1.4px;
		line-height: 1.9;
		margin-top: 24px;
	}

	.hero-footer-row {
		position: relative;
		z-index: 2;
		flex-direction: row;
		align-items: center;
	}

	.hero-footer {
		font-family: var(--font-mono);
		font-size: 8px;
		color: #6f6656;
		letter-spacing: 2px;
	}

	.hero-footer-line {
		flex: 1;
		height: 1px;
		background-color: rgba(198, 161, 94, 0.18);
		margin-left: 16px;
	}

	.form-side {
		flex: 1;
		height: 100vh;
		align-items: center;
		justify-content: center;
		flex-direction: column;
		background-image:
			radial-gradient(620px 420px at 75% 12%, rgba(198, 161, 94, 0.1), transparent 64%),
			repeating-linear-gradient(0deg, rgba(22, 19, 14, 0.016) 0 1px, transparent 1px 4px);
	}

	.form-eyebrow {
		width: 440px;
		max-width: 82%;
		font-family: var(--font-mono);
		font-size: 9px;
		color: var(--muted);
		letter-spacing: 2.4px;
		margin-bottom: 16px;
	}

	.login-card {
		position: relative;
		width: 440px;
		max-width: 82%;
		padding: 42px 40px 36px;
		box-sizing: border-box;
		flex-direction: column;
		background: linear-gradient(180deg, #fffdf8, #faf5ea);
		border-width: 1px;
		border-style: solid;
		border-color: rgba(198, 161, 94, 0.3);
		border-top-width: 2px;
		border-top-color: var(--gold);
		border-radius: 4px;
		box-shadow:
			inset 0 1px 0 rgba(255, 255, 255, 0.9),
			0 40px 80px -46px rgba(22, 19, 14, 0.6);
	}

	.login-title {
		font-family: var(--font-display);
		font-size: 30px;
		font-weight: 700;
		color: var(--ink);
		letter-spacing: 0.04em;
	}

	.login-sub {
		font-size: 12px;
		color: var(--muted);
		margin-top: 10px;
		margin-bottom: 30px;
		letter-spacing: 0.02em;
		line-height: 1.7;
	}

	.field {
		flex-direction: column;
		margin-bottom: 22px;
	}

	.label {
		font-family: var(--font-mono);
		font-size: 9px;
		color: var(--muted);
		letter-spacing: 1.6px;
		text-transform: uppercase;
		margin-bottom: 8px;
	}

	.input {
		height: 46px;
		padding-left: 2px;
		padding-right: 2px;
		border-width: 0;
		border-bottom-width: 1px;
		border-bottom-style: solid;
		border-bottom-color: #d8cdba;
		border-radius: 0;
		background-color: transparent;
		font-size: 15px;
		color: var(--ink);
		font-family: var(--font-ui);
		transition: border-color 0.2s ease;
	}

	.input:focus,
	.input:focus-within {
		border-bottom-color: var(--gold);
	}

	.input .uni-input-wrapper,
	.input .uni-input-input {
		background-color: transparent !important;
	}

	.input input:-webkit-autofill,
	.input .uni-input-input:-webkit-autofill,
	input.uni-input-input:-webkit-autofill {
		-webkit-box-shadow: 0 0 0 1000px #faf5ea inset !important;
		box-shadow: 0 0 0 1000px #faf5ea inset !important;
		-webkit-text-fill-color: var(--ink) !important;
		caret-color: var(--gold-deep);
		transition: background-color 9999s ease-out 0s;
	}

	.error-box {
		border-left-width: 2px;
		border-left-style: solid;
		border-left-color: var(--danger);
		background-color: rgba(158, 68, 56, 0.06);
		padding: 10px 12px;
		margin-bottom: 16px;
		border-radius: 0;
	}

	.error-text {
		font-size: 12px;
		color: var(--danger);
		line-height: 1.6;
	}

	.login-btn {
		height: 48px;
		border-radius: 3px;
		background: linear-gradient(135deg, #1b1813, #2b251b);
		border-width: 1px;
		border-style: solid;
		border-color: #1b1813;
		align-items: center;
		justify-content: center;
		flex-direction: row;
		margin-top: 6px;
		box-shadow: 0 14px 28px -22px rgba(0, 0, 0, 0.9);
		transition: border-color 0.2s ease, transform 0.2s ease, box-shadow 0.2s ease;
	}

	.login-btn:hover {
		border-color: var(--gold);
		transform: translateY(-1px);
		box-shadow: 0 18px 32px -22px rgba(0, 0, 0, 0.85);
	}

	.login-btn-loading {
		opacity: 0.7;
	}

	.login-btn-text {
		font-size: 13px;
		color: #f7f1e3;
		letter-spacing: 3px;
	}

	.login-hint {
		font-size: 10px;
		color: var(--muted);
		margin-top: 22px;
		line-height: 1.8;
		letter-spacing: 0.04em;
	}

	.copyright {
		font-family: var(--font-mono);
		font-size: 9px;
		color: #b3ab9d;
		letter-spacing: 1px;
		margin-top: 26px;
	}

	@media (max-width: 980px) {
		.hero {
			display: none;
		}

		.form-side {
			width: 100%;
		}
	}
</style>
