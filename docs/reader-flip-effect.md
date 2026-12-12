# 阅读页翻页效果说明（交接文档）

本文描述小程序阅读页「翻页模式」期望达到的效果、当前实现方式、已知不足和改进建议。
接手方（Gemini）请先通读本文，再改 `Gleaned_Shadows_User/src/pages/reader/reader.vue`。

## 一、期望效果

### 1. 竖屏（单页）

- 一屏一页，内容按真实渲染高度分页，不允许出现「只显示几行」或内容被裁剪。
- **手指按下的位置决定翻起位置**：按在页面上半部分，纸张从上方先卷起；按在下半部分，从下方先卷起。
- **纸张必须是软的**：翻起过程中纸张有弯曲、卷边、光影变化，不能像一块硬板绕轴旋转。
- 手指向左拖动时纸张跟手翻起（实时跟随，不松手也要动），松手后：
  - 位移超过约 22% 屏宽或翻页进度超过 0.28 → 翻过去；
  - 否则回弹到原位。
- 翻起的那张纸背面显示下一页内容（双面渲染），翻过去后无缝接上。
- 点击屏幕右侧 1/3 翻下一页（播放完整翻页动画），左侧 1/3 上一页，中间呼出/收起工具栏。

### 2. 横屏（双页 + 线圈装订）

- 左右两页并排，中间是**竖着的书脊**。
- 书脊上有一列**竖向排列的铁圈**（线圈本 / 日历本 / 日记本风格），从页顶到页底均布，环口跨在中缝上。
- **翻页必须绕中缝（铁圈所在的那条竖线）翻**：右页绕中缝翻到左边，左页保持不动；翻过去后，新一屏的左页 = 原右页，右页 = 下一屏右页。
- 左页在翻页过程中不能突然消失，应随翻页进度自然让位。
- 铁圈层级在纸张之上，纸页从铁圈下方穿过。

### 3. 排版

- 分页依据真实文本渲染高度（不是按字数估算），字号变大/横竖屏切换后自动重新分页。
- 横屏两页内容连续（左页读完接右页）。
- 章节最后一屏显示「本章完」和上一章/下一章按钮。

### 4. 交互（已修复，勿回退）

- 顶部返回、目录、底部工具栏（字号/主题/翻页/屏幕切换）必须可点击。
- 设置面板展开时点击面板外区域：只关闭面板，**不能触发翻页**。
- 目录展开时点外部关闭目录，点目录内的章节正常跳转。
- 不能用 `@touchstart.stop` / `@touchend.stop` 拦截工具栏触摸（小程序会编译成 catchtouchend，导致按钮 tap 失效）；应通过触摸坐标判断是否落在顶部/底部交互区内。

### 5. 主题

- 纸白 / 月光 / 夜间三套主题，纸张底色随主题变化（`vars.bg`），文字颜色对应调整。

## 二、当前实现

文件：`Gleaned_Shadows_User/src/pages/reader/reader.vue`

### 模板结构（翻页模式）

```
.reader-pager（fixed 全屏，绑 touchstart/move/end）
└── .book-stage
    └── .book-board（宽=两页+中缝，高=可用高度）
        ├── .book-rings（横屏，竖向铁圈，12 个 .book-ring）
        ├── .book-spine（横屏，中缝阴影渐变）
        ├── .book-under（下一屏，翻页时露出）
        ├── .book-static-left（横屏当前左页，翻页时淡出）
        ├── .book-sheet（翻起的那张纸）
        │   ├── .book-front（当前页/横屏右页）+ .book-curl（卷曲光影）
        │   ├── .book-fold（右缘折边，多转一个角度）
        │   └── .book-back（rotateY(180deg)，下一屏内容）
        └── .book-end（本章完）
.pager-measure（隐藏测量层，宽度=单页内容宽）
```

### 关键脚本

