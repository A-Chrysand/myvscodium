# 新增 Windows 品牌构建

本手册以新增 `vscodium-bedrock.exe` 为例。`bedrock` 是产品品牌名，不代表更换了编译器或预装 Bedrock 扩展；它仍使用仓库当前的 VS Code 源码和标准构建工具链。新版本会有自己的程序图标、任务栏身份、进程显示名称和用户数据目录，并通过单独的 GitHub Actions workflow 生成 ZIP。

## 文件对应关系

新增品牌需要在 `custom/` 下增加品牌资源、产品覆盖配置和专属 workflow：

```text
custom/bedrock/app.ico
custom/bedrock/product-overrides.json
.github/workflows/ci-build-windows-myapp-bedrock.yml
```

在仓库外的 `.resource/vscodium-bedrock.ico` 准备图标后，从 `myvscodium/` 仓库目录运行：

```powershell
New-Item -ItemType Directory -Force custom/bedrock
Copy-Item ../.resource/vscodium-bedrock.ico custom/bedrock/app.ico
Copy-Item custom/clang/product-overrides.json custom/bedrock/product-overrides.json
Copy-Item .github/workflows/ci-build-windows-myapp-clang.yml .github/workflows/ci-build-windows-myapp-bedrock.yml
```

`app.ico` 是品牌配置目录中的输入图标名，不是最终 EXE 的名字。共用构建脚本会从中设置主程序、会话窗口和自定义标题栏图标，因此文件副本命名为 `app.ico` 即可。

图标必须是真正的 ICO，并至少包含一张以 PNG 格式存储的图像。建议包含 256×256 的 PNG 图层，匹配当前标题栏的 256×256 画布，也可同时提供 16、24、32、48、64、128 像素的小图层。仅把 PNG 文件改成 `.ico` 后缀，或只含 BMP 图层的 ICO，都会被当前检查拒绝。

原图标不必以原名称提交到仓库；GitHub 构建读取的是 `custom/bedrock/app.ico`。现有 `.gitignore` 包含 `VSCodium*` 等规则，使用这个副本路径能避免原始文件名被忽略。

## 产品名称与身份

编辑 `custom/bedrock/product-overrides.json`，把复制自 clang 的产品字段改为 `bedrock`。至少检查并设置以下字段；其他现有字段也应同步替换其中的 `clang` 标识：

**产品配置和 workflow 中的程序名称不加 `.exe`。** 使用 `vscodium-bedrock` 作为 `nameShort`、`nameLong`、`applicationName`、`APP_NAME`、`BINARY_NAME`；Windows 打包会添加 `.exe` 后缀。填入 `vscodium-bedrock.exe` 会被当前名称校验拒绝。

```json
{
  "nameShort": "vscodium-bedrock",
  "nameLong": "vscodium-bedrock",
  "applicationName": "vscodium-bedrock",
  "dataFolderName": ".vscodium-bedrock",
  "quality": "stable",
  "urlProtocol": "vscodium-bedrock",
  "serverApplicationName": "vscodium-bedrock-server",
  "serverDataFolderName": ".vscodium-bedrock-server",
  "win32AppUserModelId": "MyVSCodium.Bedrock",
  "win32DirName": "vscodium-bedrock",
  "win32MutexName": "vscodium-bedrock",
  "win32NameVersion": "vscodium-bedrock",
  "win32RegValueName": "vscodium-bedrock",
  "win32ShellNameShort": "vscodium-bedrock",
  "win32AppId": "{{SYSTEM_GUID}",
  "win32x64AppId": "{{SYSTEM_GUID}",
  "win32UserAppId": "{{USER_GUID}",
  "win32x64UserAppId": "{{USER_GUID}",
  "win32VersionedUpdate": false,
  "tunnelApplicationName": "vscodium-bedrock-tunnel",
  "win32TunnelServiceMutex": "vscodium-bedrock-tunnelservice",
  "win32TunnelMutex": "vscodium-bedrock-tunnel",
  "win32ContextMenu": {
    "x64": {
      "clsid": "CONTEXT_MENU_GUID"
    }
  }
}
```

`SYSTEM_GUID`、`USER_GUID` 和 `CONTEXT_MENU_GUID` 是占位符，必须分别换成新生成的 UUID；不要沿用 clang、js 或官方版的 ID。`win32AppId` 与 `win32x64AppId` 使用同一个系统安装 ID；`win32UserAppId` 与 `win32x64UserAppId` 使用另一个用户安装 ID。新生成的三个 UUID 应彼此不同，也不能与已有品牌冲突。确定后保持这些 ID 不变，后续发布同一品牌时不要重新生成。

PowerShell 中可分别生成三个 UUID，然后按现有 `product-overrides.json` 的格式填写：

