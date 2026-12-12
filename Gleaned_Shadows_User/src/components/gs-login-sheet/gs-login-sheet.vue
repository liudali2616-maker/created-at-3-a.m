<template>
	<view v-if="visible" class="sheet-mask" @click="close">
		<view class="sheet" @click.stop>
			<view class="sheet-handle"></view>
			<text class="sheet-brand gs-serif">页间拾影</text>
			<text class="sheet-slogan">在故事里，等到天亮</text>
			<text class="sheet-desc">登录后可收藏作品、同步阅读进度，在任意设备接着读。</text>
			<view class="agree-row" @click="toggleAgree">
				<view :class="agreed ? 'checkbox checkbox-on' : 'checkbox'">
					<text v-if="agreed" class="checkbox-mark">✓</text>
				</view>
				<text class="agree-text">已阅读并同意《用户协议》与《隐私政策》</text>
			</view>
			<view :class="loading ? 'gs-btn gs-btn-primary login-btn login-btn-loading' : 'gs-btn gs-btn-primary login-btn'" @click="login">
				<text class="login-btn-text">{{ loading ? '登录中…' : '微信一键登录' }}</text>
			</view>
			<view class="sheet-cancel" @click="close">
				<text class="cancel-text">暂不登录，先逛逛</text>
			</view>
		</view>
	</view>
</template>

<script setup lang="ts">
	import { ref } from 'vue'
	import { wechatLogin } from '../../stores/session'

	const props = defineProps({
		visible: {
			type: Boolean,
			default: false
		}
	})

	const emit = defineEmits(['close', 'success'])

	const agreed = ref(false)
	const loading = ref(false)

	function toggleAgree() {
		agreed.value = !agreed.value
	}

	function close() {
		if (loading.value) {
			return
		}
		emit('close')
	}

	function login() {
		if (loading.value) {
			return
		}
		if (!agreed.value) {
			uni.showToast({ title: '请先勾选协议', icon: 'none' })
			return
		}
		loading.value = true
		wechatLogin('mock_code')
			.then(() => {
				uni.showToast({ title: '登录成功', icon: 'success' })
				emit('success')
			})
			.catch((error: any) => {
				uni.showToast({ title: error.message, icon: 'none' })
			})
			.finally(() => {
				loading.value = false
			})
	}
</script>

<style>
	.sheet-mask {
		position: fixed;
		left: 0;
		right: 0;
		top: 0;
		bottom: 0;
		background-color: var(--gs-mask);
		justify-content: flex-end;
		z-index: 200;
	}

	.sheet {
		background-color: var(--gs-surface);
		border-top-left-radius: 20px;
		border-top-right-radius: 20px;
		padding: 12px 24px 28px;
		flex-direction: column;
		align-items: center;
		border-top: 1px solid rgba(var(--gs-text-rgb), 0.12);
	}

	.sheet-handle {
		width: 36px;
		height: 4px;
		border-radius: 2px;
		background-color: rgba(var(--gs-text-rgb), 0.2);
		margin-bottom: 22px;
	}

	.sheet-brand {
		font-size: 24px;
		font-weight: 700;
		color: var(--gs-text);
		letter-spacing: 4px;
	}

	.sheet-slogan {
		font-size: 12px;
		color: var(--gs-accent);
		margin-top: 8px;
		letter-spacing: 2px;
	}

	.sheet-desc {
		font-size: 12px;
		color: var(--gs-sub);
		margin-top: 18px;
		text-align: center;
		line-height: 20px;
	}

	.agree-row {
		flex-direction: row;
		align-items: center;
		margin-top: 24px;
	}

	.checkbox {
		width: 16px;
		height: 16px;
		border-radius: 4px;
		border: 1px solid rgba(var(--gs-text-rgb), 0.35);
		align-items: center;
		justify-content: center;
	}

	.checkbox-on {
		background-color: var(--gs-accent);
		border-color: var(--gs-accent);
	}

	.checkbox-mark {
		font-size: 11px;
		color: var(--gs-accent-text);
	}

	.agree-text {
		font-size: 11px;
		color: var(--gs-sub);
		margin-left: 8px;
	}

	.login-btn {
		width: 100%;
		margin-top: 20px;
	}

	.login-btn-loading {
		opacity: 0.7;
	}

	.login-btn-text {
		font-size: 14px;
		font-weight: 600;
		color: var(--gs-accent-text);
	}

	.sheet-cancel {
		margin-top: 16px;
		padding: 6px;
	}

	.cancel-text {
		font-size: 12px;
		color: var(--gs-muted);
	}
</style>
