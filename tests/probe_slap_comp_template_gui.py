# -*- coding: utf-8 -*-
"""GUI load check for the Lighting Slap Comp template.

    "C:\\Program Files\\Nuke16.0v7\\Nuke16.0.exe" D:\\software_dev\\ark_nuke\\tests\\probe_slap_comp_template_gui.py

Prints SLAP_COMP_GUI_OK and exits. Does not ask to save.
"""
from __future__ import print_function

import os
import sys
import traceback


def say(msg, lines):
    print(msg)
    lines.append(msg)
    try:
        sys.stdout.flush()
    except Exception:
        pass


def finish(lines, code):
    path = os.path.join(os.environ.get("TEMP", "."), "slap_comp_gui_report.txt")
    try:
        handle = open(path, "w", encoding="utf-8")
        handle.write("\n".join(lines) + "\n")
        handle.close()
    except Exception:
        traceback.print_exc()
    try:
        sys.stdout.flush()
    except Exception:
        pass
    os._exit(code)


def main():
    import nuke

    lines = []
    failed = []
    say("NUKE %s GUI %s" % (nuke.NUKE_VERSION_STRING, nuke.GUI), lines)
    if not nuke.GUI:
        say("NOT_GUI", lines)
        finish(lines, 1)

    ark = nuke.menu("Nuke").findItem("Ark/Slap Comp Template")
    nodes = nuke.toolbar("Nodes").findItem("Ark/Slap Comp Template")
    aov = nuke.menu("Nuke").findItem("Ark/AOV Contactsheet")
    aov_nodes = nuke.toolbar("Nodes").findItem("Ark/AOV Contactsheet")
    other = nuke.toolbar("Nodes").findItem("Other/AOVContactsheet")
    pro = nuke.menu("Nuke").findItem("Pro_Tools/Lighting/Slap Comp/LGT_Slap_Comp_Template")
    say("ARK %s" % ark, lines)
    say("NODES %s" % nodes, lines)
    say("AOV %s other=%s" % (aov, other), lines)
    say("PROTOOLS %s" % pro, lines)
    if ark is None:
        failed.append("Ark menu item missing")
    if nodes is None:
        failed.append("Nodes toolbar item missing")
    if aov is None or aov_nodes is None:
        failed.append("AOV Contactsheet menu missing")
    if other is None:
        failed.append("Nodes/Other/AOVContactsheet missing")
    if pro is not None:
        failed.append("Pro_Tools menu was registered")

    import slap_comp_template as loader

    before = set(node.name() for node in nuke.allNodes())
    pasted = loader.paste_template(notify=False)
    say("PASTE %s" % pasted, lines)
    if not pasted:
        failed.append("paste_template returned False")
    new_nodes = [node for node in nuke.allNodes() if node.name() not in before]
    say("NEW_NODES %d" % len(new_nodes), lines)
    if len(new_nodes) < 200:
        failed.append("pasted node count %d" % len(new_nodes))
    master = nuke.toNode("switch_node")
    write = nuke.toNode("Write1")
    say("SWITCH %s" % (None if master is None else master.Class()), lines)
    say("WRITE %s" % (None if write is None else write["display"].value()), lines)
    if master is None or master.knob("sd") is None:
        failed.append("switch_node missing")
    if write is None:
        failed.append("Write1 missing")
    elif write["display"].value() == "ACES":
        failed.append("Write1 display is still ACES")

    sheet = nuke.toNode("rm_AOV_Contactsheet1")
    say("SHEET %s" % (None if sheet is None else sheet.Class()), lines)
    if sheet is None or sheet.Class() != "rm_AOV_Contactsheet":
        failed.append("rm_AOV_Contactsheet was not the real gizmo")
    elif sheet.knob("chk_AO") is None:
        failed.append("saved AOV checkbox missing")

    if failed:
        say("SLAP_COMP_GUI_FAIL", lines)
        for item in failed:
            say(" - %s" % item, lines)
        finish(lines, 1)
    say("SLAP_COMP_GUI_OK", lines)
    finish(lines, 0)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        try:
            sys.stdout.flush()
        except Exception:
            pass
        os._exit(1)