```powershell
1..3 | ForEach-Object { (New-Guid).Guid.ToUpperInvariant() }
```

安装器 ID 的格式应与同目录其他品牌一致，即双左花括号后接标准 UUID；上下文菜单 CLSID 使用不带花括号的标准 UUID。例如双左花括号形式为 `{{12345678-1234-1234-1234-1234567890AB}`。

## 注册新品牌

`custom/myapp.cjs` 只接受显式列入白名单的品牌。修改 `loadProfile()` 中的允许列表，将 `bedrock` 加入 `['clang', 'js']`。该函数还会校验 `nameShort`、`nameLong` 和 `applicationName` 与 `vscodium-${variant}` 完全相同，所以三个字段都应设为 `vscodium-bedrock`。

将其中的检查改为：

```javascript
assert.ok(['clang', 'js', 'bedrock'].includes(variant), 'MYAPP_VARIANT must be clang, js or bedrock');
```

**还必须修改 `custom/verify-windows.ps1` 的品牌白名单。** 开头的检查应改为：

```powershell
if ($env:MYAPP_VARIANT -notin @('clang', 'js', 'bedrock')) {
  throw 'MYAPP_VARIANT must be clang, js or bedrock'
}
```

只修改 JavaScript 白名单，会在编译后的 PowerShell 验证步骤报错。该 PowerShell 文件中的主程序路径和元数据检查已根据 `MYAPP_VARIANT` 自动生成，加入白名单后无需再复制验证脚本。

`custom/myapp.test.cjs` 也包含了当前品牌的固定测试数据；增加 `bedrock` 时请一并调整：

- 把首个品牌配置测试循环扩展为包含 `bedrock`，以验证输入图标、产品覆盖、Windows 图标替换、更新地址清除以及重复应用配置的稳定性。
- 将“品牌身份互相独立”的检查改成覆盖 `clang`、`js`、`bedrock` 的两两比较，核对数据目录、任务栏标识、互斥名称、程序目录、安装器 ID、tunnel 名称、上下文菜单 CLSID 和图标均不重复。
- 扩展安装器 UUID 的唯一性检查，确保新品牌的系统和用户安装 ID 不与已有品牌冲突。
- 在拒绝无效品牌的测试中，确保 `bedrock` 作为有效品牌被接受；现有无效值仍应被拒绝。

这样可以让测试检查新品牌，同时继续捕获无效变体、身份冲突或错误图标路径。

当前测试写死了 `clang` 与 `js`，且 UUID 数量断言是 `4`；不能仅修改测试循环而保留所有旧断言。三品牌共有六个系统／用户安装 ID，唯一性数量断言应为 `6`，或使用 `profiles.length * 2`。其他涉及两品牌的测试可以保留，新增的身份比较应覆盖全部三对组合。

品牌注册完成后，`custom/build-windows.sh`、`custom/package-windows.sh`、`build.sh` 和 `prepare_myapp_vscode.sh` 已通过变体变量调用配置，无需为 bedrock 再复制或重命名。保持根目录 `product.json` 的通用配置，将 bedrock 的专属信息放在新建的覆盖配置中。

## 创建 workflow

用 clang workflow 作为模板创建 `ci-build-windows-myapp-bedrock.yml`。在复制文件中更新：

| YAML 字段 | 新值 |
| --- | --- |
| 顶层 `name` | `CI - Build - Windows - MyApp Bedrock` |
| `env.MYAPP_VARIANT` | `bedrock` |
| `env.APP_NAME` | `vscodium-bedrock` |
| `env.BINARY_NAME` | `vscodium-bedrock` |
| job `name` | `Build vscodium-bedrock for Windows AMD64` |

保留模板中的 Windows runner、x64 架构、稳定版、手动触发、只读权限、共享构建脚本、验证步骤和产物上传设置。不要把 `MYAPP_VARIANT` 留为 `clang`，否则共用脚本会读取 clang 配置，后续验证也会拒绝名称不匹配的构建。

特别保留 `CI_BUILD: 'no'` 和 `DISABLE_UPDATE: 'yes'`。前者让现有单 job 流程在编译之后继续生成 Windows 应用目录；后者与品牌检查、关闭更新的产品准备步骤相匹配。`SHOULD_BUILD_CLI: 'no'` 只跳过独立的 tunnel CLI，桌面应用的命令行入口仍会生成。

模板的并发分组由 workflow 名称和分支组成；使用新的 workflow 名称，可让 bedrock 与 clang、js 各自构建。无需新增签名密钥、付费 runner 或发布步骤；当前仍只生成未签名 ZIP。

该 workflow 默认只由 Actions 手动触发。上传的产物名称使用 `APP_NAME` 和版本号，因此会自动成为：

