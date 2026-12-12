<template>
	<view class="cover" :class="sizeClass" :style="coverStyle">
		<image v-if="imageSrc.length > 0" class="cover-img" :src="imageSrc" mode="aspectFill"></image>
		<template v-else>
			<view class="cover-spine"></view>
			<view class="cover-frame">
				<text class="cover-mark">页间拾影</text>
				<text class="cover-title gs-serif">{{ title }}</text>
				<text v-if="author.length > 0" class="cover-author">{{ author }}</text>
			</view>
		</template>
		<view class="cover-gloss"></view>
	</view>
</template>

<script setup lang="ts">
	import { computed } from 'vue'
	import { resolveAssetUrl } from '../../common/config'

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

	// 精装书布面色板：不混入外部主题变量，确保浅色/深色主题下文字均清晰高质感
	const PALETTES = [
		['#28384D', '#17202E'],
		['#4B3544', '#261A23'],
		['#2A4237', '#15221C'],
		['#57422E', '#2B2016'],
		['#3A3C58', '#1D1E2E'],
		['#543336', '#291719']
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

	const imageSrc = computed(() => resolveAssetUrl(props.coverUrl))

	const coverStyle = computed(() => {
		return {
			backgroundImage: 'linear-gradient(155deg, ' + palette.value[0] + ' 0%, ' + palette.value[1] + ' 100%)'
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
		border-radius: 3px 9px 9px 3px;
		overflow: hidden;
		flex-direction: column;
		box-sizing: border-box;
		position: relative;
		flex-shrink: 0;
		box-shadow: 0 10px 22px -8px rgba(24, 20, 15, 0.28), 0 2px 6px -2px rgba(24, 20, 15, 0.14);
	}

	.cover-sm {
		width: 62px;
		height: 86px;
		border-radius: 2px 7px 7px 2px;
	}

	.cover-md {
		width: 102px;
		height: 140px;
	}

	.cover-lg {
		width: 124px;
		height: 170px;
	}

	.cover-img {
		position: absolute;
		left: 0;
		top: 0;
		width: 100%;
		height: 100%;
	}

	.cover-spine {
		position: absolute;
		left: 0;
		top: 0;
		bottom: 0;
		width: 8px;
		background-image: linear-gradient(90deg, rgba(0, 0, 0, 0.26) 0%, rgba(255, 255, 255, 0.12) 55%, rgba(0, 0, 0, 0.18) 100%);
		z-index: 2;
	}

	.cover-gloss {
		position: absolute;
		left: 0;
		right: 0;
		top: 0;
		bottom: 0;
		background-image: linear-gradient(125deg, rgba(255, 255, 255, 0.12) 0%, transparent 45%, rgba(0, 0, 0, 0.12) 100%);
		pointer-events: none;
		z-index: 3;
	}

	.cover-frame {
		flex: 1;
		margin: 8px 8px 8px 13px;
		padding: 7px 7px;
		border: 1px solid rgba(242, 232, 212, 0.2);
		border-radius: 2px;
		flex-direction: column;
		justify-content: space-between;
		box-sizing: border-box;
		position: relative;
		z-index: 1;
	}

	.cover-sm .cover-frame {
		margin: 5px 5px 5px 9px;
		padding: 4px;
	}

	.cover-mark {
		font-size: 8px;
		letter-spacing: 2px;
		color: rgba(242, 232, 212, 0.62);
	}

	.cover-title {
		font-size: 13.5px;
		font-weight: 700;
		color: #F6F0E4;
		line-height: 1.38;
		display: -webkit-box;
		-webkit-line-clamp: 3;
		-webkit-box-orient: vertical;
		overflow: hidden;
	}

	.cover-sm .cover-title {
		font-size: 10.5px;
		line-height: 1.3;
	}

	.cover-sm .cover-mark {
		font-size: 6.5px;
		letter-spacing: 1px;
	}

	.cover-lg .cover-title {
		font-size: 16px;
		line-height: 1.4;
	}

	.cover-author {
		font-size: 9px;
		color: rgba(242, 232, 212, 0.68);
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.cover-sm .cover-author {
		font-size: 8px;
	}
</style>
