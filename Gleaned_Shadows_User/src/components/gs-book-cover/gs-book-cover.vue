<template>
	<view class="cover" :class="sizeClass" :style="coverStyle">
		<image v-if="coverUrl.length > 0" class="cover-img" :src="coverUrl" mode="aspectFill"></image>
		<template v-else>
			<text class="cover-mark">页间拾影</text>
			<text class="cover-title gs-serif">{{ title }}</text>
			<text v-if="author.length > 0" class="cover-author">{{ author }}</text>
		</template>
	</view>
</template>

<script setup lang="ts">
	import { computed } from 'vue'

	const props = defineProps({
		title: {
			type: String,
			default: ''
		},
		author: {
			type: String,
			default: ''
		},
		coverUrl: {
			type: String,
			default: ''
		},
		size: {
			type: String,
			default: 'md'
		}
	})

	const PALETTES = [
		['#2B3A55', 'var(--gs-surface)'],
		['#4A3348', '#1B1520'],
		['#2E4438', '#121A16'],
		['#4A3B2A', '#1C1710'],
		['#35405B', '#161B26'],
		['#4B2F33', '#1E1416']
	]

	const hash = computed(() => {
		let value = 0
		const text = props.title
		for (let i = 0; i < text.length; i++) {
			value = (value * 31 + text.charCodeAt(i)) % 100000
		}
		return value
	})

	const palette = computed(() => PALETTES[hash.value % PALETTES.length])

	const coverStyle = computed(() => {
		return {
			backgroundImage: 'linear-gradient(150deg, ' + palette.value[0] + ', ' + palette.value[1] + ')'
		}
	})

	const sizeClass = computed(() => {
		if (props.size === 'sm') {
			return 'cover-sm'
		}
		if (props.size === 'lg') {
			return 'cover-lg'
		}
		return 'cover-md'
	})
</script>

<style>
	.cover {
		border-radius: 10px;
		overflow: hidden;
		flex-direction: column;
		justify-content: space-between;
		padding: 12px;
		box-sizing: border-box;
		position: relative;
	}

	.cover-sm {
		width: 64px;
		height: 88px;
		padding: 8px;
		border-radius: 8px;
	}

	.cover-md {
		width: 108px;
		height: 148px;
	}

	.cover-lg {
		width: 132px;
		height: 180px;
	}

	.cover-img {
		position: absolute;
		left: 0;
		top: 0;
		width: 100%;
		height: 100%;
	}

	.cover-mark {
		font-size: 9px;
		letter-spacing: 2px;
		color: rgba(var(--gs-text-rgb), 0.55);
	}

	.cover-title {
		font-size: 14px;
		font-weight: 700;
		color: var(--gs-text);
		line-height: 20px;
	}

	.cover-sm .cover-title {
		font-size: 11px;
		line-height: 15px;
	}

	.cover-sm .cover-mark {
		font-size: 7px;
		letter-spacing: 1px;
	}

	.cover-lg .cover-title {
		font-size: 17px;
		line-height: 24px;
	}

	.cover-author {
		font-size: 9px;
		color: rgba(var(--gs-text-rgb), 0.6);
	}
</style>
