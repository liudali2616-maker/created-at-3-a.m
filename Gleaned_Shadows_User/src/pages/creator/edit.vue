<template>
	<view class="gs-page" :style="themeStyle">
		<view class="gs-shell">
			<view class="cr-head">
				<text class="cr-head-title gs-serif">{{ editing ? '编辑作品' : '新建作品' }}</text>
				<text class="cr-head-sub">书名、作者与简介会展示在书库</text>
			</view>

			<view class="form-card">
				<view class="field">
					<text class="label">书名</text>
					<input class="input" v-model="title" maxlength="80" placeholder="例如：凌晨三点" />
				</view>
				<view class="field">
					<text class="label">作者名</text>
					<input class="input" v-model="authorName" maxlength="40" placeholder="读者看到的署名" />
				</view>
				<view class="field">
					<text class="label">分类</text>
					<view class="chip-row">
						<view
							v-for="item in categories"
							:key="item.id"
							:class="categoryId === item.id ? 'chip chip-active' : 'chip'"
							@click="categoryId = item.id"
						>
							<text :class="categoryId === item.id ? 'chip-text chip-text-active' : 'chip-text'">{{ item.name }}</text>
						</view>
						<text v-if="categories.length === 0" class="hint">暂无可选分类</text>
					</view>
				</view>
				<view class="field">
					<text class="label">标签</text>
					<input class="input" v-model="tagsText" maxlength="100" placeholder="用逗号分隔，例如：悬疑, 都市" />
				</view>
				<view class="field">
					<text class="label">封面（可选）</text>
					<view class="cover-row">
						<view class="cover-main" @click="chooseCover">
							<view class="cover-box">
								<image v-if="coverPreview.length > 0" class="cover-box-img" :src="coverPreview" mode="aspectFill"></image>
								<view v-else class="cover-box-empty">
									<text class="cover-box-plus">＋</text>
								</view>
							</view>
							<text class="cover-caption">{{ uploading ? '上传中…' : (coverPreview.length > 0 ? '点击更换' : '点击上传') }}</text>
						</view>
						<view class="cover-side">
							<text class="hint cover-tip">竖版 3:4 效果最佳，支持 JPG / PNG / WEBP，单张不超过 2MB</text>
							<input class="input cover-url" v-model="coverUrl" placeholder="或粘贴图片地址" />
						</view>
					</view>
				</view>
				<view class="field">
					<text class="label">简介</text>
					<textarea class="textarea" v-model="summary" maxlength="1200" placeholder="一句话讲清故事的开头与钩子" />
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
	import { resolveAssetUrl } from '../../common/config'
	import {
		createMyNovel,
		getMyNovel,
		listCategories,
		updateMyNovel,
		uploadCover
	} from '../../common/creator-api'
	import type { Category } from '../../common/types'

	const novelId = ref('')
	const editing = ref(false)
	const saving = ref(false)

	const title = ref('')
	const authorName = ref('')
	const categoryId = ref('')
	const tagsText = ref('')
	const coverUrl = ref('')
	const uploading = ref(false)
	const summary = ref('')
	const categories = ref<Category[]>([])

	const coverPreview = computed(() => resolveAssetUrl(coverUrl.value.trim()))

	onLoad((options: any) => {
		const id = options == null || options.id == null ? '' : String(options.id)
		novelId.value = id
		editing.value = id.length > 0
		uni.setNavigationBarTitle({ title: editing.value ? '编辑作品' : '新建作品' })
		loadCategories()
		if (editing.value) {
			loadNovel()
		}
	})

	function loadCategories() {
		listCategories()
			.then((list) => {
				categories.value = list
				if (!editing.value && categoryId.value.length === 0 && list.length > 0) {
					categoryId.value = list[0].id
				}
			})
			.catch(() => {
			})
	}

	function loadNovel() {
		getMyNovel(novelId.value)
			.then((novel) => {
				title.value = novel.title
				authorName.value = novel.authorName
				categoryId.value = novel.categoryId
				tagsText.value = (novel.tags == null ? [] : novel.tags).join('，')
				coverUrl.value = novel.coverUrl
				summary.value = novel.summary
			})
			.catch(showError)
	}

	const MAX_COVER_BYTES = 2 * 1024 * 1024

	function chooseCover() {
		if (uploading.value) {
			return
		}
		const items = ['从相册选择', '拍照']
		// #ifdef MP-WEIXIN
		items.push('从聊天选择文件')
		// #endif
		uni.showActionSheet({
			itemList: items,
			success: (res: any) => {
				if (res.tapIndex === 0) {
					pickCoverFromImage(['album'])
				} else if (res.tapIndex === 1) {
					pickCoverFromImage(['camera'])
				} else {
					pickCoverFromChat()
				}
			}
		})
	}

	function pickCoverFromImage(sourceType: string[]) {
		uni.chooseImage({
			count: 1,
			sizeType: ['compressed'],
			sourceType: sourceType,
			success: (res: any) => {
				const file = res.tempFiles == null ? null : res.tempFiles[0]
				if (file != null && checkCoverSize(file.size)) {
					return
				}
				doUploadCover(res.tempFilePaths[0])
			}
		})
	}

	function pickCoverFromChat() {
		// #ifdef MP-WEIXIN
		wx.chooseMessageFile({
			count: 1,
			type: 'image',
			success: (res: any) => {
				const file = res.tempFiles == null ? null : res.tempFiles[0]
				if (file == null) {
					return
				}
				if (checkCoverSize(file.size)) {
					return
				}
				doUploadCover(file.path)
			}
		})
		// #endif
	}

	// 返回 true 表示尺寸超限，已提示用户
	function checkCoverSize(size: number): boolean {
		if (size != null && size > MAX_COVER_BYTES) {
			uni.showToast({ title: '图片不能超过 2MB，请压缩后再上传', icon: 'none' })
			return true
		}
		return false
	}

	function doUploadCover(filePath: string) {
		uploading.value = true
		uploadCover(filePath)
			.then((url) => {
				coverUrl.value = url
				uni.showToast({ title: '封面已上传', icon: 'none' })
			})
			.catch(showError)
			.finally(() => {
				uploading.value = false
			})
	}

	function parseTags(): string[] {
		return tagsText.value
			.split(/[,，、\s]+/)
			.map((item) => item.trim())
			.filter((item) => item.length > 0)
	}

	function save() {
		if (saving.value) {
			return
		}
		if (title.value.trim().length === 0) {
			uni.showToast({ title: '请填写书名', icon: 'none' })
			return
		}
		if (authorName.value.trim().length === 0) {
			uni.showToast({ title: '请填写作者名', icon: 'none' })
			return
		}
		if (categoryId.value.length === 0) {
			uni.showToast({ title: '请选择分类', icon: 'none' })
			return
		}
		const form = {
			title: title.value.trim(),
			authorName: authorName.value.trim(),
			coverUrl: coverUrl.value.trim(),
			summary: summary.value.trim(),
			categoryId: categoryId.value,
			tags: parseTags()
		}
		saving.value = true
		const task = editing.value ? updateMyNovel(novelId.value, form) : createMyNovel(form)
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
		min-height: 110px;
		border: 1px solid rgba(var(--gs-text-rgb), 0.16);
		border-radius: 10px;
		padding: 10px 12px;
		font-size: 14px;
		line-height: 22px;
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

	.hint {
		font-size: 12px;
		color: var(--gs-faint);
	}

	.cover-row {
		flex-direction: row;
		align-items: flex-start;
	}

	.cover-main {
		align-items: center;
	}

	.cover-box {
		width: 72px;
		height: 96px;
		border-radius: 8px;
		overflow: hidden;
		background-color: var(--gs-bg);
		border: 1px solid rgba(var(--gs-text-rgb), 0.14);
		align-items: center;
		justify-content: center;
		flex-shrink: 0;
	}

	.cover-box-img {
		width: 100%;
		height: 100%;
	}

	.cover-box-plus {
		font-size: 22px;
		color: var(--gs-faint);
	}

	.cover-caption {
		font-size: 11px;
		color: var(--gs-muted);
		margin-top: 6px;
	}

	.cover-side {
		flex: 1;
		margin-left: 12px;
	}

	.cover-tip {
		line-height: 18px;
		margin-bottom: 8px;
	}

	.cover-url {
		height: 38px;
		font-size: 12px;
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
