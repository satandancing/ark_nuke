# -*- coding: utf-8 -*-
"""GUI load check for HDRI Sun Extract.

    "C:\\Program Files\\Nuke16.0v7\\Nuke16.0.exe" D:\\software_dev\\ark_nuke\\tests\\probe_hdri_sun_extract_gui.py

Prints SUN_EXTRACT_GUI_OK and exits. Does not ask to save.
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
    path = os.path.join(os.environ.get("TEMP", "."), "hdri_sun_extract_gui_report.txt")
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

    ark = nuke.menu("Nuke").findItem("Ark/HDRI Sun Extract")
    nodes = nuke.toolbar("Nodes").findItem("Ark/HDRI Sun Extract")
    alias = nuke.toolbar("Nodes").findItem("Ark/HDRIsunExtract")
    say("ARK %s" % ark, lines)
    say("NODES %s" % nodes, lines)
    say("ALIAS %s" % alias, lines)
    if ark is None:
        failed.append("Ark menu item missing")
    if nodes is None:
        failed.append("Nodes toolbar item missing")
    if alias is None:
        failed.append("Nodes alias HDRIsunExtract missing")

    before = set(node.name() for node in nuke.allNodes())
    created = None
    try:
        created = nuke.createNode("HDRIsunExtract", inpanel=False)
    except Exception as exc:
        failed.append("createNode: %s" % exc)
        traceback.print_exc()
    say("CREATED %s" % (None if created is None else "%s %s" % (created.name(), created.Class())), lines)
    if created is None or created.Class() != "HDRIsunExtract":
        failed.append("HDRIsunExtract was not created")
    else:
        for name in ("Enable", "SunLocaction", "Value", "RotoSwitch"):
            if created.knob(name) is None:
                failed.append("knob missing: %s" % name)
        if created not in nuke.selectedNodes() and created.name() in before:
            failed.append("createNode did not add a new node")

    if failed:
        say("SUN_EXTRACT_GUI_FAIL", lines)
        for item in failed:
            say(" - %s" % item, lines)
        finish(lines, 1)
    say("SUN_EXTRACT_GUI_OK", lines)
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
