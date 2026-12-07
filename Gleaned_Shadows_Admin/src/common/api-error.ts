export class ApiError extends Error {
	code: number
	detail: any

	constructor(message: string, code: number, detail: any) {
		super(message)
		this.code = code
		this.detail = detail
	}
}
