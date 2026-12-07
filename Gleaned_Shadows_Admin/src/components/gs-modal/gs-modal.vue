<template>
	<view v-if="visible" class="gs-modal-mask" @click="onMask">
		<view class="gs-modal" @click.stop="noop">
			<view class="modal-head">
				<text class="gs-modal-title">{{ title }}</text>
				<view class="modal-close" @click="close">
					<text class="modal-close-text">×</text>
				</view>
			</view>
			<view class="modal-body">
				<slot></slot>
			</view>
		</view>
	</view>
</template>

<script setup lang="ts">
	const props = defineProps({
		visible: {
			type: Boolean,
			default: false
		},
		title: {
			type: String,
			default: ''
		}
	})

	const emit = defineEmits(['close'])

	function close() {
		emit('close')
	}

	function onMask() {
		close()
	}

	function noop() {
	}
</script>

<style>
	.gs-modal-mask {
		position: fixed;
		left: 0;
		right: 0;
		top: 0;
		bottom: 0;
		background-color: rgba(20, 18, 15, 0.45);
		align-items: center;
		justify-content: center;
		z-index: 100;
	}

	.gs-modal {
		width: 560px;
		max-width: 92%;
		background-color: #ffffff;
		border-radius: 14px;
		padding: 22px;
		flex-direction: column;
	}

	.modal-head {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
		margin-bottom: 16px;
	}

	.gs-modal-title {
		font-size: 17px;
		font-weight: 700;
		color: #1d1b17;
	}

	.modal-close {
		width: 28px;
		height: 28px;
		align-items: center;
		justify-content: center;
		flex-direction: row;
	}

	.modal-close-text {
		font-size: 20px;
		color: #8f887b;
	}

	.modal-body {
		flex-direction: column;
	}
</style>
