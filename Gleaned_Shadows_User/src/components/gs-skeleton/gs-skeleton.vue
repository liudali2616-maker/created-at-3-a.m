<template>
	<view class="skeleton">
		<view v-for="item in rows" :key="item" class="sk-row">
			<view class="sk-cover"></view>
			<view class="sk-lines">
				<view class="sk-line sk-line-lg"></view>
				<view class="sk-line sk-line-sm"></view>
				<view class="sk-line sk-line-md"></view>
			</view>
		</view>
	</view>
</template>

<script setup lang="ts">
	const props = defineProps({
		count: {
			type: Number,
			default: 3
		}
	})

	const rows: number[] = []
	for (let i = 0; i < props.count; i++) {
		rows.push(i)
	}
</script>

<style>
	.skeleton {
		flex-direction: column;
	}

	.sk-row {
		flex-direction: row;
		padding: 14px 0;
	}

	.sk-cover {
		width: 64px;
		height: 88px;
		border-radius: 8px;
		background-color: var(--gs-surface-2);
	}

	.sk-lines {
		flex: 1;
		flex-direction: column;
		justify-content: center;
		margin-left: 14px;
	}

	.sk-line {
		height: 12px;
		border-radius: 6px;
		background-color: var(--gs-surface-2);
		margin-bottom: 10px;
	}

	.sk-line-lg {
		width: 70%;
	}

	.sk-line-md {
		width: 45%;
	}

	.sk-line-sm {
		width: 30%;
		height: 10px;
	}
</style>
