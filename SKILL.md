---
name: 陆师兄兴趣卡
description: 抖音兴趣卡从零到交付的一站式流程（陆师兄版）。用户说做一张兴趣卡、做抖音兴趣卡、兴趣卡制作、想做张卡、改兴趣卡时使用：第一步检查并安装 interest-card-cli，第二步引导用户登录连接抖音创作者中心，第三步问用户想做什么、没想法时推荐创意，第四步新建或拉取工程并完成玩法与落地页，第五步校验推送并预览验收，第六步一并生成交付作品标题、作品描述、200x200 作品图标、1080x1920 作品主图。触发词：兴趣卡、抖音兴趣卡、做一张卡、陆师兄兴趣卡、个人页作品。
agent_created: true
---

# 陆师兄兴趣卡

把一张抖音兴趣卡从「什么都没有」做到「能发布」，最后四件套一起交付：**作品标题、作品描述、作品图标、作品主图**。

## 总流程

| 步骤 | 做什么 | 参考 |
| --- | --- | --- |
| 1 | 检查 / 安装 `interest-card-cli` | `references/cli-setup.md` 第一节 |
| 2 | 引导登录抖音创作者中心 | `references/cli-setup.md` 第二节 |
| 3 | 问用户想做什么，没想法就推荐 | `references/ideas.md` |
| 4 | 新建 / 拉取工程，做玩法与落地页 | 官方入口 skill + 工程内 skill（见下） |
| 5 | `verify` → `push` → 浏览器预览逐屏截图 | 官方入口 skill |
| 6 | 生成并交付四件套物料 | `references/assets.md`、`scripts/make_assets.py` |
| 7 | 发布（用户要求时） | 官方 `references/publish.md` |

## 第一步 安装 CLI

1. 先跑 `interest-card-cli --version`。有版本号就不重装，改跑 `interest-card-cli upgrade --check --json`，有更新就 `interest-card-cli upgrade --json`。
2. 没有命令就执行：

   ```sh
   npx -y --registry https://registry.npmjs.org/ --@open-dy:registry=https://registry.npmjs.org/ @open-dy/interest-card-cli@beta install --skip-login --json
   ```

   返回 `ok: true` 时记下 `data.entrySkill`（官方入口 skill 路径）；失败且带 `error.details.installCommand` 时，把那条命令原样发给用户，让他在自己终端执行。
3. 环境要求 Node.js 22 及以上。细节与报错处理见 `references/cli-setup.md`。

## 第二步 连接账号

执行 `interest-card-cli login --json`：

- 已登录（`ok: true`、无 `awaiting_*`）→ 进第三步。
- `awaiting_authorization` → 把 `data.userMessage` **一字不改**作为本轮最终回复发给用户（内含 `https://creator.douyin.com/` 授权链接），并附过期时间 `data.expiresAtText`。命令工具支持后台运行并在结束时叫醒（Bash 用 `run_in_background`）时，后台启动 `interest-card-cli login --wait --link-sent --json` 后立刻结束本轮，等通知再继续。
- 用户明确要扫码才用 `login --qr --json`，发 `data.qrImagePath` 这张 PNG。
- 永远不要索要或读取 Cookie。用户说「没看到授权弹窗」时，请他在同一个已登录的浏览器里再开一次链接。

## 第三步 问想做什么

1. `interest-card-cli list --json`，把最多 10 张卡按 `1. [名称](url)（更新时间）` 的 Markdown 编号列表发给用户（不要放代码块）。
2. 问用户想做什么卡；也可以接着改他选中的旧卡。
3. 用户说「没想法 / 你推荐 / 随便」→ 从 `references/ideas.md` 的推荐库里挑 3 个方向，每个两三句话说清玩法和爽点，让他选或换一批。库里前三张是已验证的成品，可直接引用。
4. 用户说的方向先过准入红线（金融、医疗、K12、交友、玄学、赌博、导流等不做），命中就直接说明不支持并建议换方向。

## 第四步 制作

规则以官方入口 skill（`data.entrySkill` 指向的 `douyin-interest-card-cli/SKILL.md`）和工程内 `.agents/skills` 为准，这里只列本流程必须记住的点：

1. 新卡：`interest-card-cli create --blank --json`（不要用 `create "<需求>"`，已停用）→ `pull <projectId> <目录> --json` → 立刻 `rename --name "<中文名>" --json`。
2. 工程目录统一放 `C:\Users\cdfei\Desktop\work\兴趣卡\<英文slug>`，与已有三张卡同层。
3. 改旧卡：先 `pull`，再改本地，`verify` → `push`。
4. 写入/修改 `create`、`pull`、`push` 时带 `--caller-agent=workbuddy --caller-model=<模型>`。
5. 纯前端模板没有服务端：AI、配音、联网对战、投票都按本地规则模拟，交付时要如实说明；用户要真实联网或真实模型时，先确认能换成允许服务端的工程形态。
6. 开发与交互上的坑（Canvas 导出、渐变类、触摸坐标、滚动残留等）见 `references/lessons.md`，动手前扫一眼能少踩坑。

## 第五步 验收

`interest-card-cli verify --json` 全过 → `push` → `interest-card-cli browser open --page landing` + `browser run --steps <步骤json>` 逐屏截图，用看图工具确认每个状态、每个按钮都有可见反馈。未通过不改就交付。

## 第六步 交付四件套（不许省）

每张卡做完，四样必须一起发出来：

1. **作品标题**：主推 1 个 + 备选 2 个，每个 20 字以内，写成「名称 + 利益点/悬念词」。
2. **作品描述**：120 字以内，说清能做什么、怎么玩、玩完得到什么。
3. **作品图标 200×200 PNG**：气泡上放 1–3 个字，不放小字，配色取卡片主题色。
4. **作品主图 1080×1920 PNG**：安全区 y=240–1680，内容为卡片第一屏浓缩。

图标和封面用脚本一次生成，不要每次重写绘图代码：

```sh
python "C:\Users\cdfei\.workbuddy\skills\陆师兄兴趣卡\scripts\make_assets.py" --spec <工程>\.tmp\assets-spec.json --out <工程>
```

产出 `<工程>\icon-200.png` 和 `<工程>\cover-1080x1920.png`。spec 字段、配色与检查清单见 `references/assets.md`；生成后必须看图复核。然后用 `present_files` 把封面（排第一）和图标发给用户，文本里按四段列出参数和绝对路径，并提醒「封面发布后锁定，上传前先核对」。

## 第七步 发布（用户要求时）

按官方规范走 `cover`（仅首次发布前）→ `precheck` → `publish submit`。已发布过的卡封面锁定，改版只推送代码、沿用原封面；图标和标题描述仍可在发布页改。
