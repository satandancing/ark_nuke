# HDRI Template Loader（ark_nuke）

Pramod Gurugari 的 HDRI 模板加载器，已并入 `third_party/HDRI-Template-Loader/`。

上游仓库：<https://github.com/pramodgurugari/HDRI-Template-Loader>

## 在本工具包中的用法

`init.py` 会把本目录加入插件路径。重启 Nuke 后：

- 顶栏 **Ark → HDRI Template Loader**
- **Nodes → Ark → HDRI Template Loader**（Tab 可搜到）

点击 **Load HDRI Template** 会把同目录的 `HDRI_Template.nk` 粘贴进当前脚本。不需要把 nk 复制到 `~/.nuke`。

上游安装说明（把脚本贴进 `~/.nuke/menu.py`，并把 nk 放到 `~/.nuke`）只作存档：

- `README.upstream.md`
- `How.to.install.HDRI.Template.Loader.txt`

顶栏 `ProTools` 默认不注册。若要恢复，把 `menu.py` 里的 `_REGISTER_PROTOOLS_MENU` 设为 `True`。

## Nuke 16

对话框经 `python/qt_compat.py` 加载 Qt：**优先 PySide6**，失败再 PySide2。本机 Nuke 16.0v7 使用 PySide6。

## Nuke 16 的 OCIO

`HDR_PREPPER` 内 Write 写着 `display ACES` / `view sRGB`。Nuke 16.0v7 的默认配置没有名为 `ACES` 的 display，`nodePaste` 会报错。加载时如果当前配置没有这个 display，就改成新建 Write 的默认 display/view。该 Write 本身是 `raw` EXR，输出数据空间不变。

## mmColorTarget

gizmo 与色彩 json 在 `third_party/mmColorTarget/`。`init.py` 会把该目录加进插件路径。gizmo 的查找方式是：对每个 `nuke.pluginPath()` 做 `os.path.join(path, "mmColorTarget_colorspace_transforms.json")`。

粘贴模板后，加载器会重写该节点的 `colorspace_jsonfile`，触发 gizmo 的 knobChanged，把 json 里的色彩空间填进下拉列表。

本机插件路径上没有 `mmColorTarget.gizmo` 时，该节点仍换成同名直通 Group，其余模板照常粘贴。

## 验证

已通过 `install_nuke.cmd` 写入插件路径，或当前环境的 `NUKE_PATH` 指向本仓库时：

```bat
"C:\Program Files\Nuke16.0v7\Nuke16.0.exe" -t D:\software_dev\ark_nuke\tests\probe_hdri_template_loader.py
```

成功时脚本输出以 `HDRI_PROBE_OK` 结尾。GUI 菜单和对话框：

```bat
"C:\Program Files\Nuke16.0v7\Nuke16.0.exe" D:\software_dev\ark_nuke\tests\probe_hdri_template_loader_gui.py
```

成功时输出以 `HDRI_GUI_OK` 结尾，进程会自己退出。
