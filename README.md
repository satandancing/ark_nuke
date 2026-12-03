# ark_nuke

## 目录结构

```
ark_nuke/
  init.py             # 所有会话：为子目录 pluginAddPath
  menu.py             # 仅 GUI：顶栏菜单「Ark」
  install_nuke.cmd    # Windows：向 %UserProfile%\.nuke\init.py 追加路径（可重复执行、不重复写入）
  install_nuke.sh     # Linux / macOS：向 ~/.nuke/init.py 追加路径
  uninstall_nuke.cmd  # Windows：从 init.py 移除本工具包路径（可重复执行）
  uninstall_nuke.sh   # Linux / macOS：从 init.py 移除本工具包路径
  gizmos/             # .gizmo 插件
  python/             # Python 模块（经 init 加入路径）
  nk_files/           # .nk 片段 / ToolSets
  icons/              # 菜单 / 工具栏图标
  third_party/        # GitHub 开源插件（每仓库一文件夹，自动扫描加载）
```

## 安装（Windows）

1. 双击或运行 `install_nuke.cmd`（幂等：已存在则不会重复追加）。
2. 重启 Nuke。
3. 在 Script Editor / 终端应看到 `[ark_nuke] loaded`；GUI 顶栏出现 **Ark** 菜单。

写入示例（正斜杠）：

```python
nuke.pluginAddPath(r'D:/software_dev/ark_nuke')
```

## 卸载

只删除安装时写入的那一行 `nuke.pluginAddPath(r'<本目录>')`。其它插件路径，以及 `init.py` 里的其余内容，都会保留。脚本可重复执行。完成后重启 Nuke。

Windows：双击或运行 `uninstall_nuke.cmd`。

Linux / macOS：

```bash
bash uninstall_nuke.sh
```

## Nuke 16 说明

本机已验证：**Nuke 16.0v7**，可执行文件为  
`C:\Program Files\Nuke16.0v7\Nuke16.0.exe`  
（自带 **Python 3.11.7**、**PySide6**，不是 PySide2）。

`init.py` 仅按 `nuke.NUKE_VERSION_MAJOR` 打印 Qt 绑定提示，加载时不 import PySide，因此终端模式（`-t`）保持干净。

## 不永久安装时的终端测试

```bat
set NUKE_PATH=D:\software_dev\ark_nuke
"C:\Program Files\Nuke16.0v7\Nuke16.0.exe" -t D:\software_dev\ark_nuke\tests\probe_nuke_path.py
```

或使用延迟 `pluginAddPath` 探测：

```bat
"C:\Program Files\Nuke16.0v7\Nuke16.0.exe" -t D:\software_dev\ark_nuke\tests\probe_load.py
```

## 第三方开源插件（third_party）

将 GitHub 仓库克隆到 `third_party/<仓库名>/` 后重启 Nuke 即可；`init.py` 会自动 `pluginAddPath`。详见 `third_party/README.md`。

当前已纳入：`third_party/NukeSurvivalToolkit`（完整工具包；勿与 `gizmos`/`python` 下旧副本混放）、`third_party/HDRI-Template-Loader`（Pramod Gurugari 的 HDRI 模板；入口 **Ark → HDRI Template Loader**）、`third_party/mmColorTarget`（Marco Meyer v3.1，供该模板实例化）、`third_party/HDRI-Sun-Extract`（同一作者的 HDRI Sun Light Extract v1.0；入口 **Ark → HDRI Sun Extract**）、`third_party/F_Slate-Tool`（**Ark → F Slate**）、`third_party/HDRI-Bloom-Light-Extract`（**Ark → HDRI Bloom Extract**）、`third_party/Shadow-MultiLight`（**Ark → Shadow MultiLight**）、`third_party/Slap-Comp-Template`（灯光 Slap Comp 模板；入口 **Ark → Slap Comp Template**）、`third_party/aov_contactsheet`（Ravi Motwani 的 AOV Contactsheet；入口 **Ark → AOV Contactsheet**）。

### HDRI Template Loader（2026-12-02）

来源：<https://github.com/pramodgurugari/HDRI-Template-Loader>（由 `HDRI-Template-Loader-main.zip` 并入）。

- 目录 `third_party/HDRI-Template-Loader/`，`init.py` 自动 `pluginAddPath`。
- 上游把 `PySide2` 对话框写进 `~/.nuke/menu.py`，并把 `HDRI_Template.nk` 放到 `~/.nuke`，顶栏菜单是 `ProTools`。这里改为 `qt_compat`（Nuke 16 用 PySide6），模板读包内 nk，入口是 **Ark → HDRI Template Loader**，并同步到 **Nodes → Ark** 以便 Tab 搜索。`ProTools` 默认关闭。
- 模板中的 `mmColorTarget` 使用 `third_party/mmColorTarget/` 里的 gizmo 和 `mmColorTarget_colorspace_transforms.json`。两者都在插件路径的同一层，gizmo 按文件名查找 json。粘贴后会再写一次 json 旋钮，让 knobChanged 把色彩空间列表填上。本机没有该 gizmo 时，这个节点仍换成同名直通 Group。
- `HDR_PREPPER` 里的 Write 保存的是旧 OCIO 显示名 `ACES`。Nuke 16 默认配置没有这个 display，粘贴会失败。加载时若当前配置没有 `ACES`，会改成该 Write 的默认 display/view；节点仍是 raw EXR。

