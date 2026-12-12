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
	// 纸面左右内边距与顶部内边距：让纸张铺满全屏的同时文字不贴边
	// 翻页纹理倍率（由用户画质设置决定），越高越清晰、内存与生成耗时越大
	renderScale?: number
	padX?: number
	padTop?: number
	palette: FlipThemePalette
}

import { createScopedThreejs } from 'threejs-miniprogram'

const SEG_X = 32
const SEG_Y = 20
const FOV_DEG = 32
// 同时驻留 5 张页纹理：一次翻页最多用到 4 张（正/背/底/左页），留 1 张给下一次翻页复用
const MAX_TEX_CACHE = 5
// 纹理长边上限：真机普遍支持 4096，3072 可覆盖高刷 3x 全面屏实现 1:1 物理像素渲染（仍受设备 maxTextureSize 约束）
const MAX_TEX_SIZE = 3072
// 纸面纹理放大上限（最高 3x 视网膜屏 1:1 清晰度）
const MAX_TEX_SCALE = 3

const PAGE_VERTEX_SHADER = `
varying vec2 vUv;
varying vec3 vNrm;

void main() {
	vUv = uv;
	vNrm = normalize(normalMatrix * normal);
	gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}
`

// 纸张着色：法线明暗 + 卷边高光 + 外缘透光 + 弯曲态纸纤维颗粒（平坦态严格保持 1.0 无色差无噪点）
const PAGE_FRAGMENT_SHADER = `
uniform sampler2D uMap;
uniform sampler2D uNoise;
uniform float uWave;
uniform float uBack;
uniform float uNight;
uniform float uGrain;

varying vec2 vUv;
varying vec3 vNrm;

void main() {
	vec4 tex = texture2D(uMap, vUv);
	vec3 color = tex.rgb;

	// 背面法线朝外，翻转后朝镜头，取反后光照才连续
	vec3 n = normalize(vNrm);
	if (uBack > 0.5) {
		n = -n;
	}

	// 主光来自右上前方；平坦态(uWave=0)严格归一到 1.0，起止瞬间与 DOM 页面完全一致不闪
	vec3 L = normalize(vec3(0.42, 0.34, 0.84));
	float diff = clamp(dot(n, L), 0.0, 1.0);
	float lit = 1.0 + (diff - L.z) * 0.42 * uWave;

	// 法线越偏离镜头说明越贴近卷边：卷峰提亮、折谷压低
	float tilt = 1.0 - clamp(abs(n.z), 0.0, 1.0);
	float crest = smoothstep(0.12, 0.52, tilt) * (1.0 - smoothstep(0.74, 0.98, tilt));
	float bleed = smoothstep(0.68, 1.0, tilt);
	lit += crest * uWave * (uBack > 0.5 ? 0.05 : 0.16);
	lit -= bleed * uWave * (uBack > 0.5 ? 0.0 : 0.10);

	// 纸张外缘透光：薄纸翻起时边缘会被光透亮
	float rim = smoothstep(0.90, 1.0, vUv.x);
	lit += rim * uWave * (uBack > 0.5 ? 0.05 : 0.12);

	// 纸纤维颗粒仅在纸面弯曲时微弱浮现，避免平坦态文字与背景发花发糊
	float grain = texture2D(uNoise, vUv * vec2(64.0, 132.0)).r;
	lit += (grain - 0.5) * uGrain * uWave;

	color *= lit;
	color *= mix(1.0, 0.96, uNight * uWave);

	gl_FragColor = vec4(color, tex.a);
}
`

// 背面镜像：WebGL1 下非 2 的幂纹理不能开 RepeatWrapping，直接在像素数据上水平翻转
function mirrorRgbaHorizontal(src: any, width: number, height: number): Uint8Array {
	const out = new Uint8Array(src.length)
	const stride = width * 4
	for (let y = 0; y < height; y++) {
		const rowStart = y * stride
		for (let x = 0; x < width; x++) {
			const from = rowStart + x * 4
			const to = rowStart + (width - 1 - x) * 4
			out[to] = src[from]
			out[to + 1] = src[from + 1]
			out[to + 2] = src[from + 2]
			out[to + 3] = src[from + 3]
		}
	}
	return out
}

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

