/**
 * 基于 threejs-miniprogram 的 WebGL 60fps 真 3D 软纸翻页引擎。
 *
 * 设计要点：
 * 1. 按需懒加载 threejs-miniprogram，不阻塞小程序启动与滚动模式首屏；
 * 2. 翻页拖动与松手缓动全部在 canvas.requestAnimationFrame 中执行，全程 0 次 setData；
 * 3. 使用 32x20 细分网格 + 动态圆锥曲面变形，手指纵向位置直接决定先卷起上方还是下方；
 * 4. 离屏 2D Canvas 绘制 measurePager 切好的段落文本，通过 ImageData -> DataTexture 上传 GPU，
 *    全机型（iOS / Android / 开发者工具）稳定兼容，并带 LRU 纹理缓存。
 */

export interface FlipPageData {
	key: string
	paragraphs: string[]
	isEnd?: boolean
}

export interface FlipScenePages {
	front: FlipPageData
	back: FlipPageData
	under: FlipPageData
	staticLeft?: FlipPageData
}

export interface FlipThemePalette {
	bg: string
	text: string
	sub: string
	isNight: boolean
}

export interface FlipConfig {
	boardWidth: number
	boardHeight: number
	pageWidth: number
	pageHeight: number
	landscape: boolean
	fontSize: number
	dpr: number
	palette: FlipThemePalette
}

import { createScopedThreejs } from 'threejs-miniprogram'

const SEG_X = 32
const SEG_Y = 20
const FOV_DEG = 32
const MAX_TEX_CACHE = 8

function createOffscreen2D(width: number, height: number): { canvas: any; ctx: any } | null {
	try {
		// #ifdef MP-WEIXIN
		const wxApi: any = typeof wx === 'undefined' ? null : wx
		if (wxApi != null && typeof wxApi.createOffscreenCanvas === 'function') {
			const c = wxApi.createOffscreenCanvas({ type: '2d', width, height })
			const ctx = c.getContext('2d')
			if (ctx != null) {
				return { canvas: c, ctx }
			}
		}
		// #endif
		// #ifdef H5
		const doc: any = (globalThis as any).document
		if (doc != null) {
			const c = doc.createElement('canvas')
			c.width = width
			c.height = height
			const ctx = c.getContext('2d')
			if (ctx != null) {
				return { canvas: c, ctx }
			}
		}
		// #endif
	} catch (e) {
		// 不支持离屏 Canvas 时由上层自动回落
	}
	return null
}

function drawPageToRgba(
	page: FlipPageData,
	pageW: number,
	pageH: number,
	fontSize: number,
	palette: FlipThemePalette,
	scale: number
): { data: Uint8Array; width: number; height: number } | null {
	const texW = Math.max(64, Math.round(pageW * scale))
	const texH = Math.max(64, Math.round(pageH * scale))
	const off = createOffscreen2D(texW, texH)
	if (off == null) {
		return null
	}
	const { ctx } = off
	ctx.save()
	ctx.scale(scale, scale)

	// 纸张底色
	ctx.fillStyle = palette.bg
	ctx.fillRect(0, 0, pageW, pageH)

	if (page.isEnd) {
		ctx.fillStyle = palette.sub
		ctx.font = '400 13px "PingFang SC", "Noto Serif SC", serif'
		ctx.textAlign = 'center'
		ctx.textBaseline = 'middle'
		ctx.fillText('— 本章完 —', pageW / 2, pageH * 0.44)
	} else if (page.paragraphs.length > 0) {
		const lineHeight = fontSize + 13
		const paragraphGap = 16
		const maxLineW = pageW - 2
		ctx.fillStyle = palette.text
		ctx.font = '400 ' + fontSize + 'px "Noto Serif SC", "Songti SC", "PingFang SC", serif'
		ctx.textAlign = 'left'
		ctx.textBaseline = 'top'

		let y = 2
		for (let p = 0; p < page.paragraphs.length; p++) {
			const text = page.paragraphs[p]
			let line = ''
			for (let idx = 0; idx < text.length; idx++) {
				const ch = text[idx]
				const test = line + ch
				if (line.length > 0 && ctx.measureText(test).width > maxLineW) {
					ctx.fillText(line, 0, y)
					y += lineHeight
					line = ch
					if (y > pageH) {
						break
					}
				} else {
					line = test
				}
			}
			if (line.length > 0 && y <= pageH) {
				ctx.fillText(line, 0, y)
				y += lineHeight
			}
			y += paragraphGap
			if (y > pageH) {
				break
			}
		}
	}

	ctx.restore()
	const imgData = ctx.getImageData(0, 0, texW, texH)
	return {
		data: new Uint8Array(imgData.data.buffer),
		width: texW,
		height: texH
	}
}