本机 Nuke 16.0v7 验证：

```bat
"C:\Program Files\Nuke16.0v7\Nuke16.0.exe" -t D:\software_dev\ark_nuke\tests\probe_hdri_template_loader.py
```

需要本工具包已在插件路径上（`install_nuke.cmd`，或仅设置 `NUKE_PATH`）。成功时输出以 `HDRI_PROBE_OK` 结尾。GUI 下菜单和对话框另跑：

```bat
"C:\Program Files\Nuke16.0v7\Nuke16.0.exe" D:\software_dev\ark_nuke\tests\probe_hdri_template_loader_gui.py
```

成功时输出以 `HDRI_GUI_OK` 结尾，进程会自己退出。

### HDRI Sun Extract（2026-12-03）

来源：<https://www.nukepedia.com/gizmos/image/hdrisunextract>（由 `D:\111\HDRI-Sun-Extract-main` 并入）。作者 Pramod Gurugari，版本 1.0，脚本头为 Nuke 15.1 v4。

- 目录 `third_party/HDRI-Sun-Extract/`。`HDRIsunExtract.gizmo` 由 `init.py` 自动 `pluginAddPath`。
- 入口是 **Ark → HDRI Sun Extract**，并同步到 **Nodes → Ark**（另有短名 `HDRIsunExtract` 供 Tab 搜索）。
- 演示文件 `stops.gif`、`sun_extract.mp4` 未拷入；上游 README 已链接 GitHub 上的副本。

本机 Nuke 16.0v7 验证：

```bat
"C:\Program Files\Nuke16.0v7\Nuke16.0.exe" -t D:\software_dev\ark_nuke\tests\probe_hdri_sun_extract.py
```

需要本工具包已在插件路径上（`install_nuke.cmd`，或仅设置 `NUKE_PATH`）。成功时输出以 `SUN_EXTRACT_OK` 结尾。GUI 下菜单和建节点另跑：

```bat
"C:\Program Files\Nuke16.0v7\Nuke16.0.exe" D:\software_dev\ark_nuke\tests\probe_hdri_sun_extract_gui.py
```

成功时输出以 `SUN_EXTRACT_GUI_OK` 结尾，进程会自己退出。

### F Slate、HDRI Bloom Extract、Shadow MultiLight（2026-12-03）

分别由 `D:\111\F_Slate-Tool-main`、`D:\111\HDRI-Bloom-Light-Extract-main`、`D:\111\Shadow-MultiLight-main` 并入。作者都是 Pramod Gurugari，脚本头为 Nuke 15.1 v4。F Slate 与 Shadow MultiLight 带 Apache-2.0 `LICENSE`。

- `third_party/F_Slate-Tool/F_slate.gizmo`，入口 **Ark → F Slate**，Tab 别名 `F_slate`。
- `third_party/HDRI-Bloom-Light-Extract/HDRIBloomExtract.gizmo`，入口 **Ark → HDRI Bloom Extract**，Tab 别名 `HDRIBloomExtract`。上游把一个不接到 Output 的 Viewer 留在组里，并写了个人 NDI 名称。Nuke 16 终端模式无法创建 Viewer，所以 gizmo 和配套 txt 里都去掉了这个节点。
- `third_party/Shadow-MultiLight/Shadow_MultiLight.gizmo`，入口 **Ark → Shadow MultiLight**，Tab 别名 `Shadow_MultiLight`。输入 0 接带多层阴影的 CG，输入 1 接底板。
- 各目录下的演示 mp4，以及 Bloom 的 `HDRImapExplain.jpg`，未拷入。

本机 Nuke 16.0v7 验证：

```bat
"C:\Program Files\Nuke16.0v7\Nuke16.0.exe" -t D:\software_dev\ark_nuke\tests\probe_pramod_gizmos.py
```

需要本工具包已在插件路径上。成功时输出以 `PRAMOD_GIZMOS_OK` 结尾。GUI 下菜单和建节点另跑：

```bat
"C:\Program Files\Nuke16.0v7\Nuke16.0.exe" D:\software_dev\ark_nuke\tests\probe_pramod_gizmos_gui.py
```

成功时输出以 `PRAMOD_GIZMOS_GUI_OK` 结尾，进程会自己退出。

### Slap Comp Template（2026-12-03）

来源：`D:\111\Slap-Comp-Template-main`（Apache-2.0）。作者 Pramod Gurugari，脚本头为 Nuke 15.1 v2。源目录里的两份 `LGT_Slap_Comp_Template.nk` 内容相同，只保留一份。