// 模拟 CSS text-align: justify，使非末行两端与 DOM 排版像素对齐
function drawJustifiedLine(ctx: any, line: string, x: number, yCenter: number, maxLineW: number) {
	const chars = Array.from(line)
	if (chars.length <= 1) {
		ctx.fillText(line, x, yCenter)
		return
	}
	const rawW = ctx.measureText(line).width
	const extra = maxLineW - rawW
	// 行尾余白很小或异常大时直接左对齐，避免极端拉伸
	if (extra <= 0.5 || extra > maxLineW * 0.28) {
		ctx.fillText(line, x, yCenter)
		return
	}
	const gap = extra / (chars.length - 1)
	let curX = x
	for (let i = 0; i < chars.length; i++) {
		const ch = chars[i]
		ctx.fillText(ch, curX, yCenter)
		curX += ctx.measureText(ch).width + gap
	}
}

function drawPageToRgba(
	page: FlipPageData,
	pageW: number,
	pageH: number,
	fontSize: number,
	palette: FlipThemePalette,
	scale: number,
	padX: number,
	padTop: number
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
		ctx.font = '400 13px "Noto Serif SC", "Source Han Serif SC", "Songti SC", "STSong", serif'
		ctx.textAlign = 'center'
		ctx.textBaseline = 'middle'
		ctx.fillText('— 本章完 —', pageW / 2, pageH * 0.44)
	} else if (page.paragraphs.length > 0) {
		const lineHeight = fontSize + 13
		const paragraphGap = 16
		const maxLineW = pageW - 2 * padX
		ctx.fillStyle = palette.text
		// 与 App.vue .gs-serif 字体栈保持完全一致，避免字宽差异导致换行错位
		ctx.font = '400 ' + fontSize + 'px "Noto Serif SC", "Source Han Serif SC", "Songti SC", "STSong", serif'
		ctx.textAlign = 'left'
		// 用 middle 基线绘制在 y + lineHeight/2，精确对齐 CSS line-height 的上下半行距(half-leading)
		ctx.textBaseline = 'middle'

		let y = padTop
		for (let p = 0; p < page.paragraphs.length; p++) {
			const text = page.paragraphs[p]
			let line = ''
			for (let idx = 0; idx < text.length; idx++) {
				const ch = text[idx]
				const test = line + ch
				if (line.length > 0 && ctx.measureText(test).width > maxLineW) {
					// 与 DOM 一致：不做两端对齐，避免浏览器标点压缩造成的字距差异
					ctx.fillText(line, padX, y + lineHeight * 0.5)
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
				ctx.fillText(line, padX, y + lineHeight * 0.5)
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
	private maxTexSize = 960
	private noiseTex: any = null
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

			const dpr = Math.min(3, Math.max(1, this.config.dpr || 2))
			const w = Math.max(100, this.config.boardWidth)
			const h = Math.max(100, this.config.boardHeight)

			this.canvas.width = Math.round(w * dpr)
			this.canvas.height = Math.round(h * dpr)

			const renderer = new THREE.WebGLRenderer({
				canvas: this.canvas,
				antialias: true,
				alpha: true,
				// 小程序 canvas 合成时不做预乘，避免透明区域在翻页瞬间泛白
				premultipliedAlpha: false
			})
			renderer.setPixelRatio(dpr)
			renderer.setSize(w, h, false)
			renderer.setClearColor(0x000000, 0)
			this.renderer = renderer
			// 纹理长边不超过设备上限，避免开发者工具（maxTextureSize 偏小）报 Image too big
			const maxTextureSize = renderer.capabilities == null ? 2048 : (renderer.capabilities.maxTextureSize || 2048)
			this.maxTexSize = Math.min(MAX_TEX_SIZE, maxTextureSize)
			this.noiseTex = this.createPaperNoiseTexture()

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
		const dpr = Math.min(3, Math.max(1, config.dpr || 2))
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
		const halfGap = landscape ? 13 : 0

		// 1. 底层露出的下一页（紧贴 z=0 像素平面，消除透视微缩导致的双线性插值发虚）
		const underGeo = new THREE.PlaneBufferGeometry(pw, ph, 1, 1)
		const underMat = new THREE.MeshBasicMaterial({ color: 0xffffff })
		this.underMesh = new THREE.Mesh(underGeo, underMat)
		this.underMesh.position.set(landscape ? pw / 2 + halfGap : 0, 0, -0.02)
		this.scene.add(this.underMesh)

		// 2. 横屏左侧静止页（与 DOM .book-under 左右贴边布局精确对齐）
		const leftGeo = new THREE.PlaneBufferGeometry(pw, ph, 1, 1)
		const leftMat = new THREE.MeshBasicMaterial({ color: 0xffffff })
		this.staticLeftMesh = new THREE.Mesh(leftGeo, leftMat)
		this.staticLeftMesh.position.set(-(pw / 2 + halfGap), 0, -0.015)
		this.staticLeftMesh.visible = landscape
		this.scene.add(this.staticLeftMesh)

		// 3. 底页动态落影（随翻页前缘移动）
		const shadowTex = this.createShadowGradientTexture(false)
		const shadowGeo = new THREE.PlaneBufferGeometry(86, ph, 1, 1)
		const shadowMat = new THREE.MeshBasicMaterial({
			map: shadowTex,
			transparent: true,
			opacity: 0,
			depthWrite: false
		})
		this.shadowMesh = new THREE.Mesh(shadowGeo, shadowMat)
		this.shadowMesh.position.set(0, 0, -0.01)
		this.scene.add(this.shadowMesh)

		// 4. 横屏左页被覆盖时的阴影
		const leftShadowTex = this.createShadowGradientTexture(true)
		const leftShadowGeo = new THREE.PlaneBufferGeometry(pw * 0.65, ph, 1, 1)
		const leftShadowMat = new THREE.MeshBasicMaterial({
			map: leftShadowTex,
			transparent: true,
			opacity: 0,
			depthWrite: false
		})
		this.leftShadowMesh = new THREE.Mesh(leftShadowGeo, leftShadowMat)
		this.leftShadowMesh.position.set(-(pw * 0.325 + halfGap), 0, -0.008)
		this.leftShadowMesh.visible = landscape
		this.scene.add(this.leftShadowMesh)

		// 5. 32x20 细分翻页曲面网格（正面 + 背面共享同一几何体）
		this.turningGeo = new THREE.PlaneBufferGeometry(pw, ph, SEG_X, SEG_Y)
		this.frontMesh = new THREE.Mesh(this.turningGeo, this.createPageMaterial(0))
		this.backMesh = new THREE.Mesh(this.turningGeo, this.createPageMaterial(1))
		this.scene.add(this.frontMesh)
		this.scene.add(this.backMesh)
	}

	private createPageMaterial(back: number): any {
		const THREE = this.THREE
		return new THREE.ShaderMaterial({
			uniforms: {
				uMap: { value: null },
				uNoise: { value: this.noiseTex },
				uWave: { value: 0 },
				uBack: { value: back },
				uNight: { value: this.config.palette.isNight ? 1 : 0 },
				uGrain: { value: 0.04 }
			},
			vertexShader: PAGE_VERTEX_SHADER,
			fragmentShader: PAGE_FRAGMENT_SHADER,
			side: back === 1 ? THREE.BackSide : THREE.FrontSide
		})
	}

	// 64x64 可平铺的纸纤维噪点：三种频率叠加，避免规则网格感
	private createPaperNoiseTexture(): any {
		const THREE = this.THREE
		const size = 64
		const data = new Uint8Array(size * size * 4)
		let seed = 20240101
		const rand = () => {
			seed = (seed * 1664525 + 1013904223) & 0x7fffffff
			return seed / 0x7fffffff
		}
		for (let i = 0; i < size * size; i++) {
			const v = 0.5 * rand() + 0.32 * rand() + 0.18 * rand()
			const g = Math.round(70 + v * 120)
			data[i * 4] = g
			data[i * 4 + 1] = g
			data[i * 4 + 2] = g
			data[i * 4 + 3] = 255
		}
		const tex = new THREE.DataTexture(data, size, size, THREE.RGBAFormat)
		tex.wrapS = THREE.RepeatWrapping
		tex.wrapT = THREE.RepeatWrapping
		tex.minFilter = THREE.LinearFilter
		tex.magFilter = THREE.LinearFilter
		tex.generateMipmaps = false
		tex.needsUpdate = true
		return tex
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
		const longEdge = Math.max(pageWidth, pageHeight)
		const capBySize = this.maxTexSize / longEdge
		const safeDpr = typeof dpr === 'number' && isFinite(dpr) && dpr > 0 ? dpr : 2
		const userQuality = typeof this.config.renderScale === 'number' && this.config.renderScale > 0 ? this.config.renderScale : 2
		// 默认「高清(2)」在 3x 视网膜屏自动匹配原生 dpr 实现 1:1 物理像素渲染；「标准(1.5)」保持省电，「极清(3)」强制 3x
		const targetScale = userQuality >= 2 && userQuality < 3 ? Math.max(userQuality, safeDpr) : userQuality
		const scale = Math.max(0.5, Math.min(MAX_TEX_SCALE, targetScale, capBySize))
		const cacheKey = [
			page.key,
			page.isEnd ? 'E' : 'T',
			flipX ? 'B' : 'F',
			palette.bg,
			fontSize,
			scale.toFixed(2),
			Math.round(pageWidth),
			Math.round(pageHeight)
		].join('|')

		const cached = this.texCache.get(cacheKey)
		if (cached != null) {
			return cached
		}

		const rgba = drawPageToRgba(page, pageWidth, pageHeight, fontSize, palette, scale, this.config.padX || 0, this.config.padTop || 0)
		if (rgba == null) {
			return null
		}
		const pixels = flipX ? mirrorRgbaHorizontal(rgba.data, rgba.width, rgba.height) : rgba.data
		const tex = new THREE.DataTexture(pixels, rgba.width, rgba.height, THREE.RGBAFormat)
		tex.flipY = true
		tex.wrapS = THREE.ClampToEdgeWrapping
		tex.wrapT = THREE.ClampToEdgeWrapping
		tex.minFilter = THREE.LinearFilter
		tex.magFilter = THREE.LinearFilter
		tex.generateMipmaps = false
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
		this.frontMesh.material.uniforms.uMap.value = frontTex
		this.backMesh.material.uniforms.uMap.value = backTex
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
	 * 以原生 canvas.requestAnimationFrame 跟随屏幕最高刷新率（60/90/120Hz）播放平滑翻页或回弹动画。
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
		const perf: any = (globalThis as any).performance
		const nowMs = () => (perf != null && typeof perf.now === 'function' ? perf.now() : Date.now())
		const startTime = nowMs()
		const scaledDuration = Math.max(140, Math.round(durationMs * Math.max(0.38, Math.abs(delta))))
		const raf = typeof this.canvas.requestAnimationFrame === 'function'
			? (cb: () => void) => this.canvas.requestAnimationFrame(cb)
			: (cb: () => void) => setTimeout(cb, 16) as unknown as number

		const step = () => {
			if (!this.animActive || this.disposed) {
				return
			}
			const elapsed = nowMs() - startTime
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
		const halfGap = landscape ? 13 : 0
		const t = this.progress
		const wave = Math.sin(Math.PI * t)
		const night = this.config.palette.isNight ? 1 : 0
		const frontUniforms = this.frontMesh.material.uniforms
		const backUniforms = this.backMesh.material.uniforms
		frontUniforms.uWave.value = wave
		frontUniforms.uNight.value = night
		backUniforms.uWave.value = wave
		backUniforms.uNight.value = night

		// GL 坐标系：Y 向上为正，所以将屏幕 originY(上0~下100) 转为 fy(下0~上1)
		const fy = 1 - this.originY / 100
		// 横屏起止对齐左右贴边（+13px -> -13px），翻到中点正好经过书脊中心 x=0
		const pivotX = landscape ? halfGap * (1 - 2 * t) : -pw / 2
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
			// 平坦态(wave=0)严格落在 z=0 平面，与屏幕 1:1 像素对齐无透视微缩发虚
			let cumZ = wave * 0.15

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
		if (this.noiseTex != null && typeof this.noiseTex.dispose === 'function') {
			this.noiseTex.dispose()
			this.noiseTex = null
		}
		if (this.renderer && typeof this.renderer.dispose === 'function') {
			this.renderer.dispose()
		}
	}
}
