<template>
	<view class="gs-empty">
		<text class="empty-mark">◌</text>
		<text class="empty-text">{{ text }}</text>
		<text v-if="hint.length > 0" class="empty-hint">{{ hint }}</text>
	</view>
</template>

<script setup lang="ts">
	const props = defineProps({
		text: {
			type: String,
			default: '暂无数据'
		},
		hint: {
			type: String,
			default: ''
		}
	})
</script>

<style>
	.gs-empty {
		padding-top: 48px;
		padding-bottom: 48px;
		align-items: center;
		justify-content: center;
		flex-direction: column;
	}

	.empty-mark {
		font-size: 34px;
		color: #d3cbbc;
	}

	.empty-text {
		font-size: 14px;
		color: #8f887b;
		margin-top: 10px;
	}

	.empty-hint {
		font-size: 12px;
		color: #b3ab9d;
		margin-top: 6px;
	}
</style>
