# 第一步与第二步：安装 CLI、连接账号

## 第一步 安装 interest-card-cli

1. 先查是否已安装：

   ```sh
   interest-card-cli --version
   ```

   - 有版本号 → 跳过安装，直接检查升级：`interest-card-cli upgrade --check --json`；`data.updateAvailable` 为 `true` 时执行 `interest-card-cli upgrade --json`。
   - 提示找不到命令 → 执行下面的安装命令。

2. 安装命令（Node.js 22 及以上才支持）：

   ```sh
   npx -y --registry https://registry.npmjs.org/ --@open-dy:registry=https://registry.npmjs.org/ @open-dy/interest-card-cli@beta install --skip-login --json
   ```

   - 两个 registry 参数都不能省：本机 `.npmrc` 若指向镜像，会装到旧版本或 404。
   - 这条命令会全局装 CLI，并把官方兴趣卡 skill 装给本机 AI Agent。
   - 返回 `ok: true` 即成功：`data.cli.version` 是装好的版本，`data.entrySkill` 是官方入口 skill 的绝对路径（后面要读）。
   - 返回 `ok: false` 且有 `error.details.installCommand`（常见于没有全局安装权限）：把这条命令原样发给用户，请他在自己的终端执行，执行完再继续。
   - 网络报错：请用户在审批里放行联网，或检查能否访问 `https://registry.npmjs.org/`。

3. 登录前先做一次版本检查：`interest-card-cli upgrade --check --json`，有更新就升级。

## 第二步 连接抖音创作者中心

1. 执行：

   ```sh
   interest-card-cli login --json
   ```

   命令会立刻返回一个授权链接（CLI 不会自己打开浏览器）。

2. 按 `data.status` 分支处理：

   - `ok: true` 且没有 `awaiting_authorization` / `awaiting_scan` → 已经登录过，跳到第三步。
   - `awaiting_authorization` → 把 `data.userMessage` **一字不改**作为本轮最终回复发给用户（里面含以 `https://creator.douyin.com/` 开头的完整链接和有效期），并补充过期时间 `data.expiresAtText`。不要概括成「请打开授权链接」，链接丢了用户没法操作。
     - 等待方式：若命令工具支持后台运行且结束时会自动叫醒（WorkBuddy 的 Bash `run_in_background` 即满足）→ 后台启动 `interest-card-cli login --wait --link-sent --json`，然后立刻结束本轮，最终回复就是 `data.userMessage`。用户确认、拒绝或链接过期（最长约 10 分钟）后会收到通知，再按其输出继续。
     - 不满足上述条件 → 不发 `--wait`，直接结束本轮；用户说完成后，重新执行 `interest-card-cli login --json` 核实。
     - 用户说「登录后到了首页、没看到弹窗」：他在浏览器里还没登录抖音，请他在同一个浏览器里再打开一次同一个链接，不必重新 login。
   - `awaiting_scan`（用户明确要用手机扫码时用 `interest-card-cli login --qr --json`）→ 把 `data.qrImagePath` 这张 PNG 二维码发给用户，并告诉他有效期，然后结束本轮等用户确认。
   - 带 `data.previousAttempt` → 上次被拒绝或链接过期，这次是新链接，把原因和新链接一起告诉用户。

3. 链接过期或授权没成功：重新执行 `interest-card-cli login --json` 拿新链接，不要擅自改用二维码。

4. 不要读取、拼接或向用户索要 Cookie。登录态与其它抖音 CLI 共用。

## 第三步 读官方入口 skill

登录成功后，用读文件工具直接读第一步返回的 `data.entrySkill`（形如 `.../douyin-interest-card-cli/SKILL.md`），后续新建、拉取、改代码、校验、发布的具体规则以那份文件为准。不需要重启 Agent。