export class ThreePageFlipEngine {
	private canvas: any
	private THREE: any = null
	private renderer: any = null
	private scene: any = null
	private camera: any = null

	private frontMesh: any = null
	private backMesh: any = null
	private turningGeo: any = null
	private underMesh: any = null
	private staticLeftMesh: any = null
	private shadowMesh: any = null
	private leftShadowMesh: any = null

	private config: FlipConfig
	private texCache = new Map<string, any>()
	private ready = false
	private disposed = false

	private progress = 0
	private originY = 50
	private animFrameId: number | null = null
	private animActive = false

	constructor(canvas: any, config: FlipConfig) {
		this.canvas = canvas
		this.config = { ...config }
	}

	async init(): Promise<boolean> {
		try {
			// 让出主线程一帧，确保正文首屏渲染与分页完成再创建 WebGL 上下文
			await new Promise((resolve) => setTimeout(resolve, 0))
			if (this.disposed || typeof createScopedThreejs !== 'function') {
				return false
			}
			const THREE = createScopedThreejs(this.canvas)
			this.THREE = THREE

			const dpr = Math.min(2, Math.max(1, this.config.dpr || 2))
			const w = Math.max(100, this.config.boardWidth)
			const h = Math.max(100, this.config.boardHeight)

			this.canvas.width = Math.round(w * dpr)
			this.canvas.height = Math.round(h * dpr)

			const renderer = new THREE.WebGLRenderer({
				canvas: this.canvas,
				antialias: true,
				alpha: true
			})
			renderer.setPixelRatio(dpr)
			renderer.setSize(w, h, false)
			renderer.setClearColor(0x000000, 0)
			this.renderer = renderer

			const scene = new THREE.Scene()
			this.scene = scene

			const halfFovRad = ((FOV_DEG / 2) * Math.PI) / 180
			const camZ = (h / 2) / Math.tan(halfFovRad)
			const camera = new THREE.PerspectiveCamera(FOV_DEG, w / h, 10, camZ * 4)
			camera.position.set(0, 0, camZ)
			camera.lookAt(0, 0, 0)
			this.camera = camera

			// 柔和书房照明：环境光保底 + 右上侧主光突出曲面卷峰与折谷层次
			const ambient = new THREE.AmbientLight(0xffffff, 0.84)
			scene.add(ambient)
			const dirLight = new THREE.DirectionalLight(0xffffff, 0.36)
			dirLight.position.set(w * 0.45, h * 0.35, camZ * 0.9)
			scene.add(dirLight)

			this.buildMeshes()
			this.ready = true
			return true
		} catch (e) {
			return false
		}
	}

	isReady(): boolean {
		return this.ready && !this.disposed
	}

	resize(config: FlipConfig) {
		this.config = { ...config }
		if (!this.ready || this.disposed) {
			return
		}
		const dpr = Math.min(2, Math.max(1, config.dpr || 2))
		const w = Math.max(100, config.boardWidth)
		const h = Math.max(100, config.boardHeight)
		this.canvas.width = Math.round(w * dpr)
		this.canvas.height = Math.round(h * dpr)
		this.renderer.setPixelRatio(dpr)
		this.renderer.setSize(w, h, false)

		const halfFovRad = ((FOV_DEG / 2) * Math.PI) / 180
		const camZ = (h / 2) / Math.tan(halfFovRad)
		this.camera.aspect = w / h
		this.camera.position.set(0, 0, camZ)
		this.camera.far = camZ * 4
		this.camera.updateProjectionMatrix()

		this.clearTexCache()
		this.rebuildMeshes()
	}

