# -*- coding: utf-8 -*-
"""Slap Comp template menu hook.

Upstream added Nuke > Pro_Tools and called nuke.scriptOpen on the template.
ark_nuke keeps that top-level menu off and pastes into the current script.
Set _REGISTER_PROTOOLS_MENU = True to restore the Pro_Tools entry.
"""
import nuke

_REGISTER_PROTOOLS_MENU = False

if _REGISTER_PROTOOLS_MENU and nuke.GUI:
    nuke.menu("Nuke").addCommand(
        "Pro_Tools/Lighting/Slap Comp/LGT_Slap_Comp_Template",
        "import slap_comp_template; slap_comp_template.paste_template()",
    )
