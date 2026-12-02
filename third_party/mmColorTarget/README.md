# mmColorTarget v3.1

Marco Meyer 的色卡匹配 gizmo（2021）。HDRI Template Loader 的模板里有一个同名节点，粘贴时会实例化这里的 gizmo。

## 文件

| 文件 | 作用 |
|------|------|
| `mmColorTarget.gizmo` | 节点类 `mmColorTarget` |
| `mmColorTarget_colorspace_transforms.json` | 色彩空间矩阵。gizmo 在每个 `nuke.pluginPath()` 目录下按文件名查找 |
| `mmColorTarget.png` | 节点图标 |

`ark_nuke/init.py` 会把本目录加入插件路径，因此 gizmo 和 json 都在同一层，查找可以命中。

计算矩阵按钮需要 Nuke 能 `import numpy`。Nuke 16 自带 NumPy。

## 来源

本地压缩包 `mmColorTarget_v3.1.zip`。节点署名：Marco Meyer，www.marcomeyer-vfx.de。