	private buildMeshes() {
		const THREE = this.THREE
		const pw = this.config.pageWidth
		const ph = this.config.pageHeight
		const landscape = this.config.landscape

		// 1. 底层露出的下一页
		const underGeo = new THREE.PlaneGeometry(pw, ph, 1, 1)
		const underMat = new THREE.MeshBasicMaterial({ color: 0xffffff })
		this.underMesh = new THREE.Mesh(underGeo, underMat)
		this.underMesh.position.set(landscape ? pw / 2 : 0, 0, -0.8)
		this.scene.add(this.underMesh)

		// 2. 横屏左侧静止页
		const leftGeo = new THREE.PlaneGeometry(pw, ph, 1, 1)
		const leftMat = new THREE.MeshBasicMaterial({ color: 0xffffff })
		this.staticLeftMesh = new THREE.Mesh(leftGeo, leftMat)
		this.staticLeftMesh.position.set(-pw / 2, 0, -0.5)
		this.staticLeftMesh.visible = landscape
		this.scene.add(this.staticLeftMesh)

		// 3. 底页动态落影（随翻页前缘移动）
		const shadowTex = this.createShadowGradientTexture(false)
		const shadowGeo = new THREE.PlaneGeometry(86, ph, 1, 1)
		const shadowMat = new THREE.MeshBasicMaterial({
			map: shadowTex,
			transparent: true,
			opacity: 0,
			depthWrite: false
		})
		this.shadowMesh = new THREE.Mesh(shadowGeo, shadowMat)
		this.shadowMesh.position.set(0, 0, -0.4)
		this.scene.add(this.shadowMesh)

		// 4. 横屏左页被覆盖时的阴影
		const leftShadowTex = this.createShadowGradientTexture(true)
		const leftShadowGeo = new THREE.PlaneGeometry(pw * 0.65, ph, 1, 1)
		const leftShadowMat = new THREE.MeshBasicMaterial({
			map: leftShadowTex,
			transparent: true,
			opacity: 0,
			depthWrite: false
		})
		this.leftShadowMesh = new THREE.Mesh(leftShadowGeo, leftShadowMat)
		this.leftShadowMesh.position.set(-pw * 0.325, 0, -0.3)
		this.leftShadowMesh.visible = landscape
		this.scene.add(this.leftShadowMesh)

		// 5. 32x20 细分翻页曲面网格（正面 + 背面共享同一几何体）
		this.turningGeo = new THREE.PlaneGeometry(pw, ph, SEG_X, SEG_Y)
		const frontMat = new THREE.MeshLambertMaterial({
			color: 0xffffff,
			side: THREE.FrontSide
		})
		const backMat = new THREE.MeshLambertMaterial({
			color: 0xffffff,
			side: THREE.BackSide
		})
		this.frontMesh = new THREE.Mesh(this.turningGeo, frontMat)
		this.backMesh = new THREE.Mesh(this.turningGeo, backMat)
		this.scene.add(this.frontMesh)
		this.scene.add(this.backMesh)
	}

	private rebuildMeshes() {
		const meshes = [
			this.underMesh,
			this.staticLeftMesh,
			this.shadowMesh,
			this.leftShadowMesh,
			this.frontMesh,
			this.backMesh
		]
		for (let i = 0; i < meshes.length; i++) {
			const m = meshes[i]
			if (m != null) {
				this.scene.remove(m)
				if (m.geometry) {
					m.geometry.dispose()
				}
				if (m.material) {
					m.material.dispose()
				}
			}
		}
		this.buildMeshes()
	}

	private createShadowGradientTexture(reverse: boolean): any {
		const THREE = this.THREE
		const w = 64
		const data = new Uint8Array(w * 4)
		for (let x = 0; x < w; x++) {
			const u = x / (w - 1)
			const falloff = reverse ? Math.pow(u, 1.8) : Math.pow(1 - u, 1.8)
			const alpha = Math.round(falloff * 115)
			data[x * 4] = 0
			data[x * 4 + 1] = 0
			data[x * 4 + 2] = 0
			data[x * 4 + 3] = alpha
		}
		const tex = new THREE.DataTexture(data, w, 1, THREE.RGBAFormat)
		tex.minFilter = THREE.LinearFilter
		tex.magFilter = THREE.LinearFilter
		tex.needsUpdate = true
		return tex
	}

