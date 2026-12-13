# 新建 Windows APP 品牌构建

以 `bedrock` 为例，目标是生成独立的 `vscodium-bedrock.exe`、图标、配置目录和 GitHub Actions 工作流。`bedrock` 是品牌代号，不会改变编译器或自动安装扩展。若只需换图标，请使用[图标更新指南](guide.update-app-icon.md)。

以下命令均在**仓库根目录的 PowerShell** 中执行。当前模板构建 Windows x64 稳定版 ZIP，不生成安装器、远程服务端或独立 tunnel CLI。

推荐运行 `python .mycustom/run-me-all-in-one.py`，选择 **2 创建品牌**，确认保存后直接进入第 5 节。第 1～4 节介绍手工操作及字段含义，不要重复创建。

## 1. 从现有品牌创建配置

准备[符合要求的 ICO](guide.update-app-icon.md)，修改下面的 `$icon`。示例从 [JS 配置](brands/js/product-overrides.json) 复制字段，并一次性生成三组新身份。**仅在首次创建时执行**，同一品牌以后发版应保留这些 ID。

```powershell
$icon = 'D:\Icons\bedrock.ico'
$dir = '.mycustom/brands/bedrock'
if (Test-Path $dir) { throw '品牌目录已存在，请勿重新生成 ID' }
if (-not (Test-Path -LiteralPath $icon -PathType Leaf)) { throw '找不到图标' }
New-Item -ItemType Directory -Path $dir -ErrorAction Stop | Out-Null
Copy-Item -LiteralPath $icon -Destination "$dir/app.ico" -ErrorAction Stop

$text = Get-Content .mycustom/brands/js/product-overrides.json -Raw -Encoding UTF8
$p = $text.Replace('vscodium-js', 'vscodium-bedrock').Replace('MyVSCodium.JS', 'MyVSCodium.Bedrock') | ConvertFrom-Json
$systemId = '{{' + (New-Guid).Guid.ToUpperInvariant() + '}'
$userId = '{{' + (New-Guid).Guid.ToUpperInvariant() + '}'
$p.win32AppId = $p.win32x64AppId = $systemId
$p.win32UserAppId = $p.win32x64UserAppId = $userId
$p.win32ContextMenu.x64.clsid = (New-Guid).Guid.ToUpperInvariant()
$json = $p | ConvertTo-Json -Depth 10
[IO.File]::WriteAllText((Join-Path $PWD "$dir/product-overrides.json"), $json, [Text.UTF8Encoding]::new($false))
```

写入时使用无 BOM 的 UTF-8，避免 Windows PowerShell 5.1 默认编码影响 `JSON.parse()`。检查新文件中没有遗留的 JS 品牌名称或 ID。

## 2. 理解 `product-overrides.json` 如何生效

[`prepare_myapp_vscode.sh`](build/prepare_myapp_vscode.sh) 在通用配置准备完成后调用 [`myapp.cjs`](build/myapp.cjs) 的 `apply`。它按 `MYAPP_VARIANT` 选择品牌，将覆盖项递归合并到 `vscode/product.json`，再移除 `updateUrl` 和 `downloadUrl`。不必修改仓库根目录的 `product.json`。

例如，只覆盖 `win32ContextMenu.x64.clsid`，上游同级的其他字段和 `arm64` 配置仍保留。未覆盖的 `extensionsGallery` 也会保留。最终可在解压目录的 `resources/app/product.json` 核对结果。

### 产品名称、目录和协议

| 字段 | Bedrock 示例值 | 用途与生效示例 |
| --- | --- | --- |
| `nameShort` | `vscodium-bedrock` | 产品短名；常规启动时用户设置通常位于 `%APPDATA%\vscodium-bedrock\User\settings.json`。 |
| `nameLong` | `vscodium-bedrock` | 产品全名；构建后检查 EXE 属性中的产品名称和文件描述。 |
| `applicationName` | `vscodium-bedrock` | 应用命令名；对应 `bin\vscodium-bedrock.cmd`，启动 `vscodium-bedrock.exe`。 |
| `dataFolderName` | `.vscodium-bedrock` | 用户主目录下的数据文件夹；默认扩展目录为 `%USERPROFILE%\.vscodium-bedrock\extensions`，不是上面的设置目录。 |
| `quality` | `stable` | 构建通道；当前校验只接受稳定版。 |
| `urlProtocol` | `vscodium-bedrock` | URI 协议名，如 `vscodium-bedrock://`。系统需注册协议后才能从外部唤起程序。 |
| `win32VersionedUpdate` | `false` | 禁用 Windows 版本化更新布局，必须是布尔值。关闭官方更新还依赖工作流和移除更新地址。 |

前三个字段和工作流的 `APP_NAME`、`BINARY_NAME` 必须相同，不带 `.exe`，默认用 `vscodium-${MYAPP_VARIANT}`。便携模式或 `--user-data-dir`、`--extensions-dir` 可改变默认路径。新品牌不会自动迁移旧品牌的设置和扩展。

### Windows 身份与安装集成

