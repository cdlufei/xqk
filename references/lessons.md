# 实战踩坑速查（三张已上线卡的经验）

## 工程与目录

- 卡片工程统一放在 `C:\Users\cdfei\Desktop\work\兴趣卡\`（用户 2026-12-24 从 Claw 目录移过来的），每张卡一个子目录：`card-first` 神配音擂台、`card-draw` 离谱接龙画、`card-mouth` AI 嘴硬王挑战。新卡在同一个父目录下用英文 slug 建目录。
- 本地目录与线上项目 ID 的绑定写在 `.dycard/project.json`，不会推错。改动流程固定：`pull`（若网页端改过先拉）→ 本地改 → `verify` → `push` → 浏览器预览截图验收。
- 本地源码是 `.tsx/.ts`，Windows 双击打不开是没关联编辑器，不是坏了；用记事本或 VS Code 打开。`src/index.html` 是构建用模板，单独双击必然白屏，看效果只用 `interest-card-cli browser`。
- 账号最多 2 个已发布项目名额，满了会返回 `CARD_CREATE_NOT_ALLOWED`，需要用户在创作者中心删掉旧项目。

## 纯前端模板的能力边界

- `create --blank` 新建的模板默认无服务端。AI、语音、联网对战、观众投票只能本地规则/随机模拟；向用户交付时要如实说明。
- Canvas 导出图片：抖音兴趣卡没有 `canvasToTempFilePath`，回调永远不返回。正确路径是 `canvas.toDataURL('image/png')` → 用运行时原生 `tt.getFileSystemManager().writeFile` 写 base64 到 `USER_DATA_PATH` → `tt.saveImageToPhotosAlbum`；失败退 `tt.previewImage` 长按保存；再失败复制分享文案。
- 检测小程序运行时不要用 `globalThis.tt`（H5 预览里 `globalThis` 可能取不到），改用 `typeof tt !== 'undefined'` 配合 `declare const tt: any`；优先调运行时原生接口而不是 Taro 包装层，Taro 在抖音端不一定包装了这些方法，容易误入浏览器 `document` 分支。
- Taro 的 TS 工程里 `savePoster` 这类异步导出要加防连点锁和超时兜底，否则失败时按钮无反馈。

## 交互与样式

- Tailwind 渐变类在预览里不生效，改在 `src/app.css` 写自定义渐变类。
- 触摸/点击坐标：Taro H5 里 `touch.x/touch.y` 是画板相对坐标，要优先读 `clientX/clientY`，回退 `rect.left + touch.x`，否则落点全冲左上角。
- 倒计时与手动提交可能同时触发，用 `useRef` 做提交锁，避免同一轮重复记分。
- 结算页内容多时压缩间距字号进一屏；进入结算页先 `Taro.pageScrollTo({ scrollTop: 0 })`，否则沿用上一屏滚动位置导致标题被导航栏盖住。
- 提示条用 `fixed` 定位（如 `fixed left-5 right-5 top-24 z-50`），时长约 2.4 秒，否则在长页面里看不到。

## 图标与封面

- 封面中文不要用 `cover anchor` 生成图（它不渲染中文），它只用来取安全区；封面用本地 PIL 画（见 `scripts/make_assets.py`）。
- 封面发布后锁定，`cover save` 返回 `CARD_COVER_LOCKED_AFTER_PUBLISH`，只能交付本地文件并提醒用户；图标和发布文案发布后仍可改。

## 审核与文案

- 禁止：感叹号、极限词、联系方式、导流、站外账号、emoji、引号以外的花哨符号。
- 图标不放小字；封面所有元素落在安全区 y=240..1680 内。
- 主题先过准入红线（见 `references/ideas.md`），过了再动手。