	private getOrCreateTexture(page: FlipPageData, flipX: boolean): any {
		const THREE = this.THREE
		const { pageWidth, pageHeight, fontSize, palette, dpr } = this.config
		const scale = Math.min(2, Math.max(1.25, dpr), 960 / Math.max(pageWidth, pageHeight))
		const cacheKey = [
			page.key,
			page.isEnd ? 'E' : 'T',
			flipX ? 'B' : 'F',
			palette.bg,
			fontSize,
			Math.round(pageWidth),
			Math.round(pageHeight)
		].join('|')

		const cached = this.texCache.get(cacheKey)
		if (cached != null) {
			return cached
		}

		const rgba = drawPageToRgba(page, pageWidth, pageHeight, fontSize, palette, scale)
		if (rgba == null) {
			return null
		}
		const tex = new THREE.DataTexture(rgba.data, rgba.width, rgba.height, THREE.RGBAFormat)
		tex.flipY = true
		tex.minFilter = THREE.LinearFilter
		tex.magFilter = THREE.LinearFilter
		if (flipX) {
			tex.wrapS = THREE.RepeatWrapping
			tex.repeat.x = -1
			tex.offset.x = 1
		}
		tex.needsUpdate = true

		if (this.texCache.size >= MAX_TEX_CACHE) {
			const oldestKey = this.texCache.keys().next().value
			if (oldestKey != null) {
				const oldTex = this.texCache.get(oldestKey)
				if (oldTex && typeof oldTex.dispose === 'function') {
					oldTex.dispose()
				}
				this.texCache.delete(oldestKey)
			}
		}
		this.texCache.set(cacheKey, tex)
		return tex
	}

	setPages(pages: FlipScenePages): boolean {
		if (!this.ready || this.disposed) {
			return false
		}
		const frontTex = this.getOrCreateTexture(pages.front, false)
		const backTex = this.getOrCreateTexture(pages.back, true)
		const underTex = this.getOrCreateTexture(pages.under, false)
		if (frontTex == null || backTex == null || underTex == null) {
			return false
		}
		this.frontMesh.material.map = frontTex
		this.frontMesh.material.needsUpdate = true
		this.backMesh.material.map = backTex
		this.backMesh.material.needsUpdate = true
		this.underMesh.material.map = underTex
		this.underMesh.material.needsUpdate = true

		if (this.config.landscape && pages.staticLeft != null) {
			const leftTex = this.getOrCreateTexture(pages.staticLeft, false)
			if (leftTex != null) {
				this.staticLeftMesh.material.map = leftTex
				this.staticLeftMesh.material.needsUpdate = true
				this.staticLeftMesh.visible = true
			}
		} else {
			this.staticLeftMesh.visible = false
		}
		return true
	}

	/**
	 * 实时更新拖动进度与手指纵向位置并立即渲染一帧（0 次 setData）。
	 */
	renderState(progress: number, originY: number) {
		if (!this.ready || this.disposed) {
			return
		}
		this.progress = Math.min(1, Math.max(0, progress))
		this.originY = Math.min(88, Math.max(12, originY))
		this.deformAndRender()
	}

	/**
	 * 以原生 60fps canvas.requestAnimationFrame 播放平滑翻页或回弹动画。
	 */
	animateTo(target: number, durationMs: number, onDone: () => void) {
		this.stopAnimation()
		if (!this.ready || this.disposed) {
			onDone()
			return
		}
		const startVal = this.progress
		const delta = target - startVal
		if (Math.abs(delta) < 0.004) {
			this.progress = target
			this.deformAndRender()
			onDone()
			return
		}
		this.animActive = true
		const startTime = Date.now()
		const scaledDuration = Math.max(140, Math.round(durationMs * Math.max(0.38, Math.abs(delta))))
		const raf = typeof this.canvas.requestAnimationFrame === 'function'
			? (cb: () => void) => this.canvas.requestAnimationFrame(cb)
			: (cb: () => void) => setTimeout(cb, 16) as unknown as number

		const step = () => {
			if (!this.animActive || this.disposed) {
				return
			}
			const elapsed = Date.now() - startTime
			const raw = Math.min(1, elapsed / scaledDuration)
			// easeOutQuart：起手干脆，落纸轻柔无回弹抖动
			const eased = 1 - Math.pow(1 - raw, 4)
			this.progress = startVal + delta * eased
			this.deformAndRender()
			if (raw >= 1) {
				this.animActive = false
				this.animFrameId = null
				onDone()
				return
			}
			this.animFrameId = raf(step)
		}
		this.animFrameId = raf(step)
	}

