<script setup lang="ts">
	import { onLaunch } from '@dcloudio/uni-app'
	import { applyTheme } from './stores/theme'

	onLaunch(() => {
		applyTheme()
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
		background-color: var(--gs-bg, #F7F5F0);
		color: var(--gs-text, #1C1A17);
		font-family: -apple-system, BlinkMacSystemFont, 'PingFang SC', 'HarmonyOS Sans SC', 'Microsoft YaHei', sans-serif;
		-webkit-font-smoothing: antialiased;
	}

	.gs-page {
		min-height: 100vh;
		background-color: var(--gs-bg);
		padding: 0 20px 40px;
		box-sizing: border-box;
	}

	.gs-shell {
		width: 100%;
		max-width: 560px;
		margin: 0 auto;
		box-sizing: border-box;
	}

	.gs-serif {
		font-family: 'Noto Serif SC', 'Source Han Serif SC', 'Songti SC', 'STSong', serif;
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
		color: var(--gs-text);
	}

	.gs-subtitle {
		font-size: 12px;
		color: var(--gs-sub);
	}

	.gs-muted {
		color: var(--gs-sub);
	}

	.gs-accent {
		color: var(--gs-accent);
	}

	.gs-section-title {
		font-size: 17px;
		font-weight: 700;
		color: var(--gs-text);
		letter-spacing: 0.02em;
	}

	.gs-card {
		background-color: var(--gs-surface);
		border: 1px solid rgba(var(--gs-text-rgb), 0.06);
		border-radius: 16px;
		padding: 18px;
		flex-direction: column;
		box-shadow: 0 4px 16px -6px rgba(0, 0, 0, 0.06);
	}

	.gs-chip {
		height: 32px;
		padding: 0 14px;
		border-radius: 16px;
		border: 1px solid rgba(var(--gs-text-rgb), 0.08);
		background-color: var(--gs-surface);
		align-items: center;
		justify-content: center;
		flex-direction: row;
	}

	.gs-chip-active {
		background-color: var(--gs-accent);
		border-color: var(--gs-accent);
	}

	.gs-chip-text {
		font-size: 12px;
		color: var(--gs-sub);
	}

	.gs-chip-active-text {
		color: var(--gs-accent-text);
		font-weight: 600;
	}

	.gs-btn {
		height: 44px;
		padding: 0 18px;
		border-radius: 12px;
		align-items: center;
		justify-content: center;
		flex-direction: row;
		font-size: 14px;
		font-weight: 600;
		background-color: var(--gs-surface-2);
		color: var(--gs-text);
		border: 1px solid rgba(var(--gs-text-rgb), 0.16);
		white-space: nowrap;
	}

	.gs-btn-primary {
		background-color: var(--gs-accent);
		border-color: var(--gs-accent);
		color: var(--gs-accent-text);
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
		color: var(--gs-text);
		margin-top: 12px;
	}

	.gs-empty-text {
		font-size: 12px;
		color: var(--gs-sub);
		margin-top: 6px;
		text-align: center;
		line-height: 20px;
	}

	.gs-divider {
		height: 1px;
		background-color: rgba(var(--gs-text-rgb), 0.1);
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