| 字段 | Bedrock 示例值 | 用途与生效示例 |
| --- | --- | --- |
| `win32AppUserModelId` | `MyVSCodium.Bedrock` | Windows 应用身份，用于任务栏分组，避免与 JS 版共用身份。 |
| `win32MutexName` | `vscodium-bedrock` | Windows 应用互斥量名称，用于识别运行中的程序。 |
| `win32DirName` | `vscodium-bedrock` | 安装目录名称；不限制 ZIP 解压目录。 |
| `win32NameVersion` | `vscodium-bedrock` | 安装器使用的产品名称标签，不是源码版本号。 |
| `win32RegValueName` | `vscodium-bedrock` | Windows 注册表集成使用的名称，避免与其他品牌共用。 |
| `win32ShellNameShort` | `vscodium-bedrock` | Windows Shell 集成使用的短名，例如资源管理器菜单中的应用名。 |
| `win32AppId`、`win32x64AppId` | 同一 `$systemId` | 系统级安装身份，通用和 x64 字段共用一个 ID。 |
| `win32UserAppId`、`win32x64UserAppId` | 同一 `$userId` | 用户级安装身份，必须与系统安装 ID 不同。 |
| `win32ContextMenu.x64.clsid` | 第三个 GUID | x64 资源管理器上下文菜单组件的 COM 类标识。 |

四个安装 ID 的格式为 `{{12345678-1234-1234-1234-1234567890AB}`（两个左括号、一个右括号），CLSID 则不带括号。不要照抄示例 ID。**配置写入不等于系统注册**：当前 ZIP 不会执行安装器，也不能仅凭上述字段创建右键菜单或文件关联。

### 服务端与隧道

| 字段 | Bedrock 示例值 | 用途 |
| --- | --- | --- |
| `serverApplicationName` | `vscodium-bedrock-server` | 远程服务端程序名。 |
| `serverDataFolderName` | `.vscodium-bedrock-server` | 远程主机上的服务端数据目录名。 |
| `tunnelApplicationName` | `vscodium-bedrock-tunnel` | 独立隧道 CLI 名称。 |
| `win32TunnelServiceMutex` | `vscodium-bedrock-tunnelservice` | Windows 隧道服务互斥量。 |
| `win32TunnelMutex` | `vscodium-bedrock-tunnel` | Windows 隧道进程互斥量。 |

这些字段会写入产品配置，但不会开启对应构建，也不表示 ZIP 内含这些程序。

## 3. 品牌发现与测试

[`myapp.cjs`](build/myapp.cjs) 自动发现 `brands/` 下的非隐藏品牌目录。[`myapp.test.cjs`](build/myapp.test.cjs) 检查每个品牌的工作流变量、产品配置、图标和身份冲突。不要在此目录放置备份文件夹。无需修改允许列表或复制构建脚本。

## 4. 创建专属 GitHub Actions 工作流

```powershell
Copy-Item .github/workflows/ci-build-windows-myapp-js.yml .github/workflows/ci-build-windows-myapp-bedrock.yml
```

仅修改新 YAML 的以下字段，**不要全文替换 `js`**，否则可能破坏 `Node.js` 等无关内容。

| YAML 路径 | 新值 |
| --- | --- |
| `name` | `CI - Build - Windows - MyApp Bedrock` |
| `env.MYAPP_VARIANT` | `bedrock` |
| `env.APP_NAME` | `vscodium-bedrock` |
| `env.BINARY_NAME` | `vscodium-bedrock` |
| `jobs.build.name` | `Build vscodium-bedrock for Windows AMD64` |

保留 `workflow_dispatch`、`CI_BUILD: 'no'`、`DISABLE_UPDATE: 'yes'` 和其他模板设置。工作流名称参与并发分组，产物名则由 `APP_NAME` 和版本号生成。

## 5. 检查、构建与验收

在本地先检查配置和测试，不需要下载上游源码：

```powershell
$env:MYAPP_VARIANT = 'bedrock'
$env:APP_NAME = 'vscodium-bedrock'
$env:BINARY_NAME = 'vscodium-bedrock'
$env:OS_NAME = 'windows'
$env:VSCODE_ARCH = 'x64'
$env:VSCODE_QUALITY = 'stable'
$env:DISABLE_UPDATE = 'yes'
node .mycustom/build/myapp.cjs check
node --test .mycustom/build/myapp.test.cjs
git status --short --untracked-files=all
```

预期输出 `MyApp check: vscodium-bedrock`，测试中应出现 `bedrock` 并全部通过。提交并推送两个新资源文件和新 YAML。新工作流进入默认分支后，在 **Actions** 中选择对应品牌并点击 **Run workflow**。

从 **Artifacts** 下载并解开外层包，核对 `vscodium-bedrock-win32-x64-<版本号>.zip` 的 SHA-256 与附带的 `.sha256` 文件一致，再完整解压应用 ZIP。假设解压目录为 `D:\Apps\Bedrock`：

```powershell
$app = 'D:\Apps\Bedrock'
$product = Get-Content "$app\resources\app\product.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$product | Select-Object nameShort, dataFolderName, win32AppUserModelId
(Get-Item "$app\vscodium-bedrock.exe").VersionInfo | Select-Object FileDescription, ProductName
& "$app\bin\vscodium-bedrock.cmd" --version
```

预期前三项为 `vscodium-bedrock`、`.vscodium-bedrock`、`MyVSCodium.Bedrock`；两项 EXE 元数据均为 `vscodium-bedrock`，CLI 最后一行为 `x64`。最后同时启动 JS 版和 Bedrock 版，确认任务栏图标、设置及扩展目录相互独立。