- `measurePager(retry)`：`uni.createSelectorQuery()` 量 `.measure-paragraph` 每段高度，按 `pagerUsable` 切页；失败重试 3 次（间隔 120ms）。
- `refreshPagerSize()`：从 `getSystemInfoSync` / `onWindowResize` 取窗口尺寸，计算 `landscape`、`pagerUsable`。
- `sheetStyle`：`perspective(1700px) rotateY(-180deg * progress) rotateX(tilt) skewY(-wave*2.4deg) scale(1-wave*0.014)`，`transform-origin: 0% <手指y>%`（竖屏书脊 / 横屏中缝都是纸张左边缘）。
- `foldStyle`：右缘 24% 宽折边，`rotateY(-wave*34deg)`，`transform-origin: 0% 50%`。
- `curlStyle`：卷曲光影层透明度 = `sin(π * progress) * 0.9`。
- `completeFlip()` / `cancelFlip()`：动画 0.5s / 0.32s。
- `selectOrientation(value)`：`uni.setPageOrientation({ value })`（auto / portrait / landscape）。

### 相关文件

- `src/stores/reader.ts`：`mode`（scroll / page）、`fontSize`、`theme`，持久化到 storage。
- `src/common/storage.ts`、`src/common/types.ts`：设置结构与默认值。
- `src/pages.json`：reader 页面 `"pageOrientation": "auto"`。

## 三、已知不足（需要完善的重点）

1. **纸张不够软**：CSS 3D 只能做「折边 + 倾斜」的近似，没有真正的曲面卷曲；折边角度固定，放大看是硬折角。
2. 手指 y 只影响旋转轴心，没有影响卷起幅度/弧面形状。
3. 折边层只是把右缘内容多转 34°，与主体之间仍可能是硬接缝。
4. 横屏章节页数为奇数时，最后一屏右页为空（可在完页前补空白页或让右页显示「本章完」）。
5. 无翻页音效、无触感反馈（可选）。
6. 横屏翻页的「左页让位」是透明度渐变，不是物理翻页；如果追求真实，应把左页也做成被翻过纸张覆盖的效果。

## 四、建议实现路线

### 方案 A：多段折带（改动最小，推荐先试）

把 `.book-front` 横向切成 8~12 条窄带，每条按到手指位置的距离设置递增的 `rotateY` 角度（越靠近翻起边缘角度越大），形成弧形卷曲；每条叠加轻微 `translateZ` 和渐变阴影，接缝用 1px 重叠避免缝隙。仍复用现有分页与手势逻辑，只替换渲染层。

### 方案 B：Canvas 卷曲（最真实，成本最高）

`canvas type="2d"` 绘制当前页与下一页，用贝塞尔曲线计算卷曲区域，做裁剪 + 渐变 + 阴影；需要把文字排版到 canvas（逐字测量换行），与现有 DOM 分页测量逻辑要重写。

### 方案 C：图片化卷曲（折中）

把当前页用 `canvas` 或离屏渲染成图片，仅对图片做卷曲着色（阴影/高光/裁剪），文字仍由 DOM 渲染。卷曲视觉接近方案 B，但翻页瞬间可能出现文字与图片的重影。

## 五、可调参数（当前值）

| 参数 | 当前值 | 位置 |
| --- | --- | --- |
| 透视距离 | 1700px | `sheetStyle` |
| 翻页旋转 | rotateY 0 → -180deg | `sheetStyle` |
| 倾斜 | rotateX ±10deg × wave | `sheetStyle` |
| 扭曲 | skewY -2.4deg × wave | `sheetStyle` |
| 缩放 | scale 1 - 0.014 × wave | `sheetStyle` |
| 折边宽度 | 单页宽 × 0.24 | `foldStyle` |
| 折边角度 | -34deg × wave | `foldStyle` |
| 翻页阈值 | 22% 屏宽 / 0.28 进度 | `onPagerTouchEnd` |
| 动画时长 | 翻页 0.5s，回弹 0.32s | `completeFlip` / `cancelFlip` |
| 铁圈数量 | 12 个 | `ringList` |

## 六、验收标准

1. 竖屏手指按在不同高度，翻起位置跟随手指；拖动过程中纸张有可见卷边与光影，不是硬板旋转。
2. 横屏铁圈沿中缝竖排，翻页绕中缝发生，左页不出现跳动或提前消失。
3. 任意字号、任意章节长度下，一页内容完整显示，无裁剪、无「只显示几行」。
4. 顶部返回、目录、底部所有按钮可点击；点面板外只关闭面板，不翻页。
5. 横竖屏切换（手动/自动）后自动重新分页，页码正确。