	stopAnimation() {
		this.animActive = false
		if (this.animFrameId != null) {
			if (typeof this.canvas.cancelAnimationFrame === 'function') {
				this.canvas.cancelAnimationFrame(this.animFrameId)
			} else {
				clearTimeout(this.animFrameId)
			}
			this.animFrameId = null
		}
	}

	private deformAndRender() {
		const pw = this.config.pageWidth
		const ph = this.config.pageHeight
		const landscape = this.config.landscape
		const t = this.progress
		const wave = Math.sin(Math.PI * t)

		// GL 坐标系：Y 向上为正，所以将屏幕 originY(上0~下100) 转为 fy(下0~上1)
		const fy = 1 - this.originY / 100
		const pivotX = landscape ? 0 : -pw / 2
		const du = pw / SEG_X

		const posAttr = this.turningGeo.attributes.position
		const arr = posAttr.array
		let maxEdgeX = pivotX

		// PlaneGeometry 顶点按行（顶部 iy=0 -> 底部 iy=SEG_Y）逐列（ix=0 -> ix=SEG_X）排列
		for (let iy = 0; iy <= SEG_Y; iy++) {
			const v = 1 - iy / SEG_Y // 1=顶, 0=底
			const baseY = (v - 0.5) * ph
			const dy = v - fy
			// 离手指纵向位置越近，卷曲启动越早、弯曲弧度越大（模拟圆锥体软纸）
			const verticalLead = Math.max(0, 1 - Math.abs(dy) * 1.15)
			const rowCurlRad = (0.56 + 0.36 * verticalLead) * wave

			let cumX = pivotX
			let cumZ = 0.2

			for (let ix = 0; ix <= SEG_X; ix++) {
				const u = ix / SEG_X
				const idx = (iy * (SEG_X + 1) + ix) * 3

				// 软纸张力微收：靠近卷起角有轻微向内拉扯感
				const yPull = -dy * wave * u * 8.5
				arr[idx] = cumX
				arr[idx + 1] = baseY + yPull
				arr[idx + 2] = cumZ

				if (ix === SEG_X && iy === Math.round(SEG_Y * (1 - fy))) {
					maxEdgeX = cumX
				}

				if (ix < SEG_X) {
					const uMid = (ix + 0.5) / SEG_X
					const theta = Math.max(-Math.PI, -Math.PI * t - rowCurlRad * Math.pow(uMid, 1.5))
					cumX += du * Math.cos(theta)
					cumZ += -du * Math.sin(theta)
				}
			}
		}

		posAttr.needsUpdate = true
		this.turningGeo.computeVertexNormals()

		// 更新底页动态阴影位置与透明度
		if (this.shadowMesh != null) {
			const shadowX = Math.max(pivotX, Math.min(pivotX + pw, maxEdgeX))
			this.shadowMesh.position.x = shadowX + 24
			this.shadowMesh.material.opacity = t < 0.72 ? wave * 0.58 : Math.max(0, (1 - t) / 0.28) * 0.32
		}

		// 更新横屏左页被覆盖时的阴影
		if (this.leftShadowMesh != null && landscape) {
			this.leftShadowMesh.material.opacity = t > 0.35 ? wave * 0.45 : 0
		}

		this.renderer.render(this.scene, this.camera)
	}

	clearTexCache() {
		this.texCache.forEach((tex) => {
			if (tex && typeof tex.dispose === 'function') {
				tex.dispose()
			}
		})
		this.texCache.clear()
	}

	dispose() {
		this.stopAnimation()
		this.disposed = true
		this.ready = false
		this.clearTexCache()
		if (this.renderer && typeof this.renderer.dispose === 'function') {
			this.renderer.dispose()
		}
	}
}
