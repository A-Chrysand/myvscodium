# 修改窗口标题、应用名和进程名

以 Windows JS 版为例。**只想让标题栏显示「星河编辑器」时，修改 `window.title` 即可。** 如果还要让任务管理器显示新的 EXE 名称，则需要重新构建。

| 想改变的内容 | 修改位置 | 是否重新构建 |
| --- | --- | --- |
| 自己看到的窗口标题、文件名和项目名排列 | 用户或工作区的 `settings.json` → `window.title` | 否 |
| 随应用分发的默认标题格式 | 上游 `window.title` 默认值，通过构建补丁修改 | 是 |
| 应用显示名、EXE 的产品名称和文件描述 | 品牌 `product-overrides.json` 中的 `nameShort`、`nameLong`，以及对应校验 | 是 |
| 任务管理器「详细信息」中的映像名称、命令行入口 | 应用名称字段、工作流和打包验证脚本 | 是 |
| 仅 GitHub Actions 列表中的名称 | 工作流顶层 `name` 和 `jobs.build.name` | 否，不改变应用 |

## 1. 只修改窗口标题

在目标应用中按 `Ctrl+Shift+P`，运行 **首选项: 打开用户设置(JSON)**（`Preferences: Open User Settings (JSON)`）。将以下属性合并到已有设置中，不要覆盖其他配置。若只对当前项目生效，则改项目的 `.vscode/settings.json`。

```json
{ "window.title": "${dirty}${activeEditorShort}${separator}${rootName}${separator}星河编辑器" }
```

保存后，在 `demo` 文件夹中打开已保存的 `main.js`，标题会类似 `main.js - demo - 星河编辑器`。实际分隔符由 `window.titleSeparator` 决定。

| 占位符 | 显示内容 |
| --- | --- |
| `${dirty}` | 当前文件有未保存更改时显示标记 |
| `${activeEditorShort}` | 当前文件名，如 `main.js` |
| `${activeEditorLong}` | 当前编辑器的长路径 |
| `${rootName}` | 打开的文件夹或工作区名称 |
| `${appName}` | 应用提供的名称，无需在标题里写死品牌 |
| `${separator}` | 分隔标题片段，避免缺少文件或项目时出现多余分隔符 |

其他常用写法（任选一个作为 `window.title` 的值）：

- 固定标题：`星河编辑器`
- 项目名在前：`${rootName}${separator}${activeEditorShort}${separator}${appName}`
- 只显示文件路径：`${dirty}${activeEditorLong}`

如果保存后没有变化，先检查工作区是否覆盖了用户设置。删除相应层级的 `window.title` 即可恢复继承的标题格式。此设置不会更改「关于」中的产品名、EXE 文件名或任务管理器中的进程名。

### 让下载 ZIP 的用户也获得新默认标题

仓库自身的 `.vscode/settings.json` 不会变成应用的默认设置。当前品牌脚本也不会把 `product-overrides.json` 中名为 `window.title` 的字段当作编辑器设置。

要改变出厂默认值，在当前上游 `vscode/src/vs/workbench/` 中搜索 `'window.title'`，找到注册该设置的配置项，修改其默认模板，并按[补丁指南](../docs/patches.md)保存修改。若所有品牌共用模板，建议保留 `${appName}`；若只改 JS 版，应在品牌准备步骤中按 `MYAPP_VARIANT` 限定修改范围，避免共享补丁影响 Clang 版。重新构建后，用没有设置过 `window.title` 的新用户配置验收。

## 2. 修改应用名和进程名

### 先确认当前命名规则

以 [JS 产品配置](brands/js/product-overrides.json) 和 [JS 工作流](../.github/workflows/ci-build-windows-myapp-js.yml) 为例：

| 配置或检查项 | 当前值 | 生效位置 |
| --- | --- | --- |
| `MYAPP_VARIANT` | `js` | 选择 `.mycustom/brands/js/`，无需与程序名一致 |
| `nameShort`、`nameLong` | `vscodium-js` | 产品短名和全名；当前构建要求二者一致 |
| `applicationName` | `vscodium-js` | 应用命令名，对应 `bin\vscodium-js.cmd` |
| `APP_NAME`、`BINARY_NAME` | `vscodium-js` | 构建名称；`APP_NAME` 还用于 ZIP 和 Actions 产物命名 |
| EXE 文件名 | `vscodium-js.exe` | 任务管理器 → 详细信息 → 名称 |
| `FileDescription`、`ProductName` | `vscodium-js` | EXE 属性 → 详细信息；任务管理器「进程」页可能显示友好描述 |
| `win32AppUserModelId` | `MyVSCodium.JS` | 任务栏分组身份，不是窗口标题或进程名 |

