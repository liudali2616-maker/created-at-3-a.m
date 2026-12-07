<script setup lang="ts">
	import { onLaunch } from '@dcloudio/uni-app'

	onLaunch(() => {
		console.log('Gleaned Shadows Admin launched')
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

	/*每个页面公共css */
	page {
		background-color: #f5f3ee;
	}

	.uni-row {
		flex-direction: row;
	}

	.uni-column {
		flex-direction: column;
	}

	.gs-page {
		padding: 24px;
	}

	.gs-card {
		background-color: #ffffff;
		border: 1px solid #e7e2d8;
		border-radius: 12px;
		padding: 20px;
		flex-direction: column;
	}

	.gs-row {
		flex-direction: row;
		align-items: center;
	}

	.gs-col {
		flex-direction: column;
	}

	.gs-title {
		font-size: 20px;
		font-weight: 700;
		color: #1d1b17;
	}

	.gs-subtitle {
		font-size: 13px;
		color: #8a8378;
	}

	.gs-btn {
		height: 36px;
		padding-left: 16px;
		padding-right: 16px;
		border-radius: 8px;
		border-width: 1px;
		border-style: solid;
		border-color: #d8d2c6;
		background-color: #ffffff;
		color: #4a443b;
		font-size: 13px;
		align-items: center;
		justify-content: center;
		flex-direction: row;
	}

	.gs-btn-primary {
		background-color: #1d1b17;
		border-color: #1d1b17;
		color: #f7f1e3;
	}

	.gs-btn-gold {
		background-color: #c8a96e;
		border-color: #c8a96e;
		color: #241f17;
	}

	.gs-btn-danger {
		border-color: #d9b3ad;
		color: #a5463a;
		background-color: #ffffff;
	}

	.gs-btn-sm {
		height: 28px;
		padding-left: 10px;
		padding-right: 10px;
		font-size: 12px;
		border-radius: 6px;
	}

	.gs-input {
		height: 38px;
		border-width: 1px;
		border-style: solid;
		border-color: #ddd6c9;
		border-radius: 8px;
		padding-left: 12px;
		padding-right: 12px;
		font-size: 14px;
		color: #26221c;
		background-color: #ffffff;
	}

	.gs-textarea {
		min-height: 100px;
		border-width: 1px;
		border-style: solid;
		border-color: #ddd6c9;
		border-radius: 8px;
		padding: 10px;
		font-size: 14px;
		color: #26221c;
		background-color: #ffffff;
	}

	.gs-table-header {
		flex-direction: row;
		background-color: #faf8f3;
		border-bottom-width: 1px;
		border-bottom-style: solid;
		border-bottom-color: #ece6da;
	}

	.gs-table-row {
		flex-direction: row;
		border-bottom-width: 1px;
		border-bottom-style: solid;
		border-bottom-color: #f1ede4;
	}

	.gs-th {
		font-size: 12px;
		color: #8f887b;
		font-weight: 600;
		padding: 12px;
	}

	.gs-td {
		font-size: 13px;
		color: #3a352d;
		padding: 12px;
		align-items: center;
		flex-direction: row;
	}

	.gs-badge {
		height: 22px;
		padding-left: 8px;
		padding-right: 8px;
		border-radius: 11px;
		font-size: 11px;
		align-items: center;
		justify-content: center;
		flex-direction: row;
	}

	.gs-badge-green {
		background-color: #e7f2e9;
		color: #2f6b45;
	}

	.gs-badge-gray {
		background-color: #efede8;
		color: #6f685d;
	}

	.gs-badge-gold {
		background-color: #f6ecd8;
		color: #8a6420;
	}

	.gs-badge-red {
		background-color: #f8e7e3;
		color: #a5463a;
	}

	.gs-empty {
		padding-top: 48px;
		padding-bottom: 48px;
		align-items: center;
		justify-content: center;
	}

	.gs-empty-text {
		font-size: 13px;
		color: #a39b8e;
		margin-top: 8px;
	}

	.gs-pagination {
		flex-direction: row;
		align-items: center;
		justify-content: flex-end;
		padding-top: 16px;
	}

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
		width: 520px;
		max-width: 92%;
		background-color: #ffffff;
		border-radius: 14px;
		padding: 22px;
		flex-direction: column;
	}

	.gs-modal-title {
		font-size: 17px;
		font-weight: 700;
		color: #1d1b17;
		margin-bottom: 16px;
	}

	.gs-modal-footer {
		flex-direction: row;
		justify-content: flex-end;
		margin-top: 20px;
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
		color: #8f887b;
	}

	.gs-danger {
		color: #a5463a;
	}

	.gs-link {
		color: #8a6420;
		font-size: 13px;
	}
</style>