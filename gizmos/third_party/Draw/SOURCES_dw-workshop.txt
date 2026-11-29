来源
- 本地提取：D:\houdini_temp\github\dw-workshop-main\misc_Nuke
- 上游许可证：MIT License，Copyright (c) 2025 dw2000。同目录 LICENSE.dw-workshop.txt 为该许可证原文副本。保留原作者版权。
- 已入库的 .gizmo / .nk 正文与源文件一致，未改内容。

归类
- LFX_Flickerer.gizmo、LFX_SpeedyNoise.gizmo → gizmos/third_party/Draw/（由 ark_nuke 现有 gizmo 扫描进入 Nodes/Ark/third_party/Draw，不新增 DW/Extra/backpack 菜单）
- DW_ContactSheet.nk、DW_custom_write.nk、DW_OffsetTool.nk、DW_uv_expression.nk → nk_files/ToolSets/third_party/（由现有 ToolSets 扫描进入 Nodes/Ark/third_party）
- Python 隔离归档于 python/dw_workshop/，不挂菜单，不加入启动自动执行。

使用限制与已知问题
- DW_custom_write.nk 含工作室占位路径 //xxx/yyyy/zzzzz/...，并依赖 input/filename metadata 中的 shots/films 字段。缺少该类 metadata 时，路径表达式可能无效或报错。不要按该占位 UNC 路径渲染或访问网络。本合并未修改该工具正文。
- python/dw_workshop/clear_LUTs_on_startup.py 会删除并重建根节点下全部 Viewer，具有破坏性。不挂菜单、启动时不 import，验证时不执行。
- python/dw_workshop/menu_code_to_add_nk_tools.py.txt 是带占位路径 /xxx/yyyy/zzzzz/nk_tools 和未定义 menuBar 的片段，仅作资料保存，不执行。
- gizmoGroupUtils.py 仅做了 Python 3 所需的 print 函数适配；请勿用它覆盖已有 Ark「Gizmo: 转为 Group」。可能写出临时文件或用户指定的 .nk/.gizmo，请谨慎调用。