- 目录 `third_party/Slap-Comp-Template/`。入口是 **Ark → Slap Comp Template**，并同步到 **Nodes → Ark**。
- 上游菜单把脚本 `scriptOpen` 进当前会话，会清掉正在做的脚本。这里改成粘贴。`Pro_Tools` 默认关闭。
- 三个 Write 保存的是旧 OCIO 显示名 `ACES`。Nuke 16 默认配置没有这个 display，粘贴前会改成当前默认 display/view。
- `rm_AOV_Contactsheet` 来自 `third_party/aov_contactsheet/` 的 v1.0 gizmo，和模板里保存的旋钮一致。本机没有该 gizmo 时，两个同名节点才换成直通 Group。
- 同一目录里的 v1.1 节点类名是 `AOV_Contactsheet`。入口是 **Ark → AOV Contactsheet**，以及 **Nodes → Other → AOVContactsheet**。

演示 gif 未拷入。

本机 Nuke 16.0v7 验证：

```bat
"C:\Program Files\Nuke16.0v7\Nuke16.0.exe" -t D:\software_dev\ark_nuke\tests\probe_slap_comp_template.py
```

需要本工具包已在插件路径上。成功时输出以 `SLAP_COMP_OK` 结尾。GUI 下菜单和粘贴另跑：

```bat
"C:\Program Files\Nuke16.0v7\Nuke16.0.exe" D:\software_dev\ark_nuke\tests\probe_slap_comp_template_gui.py
```

成功时输出以 `SLAP_COMP_GUI_OK` 结尾，进程会自己退出。

## 从 nuke_plugins 导入（2026-11-01，再同步）

| 类型 | 目标合计 | 本次新增 | 替换 | 未变 | 目标位置 |
|------|----------:|----------:|------:|------:|----------|
| `*.gizmo` | 104 | 3 | 0 | 101 | `gizmos/`（含分类 / third_party 子目录） |
| 分类 `init.py` | 4 | 0 | 0 | 4 | `gizmos/init.py`、`Color/`、`third_party/`、`third_party/3D/` |
| `*.nk` ToolSets | 55（另有脚手架 demo） | 1 | 0 | 54 | `nk_files/ToolSets/`（`WLF/`、`WLF/FX\|Keyer\|MP/`、`third_party/`） |
| 实用 `*.py` | — | — | — | — | 现保留 `python/custom_cmd/` + `ark_nuke_demo.py`；完整 NST 走 `third_party/` |

**本次同步新增（gizmo/nk）：** `third_party/Draw/LYS_PreCompInfo.gizmo`、`third_party/Filter/ExpGlow.gizmo`、`third_party/Filter/MC_realGlow.gizmo`、`ToolSets/WLF/Texture_Projector.nk`。

**Python 布局（2026-11-01）：** 已从 `python/` **移除** Cryptomatte、tabtabtab-nuke、ddot、max-van-leeuwen（WrapItUp），便于自行从网络下载最新版替换；`init.py` 的 `_PYTHON_PLUGIN_SUBPATHS` 与 Ark 对应菜单项已清空。仍保留 `custom_cmd`（仅状态项）与 `ark_nuke_demo.py`。重新放入包后需再写回 `pluginAddPath` 与 Ark 命令。

**跳过（吾立方 Python）：** `wulifang/`（含 license.py 与 vendor）、`lib/`（与 vendor 耦合）、`Python/Startup*`、`scripts/` CI、typings、docs、fonts、NodePresets、`__pycache__`、`.git`、`install_*.cmd`。`plugins/` 下的分类 `init.py` 与 gizmo 同目录，不放在 `python/`。

**说明：** `wlf/wulifang` 内可用代码仍依赖许可证 / vendor 引导，未并入本包。上方实用 py 来自 `nuke_plugins` 中**其它**顶层包。

脚手架演示保留：`python/ark_nuke_demo.py`、`nk_files/ark_nuke_DemoGroup.nk`。

## Ark「编辑 / 工具」整合（2026-11-01）

| 来源 | 处理 |
| --- | --- |
| 吾立方 `wulifang` 专有项（多节点编辑、AOV 组装、Cryptomatte 修名、RotoPaint 摄影表、拆 EXR、按素材名组装、生成代理、拆分颜色/ColorReplace、重命名通道、匹配抽帧、运动扭曲等） | **未迁入**（license/vendor 或重型 Panel/采样链） |
| 与现有 Ark 重复 | **跳过**：打包→`WrapItUp`；Cryptomatte/dDot/Tabtabtab 用已有子菜单 |
| NukeToolSet `Multi Script Editor` / `Switch Shot` | **未迁入**（旧 PySide1） |
| NukeToolSet `PresetBackdrop` / `Single To Sequence` | **已迁入** |
| Glow width mask、Backdrop 内重命名 | **已迁入**（纯 Nuke API 重写） |

### Tab 搜索（Nodes 工具栏）

Nuke 自带 Tab / tabtabtab 主要索引 **Nodes** 工具栏。仅挂在顶栏 `Ark → 编辑|工具` 时 Tab 搜不到。
**每一项均已同步到 `Nodes → Ark → 编辑|工具`**（含「稍后启用」子菜单），并提供短别名：`拆分图层` / `拆分rgba` / `拆分 RGBA` / `正则拆分图层组` / `相对路径` / `序列路径` / `空文件夹` / `批量替换` / `预设Backdrop`。