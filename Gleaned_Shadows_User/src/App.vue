<script setup lang="ts">
	import { onLaunch } from '@dcloudio/uni-app'

	onLaunch(() => {
		console.log('Gleaned Shadows launched')
	})
</script>

<style>
	/* uni-app 的 view 默认按 flex 容器使用，这里统一声明，避免 H5 端退化为 block */
	/* #ifdef H5 */
	uni-app uni-view {
		display: flex;
		flex-direction: column;
	}
	/* #endif */

	/* #ifndef H5 */
	view {
		display: flex;
		flex-direction: column;
	}
	/* #endif */

	page {
		background-color: #0D1219;
		color: #ECE7DC;
		font-family: -apple-system, BlinkMacSystemFont, 'PingFang SC', 'Microsoft YaHei', sans-serif;
	}

	.gs-page {
		min-height: 100vh;
		background-color: #0D1219;
		padding: 0 20px 32px;
		box-sizing: border-box;
	}

	.gs-shell {
		width: 100%;
		max-width: 560px;
		margin: 0 auto;
		box-sizing: border-box;
	}

	.gs-serif {
		font-family: 'Noto Serif SC', 'Source Han Serif SC', 'Songti SC', 'SimSun', serif;
	}

	.gs-row {
		flex-direction: row;
		align-items: center;
	}

	.gs-col {
		flex-direction: column;
	}

	.gs-flex1 {
		flex: 1;
	}

	.gs-title {
		font-size: 22px;
		font-weight: 700;
		color: #ECE7DC;
	}

	.gs-subtitle {
		font-size: 12px;
		color: #98A1AE;
	}

	.gs-muted {
		color: #98A1AE;
	}

	.gs-accent {
		color: #C9A35F;
	}

	.gs-section-title {
		font-size: 15px;
		font-weight: 600;
		color: #ECE7DC;
	}

	.gs-card {
		background-color: #141B26;
		border: 1px solid rgba(236, 231, 220, 0.12);
		border-radius: 14px;
		padding: 16px;
		flex-direction: column;
	}

	.gs-chip {
		height: 30px;
		padding: 0 14px;
		border-radius: 15px;
		border: 1px solid rgba(236, 231, 220, 0.16);
		background-color: #141B26;
		align-items: center;
		justify-content: center;
		flex-direction: row;
	}

	.gs-chip-active {
		background-color: #C9A35F;
		border-color: #C9A35F;
	}

	.gs-chip-text {
		font-size: 12px;
		color: #98A1AE;
	}

	.gs-chip-active-text {
		color: #241F17;
		font-weight: 600;
	}

	.gs-btn {
		height: 44px;
		border-radius: 12px;
		align-items: center;
		justify-content: center;
		flex-direction: row;
		font-size: 14px;
		font-weight: 600;
		background-color: #1B2432;
		color: #ECE7DC;
		border: 1px solid rgba(236, 231, 220, 0.16);
	}

	.gs-btn-primary {
		background-color: #C9A35F;
		border-color: #C9A35F;
		color: #241F17;
	}

	.gs-btn-ghost {
		background-color: transparent;
	}

	.gs-btn-sm {
		height: 32px;
		padding: 0 14px;
		border-radius: 9px;
		font-size: 12px;
	}

	.gs-empty {
		padding: 56px 0;
		align-items: center;
		justify-content: center;
	}

	.gs-empty-title {
		font-size: 14px;
		color: #ECE7DC;
		margin-top: 12px;
	}

	.gs-empty-text {
		font-size: 12px;
		color: #98A1AE;
		margin-top: 6px;
		text-align: center;
		line-height: 20px;
	}

	.gs-divider {
		height: 1px;
		background-color: rgba(236, 231, 220, 0.1);
	}

	.gs-mt4 { margin-top: 4px; }
	.gs-mt8 { margin-top: 8px; }
	.gs-mt12 { margin-top: 12px; }
	.gs-mt16 { margin-top: 16px; }
	.gs-mt24 { margin-top: 24px; }
	.gs-mb8 { margin-bottom: 8px; }
	.gs-mb12 { margin-bottom: 12px; }
	.gs-mb16 { margin-bottom: 16px; }
	.gs-mb24 { margin-bottom: 24px; }
	.gs-ml8 { margin-left: 8px; }
	.gs-mr8 { margin-right: 8px; }
</style>
