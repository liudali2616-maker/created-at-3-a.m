export function formatNumber(value: number): string {
	const safe = value == null ? 0 : value
	if (safe >= 100000000) {
		return (safe / 100000000).toFixed(1) + ' 亿'
	}
	if (safe >= 10000) {
		return (safe / 10000).toFixed(1) + ' 万'
	}
	return safe.toString()
}

export function formatDate(value: string | null): string {
	if (value == null || value.length === 0) {
		return '-'
	}
	return value.replace('T', ' ').substring(0, 16)
}

export function statusText(status: string): string {
	if (status === 'PUBLISHED') {
		return '已发布'
	}
	if (status === 'OFFLINE') {
		return '已下线'
	}
	return '草稿'
}

export function statusClass(status: string): string {
	if (status === 'PUBLISHED') {
		return 'gs-badge gs-badge-green'
	}
	if (status === 'OFFLINE') {
		return 'gs-badge gs-badge-red'
	}
	return 'gs-badge gs-badge-gray'
}

export function importStatusText(status: string): string {
	if (status === 'SUCCESS') {
		return '已入库'
	}
	if (status === 'PARSED') {
		return '待确认'
	}
	return '失败'
}

export function formatFileSize(size: number): string {
	if (size >= 1024 * 1024) {
		return (size / 1024 / 1024).toFixed(2) + ' MB'
	}
	if (size >= 1024) {
		return (size / 1024).toFixed(1) + ' KB'
	}
	return size + ' B'
}
