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
		return ''
	}
	return value.replace('T', ' ').substring(0, 10)
}

export function formatWords(value: number): string {
	const safe = value == null ? 0 : value
	if (safe >= 10000) {
		return (safe / 10000).toFixed(1) + ' 万字'
	}
	return safe + ' 字'
}
