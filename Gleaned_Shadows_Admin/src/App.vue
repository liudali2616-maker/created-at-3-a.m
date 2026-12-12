<script setup lang="ts">
	import { onLaunch } from '@dcloudio/uni-app'

	onLaunch(() => {
		console.log('Gleaned Shadows Admin launched')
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
		--ink: #16130e;
		--ink-soft: #2a241b;
		--paper: #f2ecdf;
		--paper-soft: #fbf7ee;
		--paper-card: #fffcf6;
		--gold: #c6a15e;
		--gold-soft: #e3cfa4;
		--gold-deep: #8e6a2e;
		--muted: #8b8172;
		--line: rgba(22, 19, 14, 0.1);
		--line-strong: rgba(22, 19, 14, 0.18);
		--danger: #9e4438;
		--success: #3f6b4a;
		--font-display: "Songti SC", "Noto Serif SC", "Source Han Serif SC", "STSong", "SimSun", serif;
		--font-ui: "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Helvetica Neue", sans-serif;
		--font-mono: "SFMono-Regular", "Cascadia Mono", Consolas, monospace;
		min-height: 100vh;
		color: var(--ink);
		font-family: var(--font-ui);
		font-size: 14px;
		background-color: var(--paper);
		background-image:
			radial-gradient(1100px 560px at 10% -8%, rgba(198, 161, 94, 0.15), transparent 62%),
			radial-gradient(820px 480px at 100% 0%, rgba(255, 255, 255, 0.72), transparent 58%),
			repeating-linear-gradient(0deg, rgba(22, 19, 14, 0.018) 0 1px, transparent 1px 4px);
	}

	text {
		line-height: 1.45;
	}

	.uni-row {
		flex-direction: row;
	}

	.uni-column {
		flex-direction: column;
	}

	.gs-page {
		width: 100%;
		max-width: 1500px;
		margin: 0 auto;
		padding: 34px 40px 56px;
		box-sizing: border-box;
	}

	.gs-page > view {
		animation: gs-rise 0.55s cubic-bezier(0.2, 0.7, 0.3, 1) both;
	}

	.gs-page > view:nth-child(2) {
		animation-delay: 0.06s;
	}

	.gs-page > view:nth-child(3) {
		animation-delay: 0.12s;
	}

	@keyframes gs-rise {
		from {
			opacity: 0;
			transform: translateY(10px);
		}
		to {
			opacity: 1;
			transform: translateY(0);
		}
	}

	@media (prefers-reduced-motion: reduce) {
		.gs-page > view {
			animation: none;
		}
	}

	.gs-card {
		position: relative;
		background: linear-gradient(180deg, var(--paper-card), #faf5ea);
		border: 1px solid var(--line);
		border-radius: 6px;
		padding: 24px;
		flex-direction: column;
		box-shadow:
			inset 0 1px 0 rgba(255, 255, 255, 0.85),
			inset 0 2px 0 rgba(198, 161, 94, 0.34),
			0 26px 48px -40px rgba(22, 19, 14, 0.55);
	}

	.gs-row {
		flex-direction: row;
		align-items: center;
	}

	.gs-col {
		flex-direction: column;
	}

	.gs-title {
		font-family: var(--font-display);
		font-size: 24px;
		font-weight: 700;
		letter-spacing: 0.02em;
		color: var(--ink);
	}

	.gs-subtitle {
		font-size: 12px;
		letter-spacing: 0.04em;
		color: var(--muted);
	}

	.gs-kicker {
		font-family: var(--font-mono);
		font-size: 10px;
		letter-spacing: 0.18em;
		text-transform: uppercase;
		color: var(--muted);
	}

	.gs-serif {
		font-family: var(--font-display);
	}

	.gs-num {
		font-family: var(--font-display);
		font-variant-numeric: tabular-nums;
	}

	.gs-btn {
		height: 38px;
		padding-left: 18px;
		padding-right: 18px;
		border-radius: 4px;
		border-width: 1px;
		border-style: solid;
		border-color: var(--line-strong);
		background-color: transparent;
		color: var(--ink-soft);
		font-family: var(--font-ui);
		font-size: 13px;
		letter-spacing: 0.04em;
		align-items: center;
		justify-content: center;
		flex-direction: row;
		transition: all 0.2s ease;
	}

	.gs-btn:hover {
		transform: translateY(-1px);
		border-color: var(--gold);
		box-shadow: 0 8px 20px -16px rgba(22, 19, 14, 0.8);
	}

	.gs-btn-primary {
		background: linear-gradient(135deg, #1b1813, #2b251b);
		border-color: #1b1813;
		color: #f7f1e3;
		box-shadow: 0 10px 22px -18px rgba(0, 0, 0, 0.9);
	}

	.gs-btn-primary:hover {
		border-color: var(--gold);
		color: #fff9ec;
	}

	.gs-btn-gold {
		background: linear-gradient(135deg, #d9bd84, var(--gold));
		border-color: #b89355;
		color: #241f17;
	}

	.gs-btn-gold:hover {
		background: linear-gradient(135deg, #e4cb98, #cfad6b);
		border-color: var(--gold-deep);
	}

	.gs-btn-danger {
		border-color: rgba(158, 68, 56, 0.35);
		color: var(--danger);
		background-color: transparent;
	}

	.gs-btn-sm {
		height: 28px;
		padding-left: 11px;
		padding-right: 11px;
		font-size: 12px;
		border-radius: 3px;
	}

	.gs-input {
		height: 42px;
		border-width: 1px;
		border-style: solid;
		border-color: #ded4c2;
		border-radius: 4px;
		padding-left: 13px;
		padding-right: 13px;
		font-size: 14px;
		color: var(--ink);
		background-color: #fcfaf4;
		font-family: var(--font-ui);
		transition: border-color 0.2s ease, box-shadow 0.2s ease, background-color 0.2s ease;
	}

	.gs-input:focus,
	.gs-input:focus-within {
		border-color: var(--gold);
		background-color: #ffffff;
		box-shadow: 0 0 0 3px rgba(198, 161, 94, 0.18);
	}

	.gs-input .uni-input-wrapper,
	.gs-input .uni-input-input {
		background-color: transparent !important;
	}

	.gs-input input:-webkit-autofill,
	.gs-input .uni-input-input:-webkit-autofill,
	.gs-textarea textarea:-webkit-autofill {
		-webkit-box-shadow: 0 0 0 1000px #fcfaf4 inset !important;
		box-shadow: 0 0 0 1000px #fcfaf4 inset !important;
		-webkit-text-fill-color: var(--ink) !important;
		caret-color: var(--gold-deep);
		transition: background-color 9999s ease-out 0s;
	}

	.uni-input-input {
		background-color: transparent !important;
	}

	.uni-input-input:-webkit-autofill {
		background-color: transparent !important;
		-webkit-box-shadow: 0 0 0 1000px var(--autofill-bg, #fcfaf4) inset !important;
		box-shadow: 0 0 0 1000px var(--autofill-bg, #fcfaf4) inset !important;
		-webkit-text-fill-color: var(--ink) !important;
		caret-color: var(--gold-deep);
		transition: background-color 9999s ease-out 0s;
	}

	.gs-textarea {
		min-height: 110px;
		border-width: 1px;
		border-style: solid;
		border-color: #ded4c2;
		border-radius: 4px;
		padding: 12px;
		font-size: 14px;
		color: var(--ink);
		background-color: #fcfaf4;
		font-family: var(--font-ui);
		transition: border-color 0.2s ease, box-shadow 0.2s ease;
	}

	.gs-textarea:focus,
	.gs-textarea:focus-within {
		border-color: var(--gold);
		background-color: #ffffff;
		box-shadow: 0 0 0 3px rgba(198, 161, 94, 0.18);
	}

	.gs-table-header {
		flex-direction: row;
		background-color: transparent;
		border-bottom-width: 1px;
		border-bottom-style: solid;
		border-bottom-color: var(--line-strong);
	}

	.gs-table-row {
		position: relative;
		flex-direction: row;
		border-bottom-width: 1px;
		border-bottom-style: solid;
		border-bottom-color: rgba(22, 19, 14, 0.06);
		transition: background-color 0.18s ease;
	}

	.gs-table-row:hover {
		background-color: rgba(198, 161, 94, 0.075);
	}

	.gs-table-row:hover::before {
		content: "";
		position: absolute;
		left: 0;
		top: 0;
		bottom: 0;
		width: 2px;
		background-color: var(--gold);
	}

	.gs-th {
		font-family: var(--font-mono);
		font-size: 10px;
		letter-spacing: 0.12em;
		text-transform: uppercase;
		color: var(--muted);
		font-weight: 600;
		padding: 14px 12px;
	}

	.gs-td {
		font-size: 13px;
		color: #3a352d;
		padding: 15px 12px;
		align-items: center;
		flex-direction: row;
	}

	.gs-badge {
		height: 22px;
		padding-left: 8px;
		padding-right: 8px;
		border-radius: 3px;
		font-family: var(--font-mono);
		font-size: 10px;
		letter-spacing: 0.04em;
		align-items: center;
		justify-content: center;
		flex-direction: row;
		border-width: 1px;
		border-style: solid;
	}

	.gs-badge-green {
		background-color: rgba(63, 107, 74, 0.08);
		border-color: rgba(63, 107, 74, 0.22);
		color: var(--success);
	}

	.gs-badge-gray {
		background-color: rgba(139, 129, 114, 0.08);
		border-color: rgba(139, 129, 114, 0.2);
		color: #6f685d;
	}

	.gs-badge-gold {
		background-color: rgba(198, 161, 94, 0.12);
		border-color: rgba(198, 161, 94, 0.32);
		color: var(--gold-deep);
	}

	.gs-badge-red {
		background-color: rgba(158, 68, 56, 0.07);
		border-color: rgba(158, 68, 56, 0.24);
		color: var(--danger);
	}

	.gs-empty {
		padding-top: 56px;
		padding-bottom: 56px;
		align-items: center;
		justify-content: center;
	}

	.gs-empty-text {
		font-family: var(--font-display);
		font-size: 14px;
		color: #a39b8e;
		margin-top: 8px;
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
		background-color: rgba(15, 13, 10, 0.62);
		align-items: center;
		justify-content: center;
		z-index: 100;
		backdrop-filter: blur(6px);
	}

	.gs-modal {
		width: 520px;
		max-width: 92%;
		background: linear-gradient(180deg, #fffdf8, #faf5ea);
		border: 1px solid rgba(198, 161, 94, 0.35);
		border-radius: 6px;
		padding: 26px;
		flex-direction: column;
		box-shadow: 0 36px 80px -36px rgba(15, 13, 10, 0.65);
	}

	.gs-modal-title {
		font-family: var(--font-display);
		font-size: 20px;
		font-weight: 700;
		color: var(--ink);
		margin-bottom: 18px;
	}

	.gs-modal-footer {
		flex-direction: row;
		justify-content: flex-end;
		margin-top: 22px;
	}

	.gs-mr8 {
		margin-right: 8px;
	}

	.gs-ml8 {
		margin-left: 8px;
	}

	.gs-mt8 {
		margin-top: 8px;
	}

	.gs-mt16 {
		margin-top: 16px;
	}

	.gs-mt24 {
		margin-top: 24px;
	}

	.gs-mb8 {
		margin-bottom: 8px;
	}

	.gs-mb16 {
		margin-bottom: 16px;
	}

	.gs-mb24 {
		margin-bottom: 24px;
	}

	.gs-flex1 {
		flex: 1;
	}

	.gs-muted {
		color: var(--muted);
	}

	.gs-danger {
		color: var(--danger);
	}

	.gs-link {
		color: var(--gold-deep);
		font-size: 13px;
		letter-spacing: 0.02em;
	}

	@media (max-width: 1100px) {
		.gs-page {
			padding: 24px;
		}
	}

	@media (max-width: 760px) {
		.gs-page {
			padding: 18px;
		}
	}
</style>
