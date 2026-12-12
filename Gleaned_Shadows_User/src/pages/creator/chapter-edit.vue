<template>
	<view class="gs-page" :style="themeStyle">
		<view class="gs-shell">
			<view class="cr-head">
				<text class="cr-head-title gs-serif">{{ editing ? '编辑章节' : '新增章节' }}</text>
				<text class="cr-head-sub">{{ wordHint.length > 0 ? wordHint : '选择所属卷，写下这一章' }}</text>
			</view>

			<view class="form-card">
				<view class="field">
					<text class="label">所属卷</text>
					<view class="chip-row">
						<view :class="volumeId === '' ? 'chip chip-active' : 'chip'" @click="volumeId = ''">
							<text :class="volumeId === '' ? 'chip-text chip-text-active' : 'chip-text'">未分卷</text>
						</view>
						<view
							v-for="volume in volumes"
							:key="volume.id"
							:class="volumeId === volume.id ? 'chip chip-active' : 'chip'"
							@click="volumeId = volume.id"
						>
							<text :class="volumeId === volume.id ? 'chip-text chip-text-active' : 'chip-text'">{{ volume.title }}</text>
						</view>
					</view>
				</view>
				<view class="field">
					<text class="label">章节标题</text>
					<input class="input" v-model="title" maxlength="120" placeholder="留空则自动命名为「第 N 章」" />
				</view>
				<view class="field">
					<text class="label">正文</text>
					<textarea class="textarea" v-model="content" :maxlength="-1" placeholder="在这里写下这一章" />
				</view>
			</view>

			<view class="save-bar">
				<view class="gs-btn gs-flex1" @click="back">
					<text>取消</text>
				</view>
				<view class="gs-btn gs-btn-primary gs-flex1 gs-ml8" @click="save">
					<text>{{ saving ? '保存中…' : '保存' }}</text>
				</view>
			</view>
			<view class="foot-space"></view>
		</view>
	</view>
</template>

<script setup lang="ts">
	import { computed, ref } from 'vue'
	import { onLoad } from '@dcloudio/uni-app'
	import { themeStyle } from '../../stores/theme'
	import {
		createMyChapter,
		getMyChapter,
		listMyVolumes,
		updateMyChapter
	} from '../../common/creator-api'
	import type { Volume } from '../../common/types'

	const novelId = ref('')
	const chapterId = ref('')
	const editing = ref(false)
	const saving = ref(false)

	const title = ref('')
	const content = ref('')
	const volumeId = ref('')
	const volumes = ref<Volume[]>([])

	const wordHint = computed(() => {
		const count = content.value.replace(/\s/g, '').length
		return count === 0 ? '' : '正文约 ' + count + ' 字'
	})

	onLoad((options: any) => {
		novelId.value = options == null || options.novelId == null ? '' : String(options.novelId)
		chapterId.value = options == null || options.chapterId == null ? '' : String(options.chapterId)
		editing.value = chapterId.value.length > 0
		uni.setNavigationBarTitle({ title: editing.value ? '编辑章节' : '新增章节' })
		loadVolumes()
		if (editing.value) {
			loadChapter()
		}
	})

	function loadVolumes() {
		listMyVolumes(novelId.value)
			.then((list) => {
				volumes.value = list
			})
			.catch(() => {
			})
	}

	function loadChapter() {
		getMyChapter(novelId.value, chapterId.value)
			.then((detail) => {
				title.value = detail.title
				content.value = detail.content
				volumeId.value = detail.volumeId == null ? '' : detail.volumeId
			})
			.catch(showError)
	}

	function save() {
		if (saving.value) {
			return
		}
		if (content.value.trim().length === 0) {
			uni.showToast({ title: '正文不能为空', icon: 'none' })
			return
		}
		const form = {
			title: title.value.trim(),
			content: content.value,
			// 后端约定：0 表示移出卷（未分卷），null 表示不修改归属
			volumeId: volumeId.value.length === 0 ? 0 : volumeId.value
		}
		saving.value = true
		const task = editing.value
			? updateMyChapter(novelId.value, chapterId.value, form)
			: createMyChapter(novelId.value, form)
		task.then(() => {
			uni.showToast({ title: '已保存', icon: 'success' })
			setTimeout(() => {
				uni.navigateBack()
			}, 300)
		}).catch(showError).finally(() => {
			saving.value = false
		})
	}

	function showError(error: any) {
		uni.showToast({ title: error == null ? '保存失败' : error.message, icon: 'none' })
	}

	function back() {
		uni.navigateBack()
	}
</script>

<style>
	.cr-head {
		padding: 12px 0 14px;
	}

	.cr-head-title {
		font-size: 20px;
		font-weight: 700;
		color: var(--gs-text);
		letter-spacing: 1px;
	}

	.cr-head-sub {
		font-size: 11px;
		color: var(--gs-muted);
		margin-top: 6px;
	}

	.form-card {
		background-color: var(--gs-surface);
		border: 1px solid rgba(var(--gs-text-rgb), 0.1);
		border-radius: 16px;
		padding: 16px;
	}

	.field {
		flex-direction: column;
		margin-bottom: 16px;
	}

	.label {
		font-size: 12px;
		color: var(--gs-sub);
		margin-bottom: 8px;
	}

	.input {
		height: 42px;
		border: 1px solid rgba(var(--gs-text-rgb), 0.16);
		border-radius: 10px;
		padding: 0 12px;
		font-size: 14px;
		color: var(--gs-text);
		background-color: var(--gs-bg);
	}

	.textarea {
		min-height: 320px;
		border: 1px solid rgba(var(--gs-text-rgb), 0.16);
		border-radius: 10px;
		padding: 10px 12px;
		font-size: 15px;
		line-height: 26px;
		color: var(--gs-text);
		background-color: var(--gs-bg);
		width: 100%;
		box-sizing: border-box;
	}

	.chip-row {
		flex-direction: row;
		flex-wrap: wrap;
	}

	.chip {
		height: 30px;
		padding: 0 14px;
		border-radius: 15px;
		border: 1px solid rgba(var(--gs-text-rgb), 0.14);
		background-color: var(--gs-bg);
		align-items: center;
		justify-content: center;
		margin: 0 8px 8px 0;
	}

	.chip-active {
		background-color: rgba(var(--gs-accent-rgb), 0.18);
		border-color: var(--gs-accent);
	}

	.chip-text {
		font-size: 12px;
		color: var(--gs-sub);
	}

	.chip-text-active {
		color: var(--gs-text);
		font-weight: 600;
	}

	.save-bar {
		flex-direction: row;
		align-items: center;
		margin-top: 16px;
	}

	.foot-space {
		height: 24px;
	}
</style>