[`myapp.cjs`](build/myapp.cjs) 要求三个产品名称字段和两个工作流名称变量一致，且**不带 `.exe`**。[`verify-windows.ps1`](build/verify-windows.ps1) 按校验过的 `APP_NAME` 核对 EXE 元数据。

### 方案 A：沿用现有规则，改成 `vscodium-orbit.exe`

如果要保留 JS 版并增加 Orbit 版，按[新建品牌指南](guide.create-new-app-brand.md)操作，将示例中的 `bedrock` 换成 `orbit`。两个品牌应使用不同的图标、数据目录和 Windows 身份。

如果是**替换原 JS 版**而非新增品牌：

在仓库根目录运行 `python .mycustom/run-me-all-in-one.py`，选择 **3 修改 APP 信息 → js**，输入 `vscodium-orbit`。按需保留协议名和扩展目录，检查差异后确认。品牌代号仍为 `js`，请同步更新外部快捷方式和启动脚本。

### 方案 B：保留 `js` 目录，使用自定义名称 `orbit-studio.exe`

同样可用菜单 3，输入 `orbit-studio`。若手工修改：

1. 在 `.mycustom/brands/js/product-overrides.json` 中将 `nameShort`、`nameLong`、`applicationName` 统一设为 `orbit-studio`。工作流保留 `MYAPP_VARIANT: js`，将 `APP_NAME` 和 `BINARY_NAME` 设为 `orbit-studio`。
2. 按需同步 `win32NameVersion` 和 `win32ShellNameShort`，检查 [`package-windows.sh`](build/package-windows.sh) 生成的 ZIP 名及构建摘要。

**如果希望中文显示名与英文进程名不同**（例如「星河编辑器」和 `orbit-studio.exe`），上述统一名称方案还不够。需要分别定义显示名、EXE 基名和 CLI 名，核对上游 Windows 打包逻辑如何使用 `nameShort`、`nameLong` 和 `applicationName`，并将 `verifyBuild()` 的路径检查与 PowerShell 的元数据检查分开。不要仅删除断言；当前脚本不支持直接在 JSON 中填入三个不同的名字。

## 3. 改名前检查用户数据与系统身份

| 目标 | 注意事项 |
| --- | --- |
| 保留原设置 | 常规启动下，修改 `nameShort` 可能使配置目录从 `%APPDATA%\vscodium-js` 变为 `%APPDATA%\vscodium-orbit`。先备份，退出程序后再迁移所需配置。 |
| 保留扩展 | 默认扩展位置由 `dataFolderName` 决定。保留 `.vscodium-js` 可沿用原扩展目录；改为 `.vscodium-orbit` 后需另行迁移或安装。 |
| 保留任务栏和系统集成 | 同一产品仅改显示名称时，不要盲目重生成安装 ID、CLSID 或替换 `win32AppUserModelId`、`urlProtocol`。旧快捷方式仍可能需要重新固定。 |
| 两版并存 | 为不同品牌分配独立目录、协议、互斥量和 Windows 身份，避免共享同一份可写配置。 |

便携模式、`--user-data-dir` 和 `--extensions-dir` 可覆盖默认目录。当前 ZIP 不会自动迁移旧数据，也不会执行安装器注册。

## 4. 验证构建结果

先在仓库根目录运行 `node --test .mycustom/build/myapp.test.cjs`。提交并推送修改后，在 GitHub Actions 选择相应品牌和分支，手动运行工作流。下载本次构建的产物，将应用 ZIP 完整解压到新目录。

以方案 A 为例，启动新程序并打开一个文件，然后在 PowerShell 中执行：

```powershell
$app = 'D:\Apps\Orbit'
$name = 'vscodium-orbit'
$product = Get-Content "$app\resources\app\product.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$product | Select-Object nameShort, nameLong, applicationName, dataFolderName
(Get-Item "$app\$name.exe").VersionInfo | Select-Object FileDescription, ProductName
$windows = Get-Process -Name $name | Where-Object MainWindowHandle -ne 0
$windows | Select-Object ProcessName, MainWindowTitle, Path
& "$app\bin\$name.cmd" --version
```

预期 `ProcessName` 为 `vscodium-orbit`（PowerShell 不显示 `.exe`），`Path` 指向新目录，两个元数据字段均为 `vscodium-orbit`，CLI 最后一行为 `x64`。`MainWindowTitle` 取决于当前文件和 `window.title`；如果标题仍显示旧品牌，检查设置中是否写死了旧名称。
