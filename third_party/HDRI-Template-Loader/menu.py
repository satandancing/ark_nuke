# -*- coding: utf-8 -*-
"""HDRI Template Loader menu hook.

Upstream added Nuke > ProTools/HDRI TEMPLATE LOADER and imported PySide2.
ark_nuke keeps that top-level menu off; launch from the Ark menu.
Set _REGISTER_PROTOOLS_MENU = True to restore the ProTools entry.
"""
import nuke

import hdri_template_loader

# ark_nuke: top-level "ProTools" suppressed — Ark menu launches the dialog.
_REGISTER_PROTOOLS_MENU = False

if _REGISTER_PROTOOLS_MENU and nuke.GUI:
    nuke.menu("Nuke").addCommand(
        "ProTools/HDRI TEMPLATE LOADER",
        "import hdri_template_loader; hdri_template_loader.launch_hdri_loader()",
    )
