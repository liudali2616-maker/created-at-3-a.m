<script setup lang="ts">
	import { onLaunch } from '@dcloudio/uni-app'
	import { applyAdminTheme } from './stores/layout'

	onLaunch(() => {
		applyAdminTheme()
	})
</script>

<style>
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
		--ink: #111827;
		--ink-soft: #374151;
		--paper: #f3f4f6;
		--paper-soft: #f9fafb;
		--paper-card: #ffffff;
		--gold: #a97b3a;
		--gold-soft: #f5ecdc;
		--gold-deep: #855c24;
		--accent-contrast: #ffffff;
		--muted: #6b7280;
		--faint: #9ca3af;
		--line: #e5e7eb;
		--line-strong: #d1d5db;
		--hover-bg: #f3f4f6;
		--table-head-bg: #f9fafb;
		--danger: #dc2626;
		--danger-soft: #fef2f2;
		--success: #15803d;
		--success-soft: #ecfdf5;
		--gs-page-pad: 24px 32px 44px;
		--gs-card-pad: 22px;
		--gs-cell-py: 13px;
		--gs-gap: 16px;
		--gs-font-base: 14px;
		--font-display: "Noto Serif SC", "Songti SC", "STSong", serif;
		--font-ui: "Inter", -apple-system, BlinkMacSystemFont, "PingFang SC", "HarmonyOS Sans SC", "Microsoft YaHei", sans-serif;
		--font-mono: "SFMono-Regular", ui-monospace, "Cascadia Mono", Consolas, monospace;
		--radius-sm: 6px;
		--radius-md: 10px;
		--radius-lg: 14px;
		--shadow-xs: 0 1px 2px rgba(17, 24, 39, 0.04);
		--shadow-sm: 0 2px 10px -2px rgba(17, 24, 39, 0.06);
		--shadow-md: 0 18px 42px -12px rgba(17, 24, 39, 0.16);
		min-height: 100vh;
		color: var(--ink);
		font-family: var(--font-ui);
		font-size: var(--gs-font-base);
		background-color: var(--paper);
		-webkit-font-smoothing: antialiased;
	}

	text {
		line-height: 1.5;
	}

	.uni-row {
		flex-direction: row;
	}

	.uni-column {
		flex-direction: column;
	}

	.gs-page {
		width: 100%;
		max-width: 1400px;
		margin: 0 auto;
		padding: var(--gs-page-pad);
		box-sizing: border-box;
	}

	.gs-card {
		position: relative;
		background-color: var(--paper-card);
		border: 1px solid var(--line);
		border-radius: var(--radius-lg);
		padding: var(--gs-card-pad);
		flex-direction: column;
		box-shadow: var(--shadow-xs);
	}

	.gs-row {
		flex-direction: row;
		align-items: center;
	}

	.gs-col {
		flex-direction: column;
	}

	.gs-title {
		font-size: 18px;
		font-weight: 600;
		letter-spacing: -0.01em;
		color: var(--ink);
	}

	.gs-subtitle {
		font-size: 13px;
		color: var(--muted);
	}

	.gs-serif {
		font-family: var(--font-display);
	}

	.gs-num {
		font-variant-numeric: tabular-nums;
	}

	.gs-btn {
		height: 36px;
		padding-left: 16px;
		padding-right: 16px;
		border-radius: var(--radius-sm);
		border: 1px solid var(--line-strong);
		background-color: var(--paper-card);
		color: var(--ink-soft);
		font-family: var(--font-ui);
		font-size: 13px;
		font-weight: 500;
		align-items: center;
		justify-content: center;
		flex-direction: row;
		cursor: pointer;
		transition: background-color 0.16s ease, border-color 0.16s ease, color 0.16s ease, box-shadow 0.16s ease;
	}

	.gs-btn:hover {
		background-color: #f4f2ee;
		border-color: #cbc4b8;
	}

	.gs-btn-primary {
		background-color: var(--ink);
		border-color: var(--ink);
		color: #ffffff;
	}

	.gs-btn-primary:hover {
		background-color: #2c2a26;
		border-color: #2c2a26;
	}

	.gs-btn-gold {
		background-color: var(--gold);
		border-color: var(--gold);
		color: #ffffff;
	}

	.gs-btn-gold:hover {
		background-color: var(--gold-deep);
		border-color: var(--gold-deep);
	}

	.gs-btn-danger {
		border-color: rgba(184, 66, 56, 0.28);
		color: var(--danger);
		background-color: var(--paper-card);
	}

	.gs-btn-danger:hover {
		background-color: var(--danger-soft);
		border-color: rgba(184, 66, 56, 0.45);
	}

	.gs-btn-sm {
		height: 30px;
		padding-left: 12px;
		padding-right: 12px;
		font-size: 12px;
		border-radius: 6px;
	}

	.gs-input {
		height: 38px;
		border: 1px solid var(--line-strong);
		border-radius: var(--radius-sm);
		padding-left: 12px;
		padding-right: 12px;
		font-size: 13.5px;
		color: var(--ink);
		background-color: var(--paper-card);
		font-family: var(--font-ui);
		transition: border-color 0.16s ease, box-shadow 0.16s ease;
	}

	.gs-input:focus,
	.gs-input:focus-within {
		border-color: var(--ink);
		box-shadow: 0 0 0 3px rgba(24, 23, 21, 0.08);
	}

	.gs-input .uni-input-wrapper,
	.gs-input .uni-input-input,
	.uni-input-input {
		background-color: transparent !important;
	}

	.gs-input input:-webkit-autofill,
	.gs-input .uni-input-input:-webkit-autofill,
	.uni-input-input:-webkit-autofill,
	.gs-textarea textarea:-webkit-autofill {
		-webkit-box-shadow: 0 0 0 1000px var(--autofill-bg, #ffffff) inset !important;
		box-shadow: 0 0 0 1000px var(--autofill-bg, #ffffff) inset !important;
		-webkit-text-fill-color: var(--ink) !important;
		caret-color: var(--ink);
		transition: background-color 9999s ease-out 0s;
	}

	.gs-textarea {
		min-height: 112px;
		border: 1px solid var(--line-strong);
		border-radius: var(--radius-sm);
		padding: 12px;
		font-size: 13.5px;
		color: var(--ink);
		background-color: var(--paper-card);
		font-family: var(--font-ui);
		transition: border-color 0.16s ease, box-shadow 0.16s ease;
	}

	.gs-textarea:focus,
	.gs-textarea:focus-within {
		border-color: var(--ink);
		box-shadow: 0 0 0 3px rgba(24, 23, 21, 0.08);
	}

	.gs-table-header {
		flex-direction: row;
		background-color: var(--table-head-bg);
		border-top: 1px solid var(--line);
		border-bottom: 1px solid var(--line);
		border-radius: 8px 8px 0 0;
	}

	.gs-table-row {
		position: relative;
		flex-direction: row;
		border-bottom: 1px solid var(--line);
		transition: background-color 0.14s ease;
	}

	.gs-table-row:hover {
		background-color: var(--hover-bg);
	}

	.gs-th {
		font-size: 12px;
		color: var(--muted);
		font-weight: 500;
		padding: 10px 14px;
	}

	.gs-td {
		font-size: 13.5px;
		color: var(--ink-soft);
		padding: var(--gs-cell-py) 14px;
		align-items: center;
		flex-direction: row;
	}

	.gs-badge {
		height: 22px;
		padding-left: 9px;
		padding-right: 9px;
		border-radius: 999px;
		font-size: 11.5px;
		font-weight: 500;
		align-items: center;
		justify-content: center;
		flex-direction: row;
	}

	.gs-badge-green {
		background-color: var(--success-soft);
		color: var(--success);
	}

	.gs-badge-gray {
		background-color: #f2f0ec;
		color: #6b665e;
	}

	.gs-badge-gold {
		background-color: var(--gold-soft);
		color: var(--gold-deep);
	}

	.gs-badge-red {
		background-color: var(--danger-soft);
		color: var(--danger);
	}

	.gs-empty {
		padding-top: 64px;
		padding-bottom: 64px;
		align-items: center;
		justify-content: center;
	}

	.gs-empty-text {
		font-size: 14px;
		font-weight: 500;
		color: var(--muted);
		margin-top: 10px;
	}

	.gs-pagination {
		flex-direction: row;
		align-items: center;
		justify-content: flex-end;
		padding-top: 18px;
	}

	.gs-modal-mask {
		position: fixed;
		left: 0;
		right: 0;
		top: 0;
		bottom: 0;
		background-color: rgba(24, 23, 21, 0.42);
		align-items: center;
		justify-content: center;
		z-index: 100;
		backdrop-filter: blur(4px);
	}

	.gs-modal {
		width: 500px;
		max-width: 92%;
		background-color: var(--paper-card);
		border: 1px solid var(--line);
		border-radius: var(--radius-lg);
		padding: 26px;
		flex-direction: column;
		box-shadow: var(--shadow-md);
	}

	.gs-modal-title {
		font-size: 17px;
		font-weight: 600;
		color: var(--ink);
		margin-bottom: 18px;
	}

	.gs-modal-footer {
		flex-direction: row;
		justify-content: flex-end;
		margin-top: 22px;
	}

	.gs-mr8 { margin-right: 8px; }
	.gs-ml8 { margin-left: 8px; }
	.gs-mt8 { margin-top: 8px; }
	.gs-mt16 { margin-top: 16px; }
	.gs-mt24 { margin-top: 24px; }
	.gs-mb8 { margin-bottom: 8px; }
	.gs-mb16 { margin-bottom: 16px; }
	.gs-mb24 { margin-bottom: 24px; }
	.gs-flex1 { flex: 1; }
	.gs-muted { color: var(--muted); }
	.gs-danger { color: var(--danger); }

	.gs-link {
		color: var(--gold-deep);
		font-size: 13px;
		font-weight: 500;
		cursor: pointer;
	}

	.gs-link:hover {
		color: var(--ink);
	}

	@media (max-width: 1100px) {
		.gs-page {
			padding: 22px;
		}
	}

	@media (max-width: 900px) {
		/* 移动端：宽表格改为横向滚动，避免列被压缩到不可读 */
		.scroll-x {
			overflow-x: auto;
			-webkit-overflow-scrolling: touch;
		}

		.scroll-x .gs-table-header,
		.scroll-x .gs-table-row {
			min-width: 720px;
		}

		.scroll-x .gs-th,
		.scroll-x .gs-td {
			padding-left: 10px;
			padding-right: 10px;
		}

		.top-row,
		.toolbar {
			flex-wrap: wrap;
			gap: 10px;
		}

		.top-actions,
		.toolbar-right {
			flex-wrap: wrap;
			gap: 8px;
		}
	}

	@media (max-width: 760px) {
		.gs-page {
			padding: 14px 12px 32px;
		}

		.gs-card {
			padding: 14px;
			border-radius: 12px;
		}

		.gs-title {
			font-size: 16px;
		}

		.gs-btn {
			height: 34px;
			padding-left: 12px;
			padding-right: 12px;
			font-size: 12.5px;
		}

		.gs-btn-sm {
			height: 30px;
			padding-left: 10px;
			padding-right: 10px;
		}

		.gs-input {
			height: 38px;
			font-size: 14px;
		}

		.gs-modal {
			padding: 18px 16px;
		}

		.gs-modal-title {
			font-size: 16px;
			margin-bottom: 14px;
		}

		.gs-modal-footer {
			flex-wrap: wrap;
			gap: 8px;
			margin-top: 16px;
		}

		.gs-pagination {
			justify-content: center;
			flex-wrap: wrap;
		}

		.toolbar {
			flex-direction: column;
			align-items: stretch;
		}

		.toolbar-right {
			width: 100%;
		}

		.search-box {
			width: 100%;
		}

		.search-input-wrap {
			width: auto;
			flex: 1;
		}
	}
</style>
