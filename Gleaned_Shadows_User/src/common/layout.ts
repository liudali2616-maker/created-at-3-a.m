// 顶部安全区适配：微信小程序使用自定义导航栏（navigationStyle: custom）时，
// 页面内容默认从 0 开始，会被状态栏和右上角胶囊按钮遮挡，需要按机型自行让出空间。
// 做法是把内容放到状态栏以下，与胶囊同一行，并在右侧避让胶囊，而不是整体下移留出空白。
// H5 无状态栏与胶囊，保持不变。

declare const wx: any

export type TopInset = {
	// 状态栏高度
	statusBarHeight: number
	// 胶囊按钮占用的右侧宽度（含间距），0 表示无需避让
	capsuleReserve: number
}

function readTopInset(): TopInset {
	// #ifdef MP-WEIXIN
	try {
		const info: any = typeof wx.getWindowInfo === 'function' ? wx.getWindowInfo() : wx.getSystemInfoSync()
		const statusBarHeight = Number(info && info.statusBarHeight) || 20
		const windowWidth = Number(info && info.windowWidth) || 375
		let capsuleReserve = 100
		try {
			const capsule: any = wx.getMenuButtonBoundingClientRect()
			if (capsule && capsule.height > 0) {
				capsuleReserve = windowWidth - capsule.left + 8
			}
		} catch (e) {
			capsuleReserve = 100
		}
		return { statusBarHeight, capsuleReserve }
	} catch (e) {
		return { statusBarHeight: 20, capsuleReserve: 100 }
	}
	// #endif
	// #ifndef MP-WEIXIN
	return { statusBarHeight: 0, capsuleReserve: 0 }
	// #endif
}

export const TOP_INSET: TopInset = readTopInset()

// 页面内容从状态栏以下开始，标题、品牌与胶囊同一行
export const PAGE_TOP_STYLE = TOP_INSET.statusBarHeight > 0 ? 'padding-top:' + TOP_INSET.statusBarHeight + 'px;' : ''

// 顶部色块（阅读页顶部栏）的上内边距，与 PAGE_TOP_STYLE 等价的对象写法
export const TOP_INSET_STYLE: Record<string, string> =
	TOP_INSET.statusBarHeight > 0 ? { paddingTop: TOP_INSET.statusBarHeight + 'px' } : {}

// 右侧有内容时避让胶囊按钮；H5 为空对象，不改变原有内边距
export const CAPSULE_AVOID_STYLE: Record<string, string> =
	TOP_INSET.capsuleReserve > 0 ? { paddingRight: TOP_INSET.capsuleReserve + 'px' } : {}
