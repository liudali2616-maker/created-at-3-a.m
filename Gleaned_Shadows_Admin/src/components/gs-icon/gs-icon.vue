<template>
	<view class="gs-icon-wrap" :style="{ width: size + 'px', height: size + 'px' }">
		<!-- #ifdef H5 -->
		<svg
			:width="size"
			:height="size"
			viewBox="0 0 24 24"
			fill="none"
			:stroke="color"
			stroke-width="1.75"
			stroke-linecap="round"
			stroke-linejoin="round"
			class="gs-svg"
		>
			<template v-if="name === 'dashboard'">
				<rect x="3" y="3" width="7" height="9" rx="1.5" />
				<rect x="14" y="3" width="7" height="5" rx="1.5" />
				<rect x="14" y="12" width="7" height="9" rx="1.5" />
				<rect x="3" y="16" width="7" height="5" rx="1.5" />
			</template>
			<template v-else-if="name === 'book'">
				<path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20" />
			</template>
			<template v-else-if="name === 'upload'">
				<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
				<polyline points="17 8 12 3 7 8" />
				<line x1="12" y1="3" x2="12" y2="15" />
			</template>
			<template v-else-if="name === 'folder'">
				<path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z" />
			</template>
			<template v-else-if="name === 'users'">
				<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" />
				<circle cx="9" cy="7" r="4" />
				<path d="M22 21v-2a4 4 0 0 0-3-3.87" />
				<path d="M16 3.13a4 4 0 0 1 0 7.75" />
			</template>
			<template v-else-if="name === 'logout'">
				<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
				<polyline points="16 17 21 12 16 7" />
				<line x1="21" y1="12" x2="9" y2="12" />
			</template>
			<template v-else-if="name === 'plus'">
				<line x1="12" y1="5" x2="12" y2="19" />
				<line x1="5" y1="12" x2="19" y2="12" />
			</template>
			<template v-else-if="name === 'search'">
				<circle cx="11" cy="11" r="8" />
				<line x1="21" y1="21" x2="16.65" y2="16.65" />
			</template>
			<template v-else-if="name === 'chevron-down'">
				<polyline points="6 9 12 15 18 9" />
			</template>
			<template v-else-if="name === 'arrow-right'">
				<line x1="5" y1="12" x2="19" y2="12" />
				<polyline points="12 5 19 12 12 19" />
			</template>
			<template v-else-if="name === 'file-text'">
				<path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z" />
				<polyline points="14 2 14 8 20 8" />
				<line x1="16" y1="13" x2="8" y2="13" />
				<line x1="16" y1="17" x2="8" y2="17" />
			</template>
			<template v-else-if="name === 'eye'">
				<path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z" />
				<circle cx="12" cy="12" r="3" />
			</template>
			<template v-else-if="name === 'check-circle'">
				<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
				<polyline points="22 4 12 14.01 9 11.01" />
			</template>
			<template v-else-if="name === 'check'">
				<polyline points="20 6 9 17 4 12" />
			</template>
			<template v-else-if="name === 'pen'">
				<path d="M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z" />
			</template>
			<template v-else-if="name === 'sliders'">
				<line x1="4" y1="21" x2="4" y2="14" />
				<line x1="4" y1="10" x2="4" y2="3" />
				<line x1="12" y1="21" x2="12" y2="12" />
				<line x1="12" y1="8" x2="12" y2="3" />
				<line x1="20" y1="21" x2="20" y2="16" />
				<line x1="20" y1="12" x2="20" y2="3" />
				<line x1="1" y1="14" x2="7" y2="14" />
				<line x1="9" y1="8" x2="15" y2="8" />
				<line x1="17" y1="16" x2="23" y2="16" />
			</template>
			<template v-else-if="name === 'panel-left'">
				<rect x="3" y="3" width="18" height="18" rx="2" />
				<line x1="9" y1="3" x2="9" y2="21" />
			</template>
			<template v-else-if="name === 'x'">
				<line x1="18" y1="6" x2="6" y2="18" />
				<line x1="6" y1="6" x2="18" y2="18" />
			</template>
			<template v-else-if="name === 'layers'">
				<polygon points="12 2 2 7 12 12 22 7 12 2" />
				<polyline points="2 17 12 22 22 17" />
				<polyline points="2 12 12 17 22 12" />
			</template>
			<template v-else-if="name === 'refresh'">
				<path d="M21 12a9 9 0 1 1-9-9c2.52 0 4.93 1 6.74 2.74L21 8" />
				<path d="M21 3v5h-5" />
			</template>
			<template v-else-if="name === 'more'">
				<circle cx="12" cy="12" r="1.5" />
				<circle cx="19" cy="12" r="1.5" />
				<circle cx="5" cy="12" r="1.5" />
			</template>
			<template v-else>
				<circle cx="12" cy="12" r="9" />
			</template>
		</svg>
		<!-- #endif -->
	</view>
</template>

<script setup lang="ts">
	defineProps({
		name: {
			type: String,
			required: true
		},
		size: {
			type: Number,
			default: 16
		},
		color: {
			type: String,
			default: 'currentColor'
		}
	})
</script>

<style>
	.gs-icon-wrap {
		align-items: center;
		justify-content: center;
		flex-shrink: 0;
	}

	.gs-svg {
		display: block;
	}
</style>
