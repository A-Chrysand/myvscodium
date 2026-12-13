# 仅更新现有品牌的 APP 图标

**只替换目标品牌的 `app.ico`，然后重新构建。** 不要改 `product-overrides.json`、品牌 ID 或工作流。这样程序名、用户配置和扩展目录保持不变。若要让两个版本并存并使用不同配置，请改看[新建品牌构建](guide.create-new-app-brand.md)。

| 目标程序 | 仓库内要替换的文件 | GitHub Actions 工作流 |
| --- | --- | --- |
| `vscodium-js.exe` | [`.mycustom/brands/js/app.ico`](brands/js/app.ico) | CI - Build - Windows - MyApp JS |
| `vscodium-clang.exe` | [`.mycustom/brands/clang/app.ico`](brands/clang/app.ico) | CI - Build - Windows - MyApp Clang |

## 推荐：使用 CLI 导入 PNG 或重建 ICO

在仓库根目录执行 `python -m pip install -r .mycustom/requirements.txt`，然后运行 `python .mycustom/run-me-all-in-one.py`。

- **4 更换图标**：选择品牌，输入 PNG 路径（建议至少 256×256）。非正方形图片会按比例居中并透明补边，不会裁剪。直接输入 ICO 则原样保留。
- **6 重建图标**：无需原始 PNG。读取品牌现有 ICO 的最大图层，重新生成所有尺寸，替换已有的手绘小图层。

转换输出为 16、20、24、32、40、48、64、96、128、256 像素共十层。确认保存后只写入该品牌的 `app.ico`，无需将 PNG 或 Pillow 带到 CI。接下来直接执行第 3 节。以下第 1、2 节适用于手动替换 ICO。

## 1. 准备 ICO

使用图标编辑器导出真正的 Windows ICO。建议包含一张 **256×256、以 PNG 编码**的透明图层，以及 16、32、48 像素等常用尺寸。检查每一层都是新图案，避免大图标已更新、小图标仍是旧图案。

[`pngFromIcon()`](build/myapp.cjs) 会从 ICO 中选取宽度最大的 PNG 图层生成自定义标题栏图标。只含 BMP 图层的 ICO 会报 `The ICO must contain a PNG image for the title bar`。直接把 `.png` 改名为 `.ico` 也不行。

## 2. 替换并测试

以下以 JS 版为例。在**仓库根目录**打开 PowerShell，替换第一行的源文件路径。Node.js 版本参见 [`.nvmrc`](../.nvmrc)。

```powershell
$source = 'D:\Icons\new-js.ico'
Copy-Item -LiteralPath $source -Destination .mycustom/brands/js/app.ico -Force -ErrorAction Stop
git diff HEAD --stat -- .mycustom/brands/js/app.ico
node --test .mycustom/build/myapp.test.cjs
```

确认 Git 显示图标变更、测试全部通过。测试要求 JS 和 Clang 的图标文件内容不同。仅修改仓库外的 `.resource/` 不会影响 GitHub 构建。

构建时，[`applyBranding()`](build/myapp.cjs) 将同一份 ICO 写入上游源码的 `resources/win32/code.ico` 和 `resources/win32/sessions.ico`，并生成 `src/vs/workbench/browser/media/code-icon.svg`。**不用手改这些生成文件**，也不要只替换已解压程序中的 ICO：EXE 还包含编译时嵌入的图标。

## 3. 构建并确认生效

1. 提交并推送目标 `app.ico`。打开 GitHub **Actions**，选择表中对应的工作流，点击 **Run workflow**，选择包含新图标的分支。不要重跑旧提交的任务。
2. 确认 **Verify Windows executable and CLI** 通过。该步骤检查两个打包后的 ICO 与输入文件一致，并检查 EXE 是否包含选中的 PNG。
3. 下载本次运行的 **Artifacts**，先解开外层压缩包，再将应用 ZIP 完整解压到新目录。退出旧程序，从新目录直接启动 `vscodium-js.exe`。
4. 查看资源管理器、任务栏、会话窗口和自定义标题栏。若仅任务栏仍显示旧图标，取消固定旧快捷方式，再从新程序重新固定。

若仍有疑问，可在仓库根目录比较输入图标和解压后的资源，按实际路径修改 `$app`。三个 SHA-256 值应一致；不一致时先核对下载的品牌、分支和提交。

```powershell
$app = 'D:\Apps\vscodium-js'
$icons = "$app\resources\app\resources\win32"
Get-FileHash -Algorithm SHA256 -Path '.mycustom/brands/js/app.ico', "$icons\code.ico", "$icons\sessions.ico"
```
