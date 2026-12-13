# Windows MyApp builds

同一仓库提供两个独立的 GitHub Actions 工作流，只构建 Windows AMD64（x64）稳定版：

| 工作流文件 | 主程序 | 原始图标 |
| --- | --- | --- |
| `ci-build-windows-myapp-clang.yml` | `vscodium-clang.exe` | `.resource/vscodium-clang.ico` |
| `ci-build-windows-myapp-js.yml` | `vscodium-js.exe` | `.resource/vscodium-js.ico` |

`clang` 和 `js` 是品牌名称，两个版本使用相同的上游编译工具链，不额外预装语言扩展。

## 交互式品牌管理

使用 Python 3.10+ 和 `.nvmrc` 指定的 Node.js。在仓库根目录执行 `python -m pip install -r .mycustom/requirements.txt` 安装图标转换依赖 Pillow，再运行 `python .mycustom/run-me-all-in-one.py`。操作中输入 `:q` 返回菜单。

- **创建品牌**：输入代号、应用名和独立 PNG 或 ICO。以 JS 为模板生成配置、独立 Windows ID 和手动构建工作流。保留 `js` 模板和 `clang` 基准品牌。
- **修改 APP 信息**：同步应用、进程、CLI 和工作流名称变量，可单独修改 URL 协议及扩展目录。不会迁移用户数据。
- **更换图标**：PNG 自动转换为多尺寸 ICO，已有 ICO 原样导入。**重建图标**可从当前品牌的 ICO 生成多尺寸版本。**检查全部**可单独运行配置测试。

保存前会在临时目录执行 Node 测试，确认后才写入，不自动提交、推送或触发构建。新增品牌请同时提交 `brands/<代号>/` 和 `.github/workflows/ci-build-windows-myapp-<代号>.yml`。

## 使用

1. 将 **myvscodium 仓库内**的改动（包括 `.mycustom/` 中的图标）提交并推送到自己的 GitHub 仓库。
2. 确保工作流文件已进入默认分支。在 GitHub 的 **Actions** 页面选择 **CI - Build - Windows - MyApp Clang** 或 **CI - Build - Windows - MyApp JS**，点击 **Run workflow**。
3. 成功后，在本次运行的 **Artifacts** 中下载对应产物。外层 Actions 下载包包含应用 ZIP 和 `.sha256` 文件。
4. 将应用 ZIP 的全部内容解压到一个新目录，运行其中的 `vscodium-clang.exe` 或 `vscodium-js.exe`。主程序不能脱离其他文件单独使用。

工作流使用 GitHub 标准 `windows-2022` 托管 runner；公开仓库的标准 runner 计算免费，私有仓库受账户免费额度限制，产物存储也受平台额度限制。
工作流仅手动触发，保留产物 7 天，不需要签名密钥或发布令牌。
程序未进行代码签名，不生成安装器，也不会自动发布 GitHub Release。
上游 Linux、macOS、Windows 和自定义品牌的 CI 构建均仅手动触发。推送和 PR 仍可能触发 ecformat、zizmor 静态检查，但不会自动编译应用。

## 构建与定制

- [仅更新现有品牌的 APP 图标](guide.update-app-icon.md)
- [修改窗口标题、应用名与进程名](guide.update-app-info.md)
- [新建品牌构建与 product-overrides.json 字段说明](guide.create-new-app-brand.md)

- VS Code 源码版本由仓库的 `upstream/stable.json` 决定；Node.js 版本来自 `.nvmrc`，Python 使用 3.11。
- 两个工作流共用 `build/build-windows.sh`，通过 `MYAPP_VARIANT` 选择 `brands/clang/` 或 `brands/js/` 中的 `product-overrides.json` 和 `app.ico`。
- 图标已从工作区外部的 `.resource/` 原样复制到各自的 `app.ico`，GitHub 构建无需读取仓库外的资源。
- `build/prepare_myapp_vscode.sh` 在默认资源复制、根目录产品配置合并后调用 `build/myapp.cjs apply`；未设置 `MYAPP_VARIANT` 的上游构建不受影响。
- 定制主程序名、进程描述、任务栏和窗口图标，并从 ICO 内的 PNG 生成自定义标题栏所需的 SVG。会话窗口的独立 ICO 也使用相同图标。
- 两个版本使用独立的任务栏标识、互斥名称、用户配置目录、扩展目录、URL 协议和安装器标识，可同时使用。不会自动迁移官方版的设置或扩展。
- 禁用官方自动更新并删除官方更新地址，避免定制版本被官方包覆盖。更新版本时重新运行工作流。
- 产物为 `vscodium-<variant>-win32-x64-<version>.zip` 和同名 `.zip.sha256`。保留普通桌面 CLI 入口，不编译独立 tunnel CLI、远程服务器、Web 版或 MSI。

## 验证

本地可使用与 `.nvmrc` 兼容的 Node.js 执行：

```sh
node --test .mycustom/build/myapp.test.cjs
```

CI 在完整编译后检查产品配置、AMD64 PE 架构、内嵌图标、EXE 的进程描述、命令行入口和 `--version` 启动，再创建并检验 ZIP、计算 SHA-256。
任务栏固定快捷方式可能保留旧图标缓存；首次使用请直接运行新目录中的程序，再固定到任务栏。
