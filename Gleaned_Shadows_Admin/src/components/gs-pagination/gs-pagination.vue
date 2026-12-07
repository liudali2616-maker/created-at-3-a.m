<template>
	<view class="gs-pagination">
		<text class="page-text">共 {{ total }} 条 · 第 {{ page }} / {{ pages }} 页</text>
		<view :class="page <= 1 ? 'page-btn page-btn-disabled' : 'page-btn'" @click="prev">
			<text class="page-btn-text">上一页</text>
		</view>
		<view :class="page >= pages ? 'page-btn page-btn-disabled' : 'page-btn'" @click="next">
			<text class="page-btn-text">下一页</text>
		</view>
	</view>
</template>

<script setup lang="ts">
	const props = defineProps({
		page: {
			type: Number,
			default: 1
		},
		pages: {
			type: Number,
			default: 1
		},
		total: {
			type: Number,
			default: 0
		}
	})

	const emit = defineEmits(['change'])

	function prev() {
		if (props.page > 1) {
			emit('change', props.page - 1)
		}
	}

	function next() {
		if (props.page < props.pages) {
			emit('change', props.page + 1)
		}
	}
</script>

<style>
	.gs-pagination {
		flex-direction: row;
		align-items: center;
		justify-content: flex-end;
		padding-top: 16px;
	}

	.page-text {
		font-size: 12px;
		color: #8f887b;
		margin-right: 12px;
	}

	.page-btn {
		height: 30px;
		padding-left: 12px;
		padding-right: 12px;
		border-radius: 7px;
		border-width: 1px;
		border-style: solid;
		border-color: #ddd6c9;
		background-color: #ffffff;
		margin-left: 8px;
		align-items: center;
		justify-content: center;
		flex-direction: row;
	}

	.page-btn-disabled {
		opacity: 0.4;
	}

	.page-btn-text {
		font-size: 12px;
		color: #4a443b;
	}
</style>
