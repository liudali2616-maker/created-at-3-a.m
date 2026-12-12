<template>
	<view class="gs-empty">
		<view class="empty-mark">
			<text class="empty-mark-text">夜</text>
		</view>
		<text class="gs-empty-title">{{ title }}</text>
		<text class="gs-empty-text">{{ text }}</text>
		<view v-if="actionText.length > 0" class="gs-btn gs-btn-sm gs-mt16" @click="onAction">
			<text class="action-text">{{ actionText }}</text>
		</view>
	</view>
</template>

<script setup lang="ts">
	const props = defineProps({
		title: {
			type: String,
			default: '这里还很安静'
		},
		text: {
			type: String,
			default: ''
		},
		actionText: {
			type: String,
			default: ''
		}
	})

	const emit = defineEmits(['action'])

	function onAction() {
		emit('action')
	}
</script>

<style>
	.empty-mark {
		width: 52px;
		height: 52px;
		border-radius: 26px;
		border: 1px solid rgba(var(--gs-accent-rgb), 0.4);
		background-color: rgba(var(--gs-accent-rgb), 0.08);
		align-items: center;
		justify-content: center;
	}

	.empty-mark-text {
		font-size: 20px;
		color: var(--gs-accent);
	}

	.action-text {
		font-size: 12px;
		color: var(--gs-text);
	}
</style>