```text
Artifact: vscodium-bedrock-win32-x64-<版本号>
ZIP:      vscodium-bedrock-win32-x64-<版本号>.zip
校验文件: vscodium-bedrock-win32-x64-<版本号>.zip.sha256
```

ZIP 中的主程序为 `vscodium-bedrock.exe`。Windows 进程详细信息显示 `vscodium-bedrock.exe`；PowerShell 的 `ProcessName` 属性不包含 `.exe`。

## 运行检查与构建

先在仓库根目录运行配置测试和语法检查：

```sh
node --test custom/myapp.test.cjs
node --check custom/myapp.cjs
bash -n custom/build-windows.sh custom/package-windows.sh prepare_myapp_vscode.sh
git diff --check
```

也可以先在 PowerShell 设置与 workflow 相同的变量，检查 bedrock 的配置和图标。这一步不下载源码或编译：

```powershell
$env:MYAPP_VARIANT = 'bedrock'
$env:APP_NAME = 'vscodium-bedrock'
$env:BINARY_NAME = 'vscodium-bedrock'
$env:OS_NAME = 'windows'
$env:VSCODE_ARCH = 'x64'
$env:VSCODE_QUALITY = 'stable'
$env:DISABLE_UPDATE = 'yes'
node custom/myapp.cjs check
```

对新 YAML 运行 `actionlint .github/workflows/ci-build-windows-myapp-bedrock.yml`（本地已安装 actionlint 时）。用 `git status --short` 检查新增文件，确认 `custom/bedrock/app.ico`、产品配置、workflow 和两处白名单的改动都进入提交；`git check-ignore custom/bedrock/app.ico` 无输出表示图标没有被忽略。

提交并推送图标、产品配置、两处品牌白名单、测试和新 workflow 到 GitHub 默认分支。然后打开 **Actions**，选择 **CI - Build - Windows - MyApp Bedrock** 并点击 **Run workflow**。构建会检查 AMD64 EXE、图标、进程描述和 CLI 启动，随后生成 ZIP 与 SHA-256；产物保留 7 天。

成功后在该次运行的 **Artifacts** 中下载。GitHub 的外层下载 ZIP 包含应用 ZIP 和 `.sha256` 文件；先解开外层下载包，再解压应用 ZIP 的全部内容。用 `Get-FileHash <应用 ZIP 路径> -Algorithm SHA256` 核对应用 ZIP 的哈希值与 `.sha256` 文件一致。

首次运行新目录中的 `vscodium-bedrock.exe`，检查任务栏、窗口标题栏及任务管理器名称，同时启动其他品牌确认能分别运行。CI 的静态检查和 CLI 启动检查不能代替实际桌面图标的查看。

这是一个可解压运行的 ZIP，不是独立单文件程序或安装器。常规 Windows 启动时，用户配置位于 `%APPDATA%\vscodium-bedrock`，扩展通常位于 `%USERPROFILE%\.vscodium-bedrock\extensions`；使用 `--user-data-dir`、`--extensions-dir` 或便携模式时可覆盖这些位置。不会自动从其他品牌迁移配置。

品牌版本关闭了官方自动更新，需要更新时重新运行 workflow。源码版本由 `upstream/stable.json` 决定；重新运行本身不会自动升级到最新 VS Code。任务栏固定快捷方式可能缓存旧图标，请从新解压目录启动并重新固定。

## 常见问题

| 提示或现象 | 检查位置 |
| --- | --- |
| `MYAPP_VARIANT must be clang or js` | `custom/myapp.cjs` 的 `loadProfile()` 白名单尚未增加 bedrock |
| 编译成功，PowerShell 验证却拒绝 bedrock | `custom/verify-windows.ps1` 的白名单尚未增加 bedrock |
| `Unexpected nameShort` 或 `APP_NAME must be ...` | 产品配置与 workflow 的名称必须一致，并且不带 `.exe` |
| `The ICO must contain a PNG image for the title bar` | 输入 ICO 缺少 PNG 图层，重新导出包含 PNG 图层的 ICO |
| 无法找到 `custom/bedrock/app.ico` | 图标副本缺失、未提交，或放在了 GitHub 无法访问的仓库外目录 |
| 原有测试通过，但没有验证 bedrock | 测试循环与两两身份比较仍只覆盖 clang 和 js |
| 没有 **Run workflow** 按钮 | 确认 YAML 已进入默认分支且含 `workflow_dispatch`，并检查仓库 Actions 是否启用 |
| 新 workflow 生成了 clang 的名称 | 确认复制的 workflow 中 `MYAPP_VARIANT`、`APP_NAME` 和 `BINARY_NAME` 均已替换 |
