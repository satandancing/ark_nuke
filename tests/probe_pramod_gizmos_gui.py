# -*- coding: utf-8 -*-
"""GUI menu check for F Slate, HDRI Bloom Extract, and Shadow MultiLight.

    "C:\\Program Files\\Nuke16.0v7\\Nuke16.0.exe" D:\\software_dev\\ark_nuke\\tests\\probe_pramod_gizmos_gui.py

Prints PRAMOD_GIZMOS_GUI_OK and exits. Does not ask to save.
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
    path = os.path.join(os.environ.get("TEMP", "."), "pramod_gizmos_gui_report.txt")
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

    checks = (
        ("Ark/F Slate", "Ark/F_slate", "F_slate"),
        ("Ark/HDRI Bloom Extract", "Ark/HDRIBloomExtract", "HDRIBloomExtract"),
        ("Ark/Shadow MultiLight", "Ark/Shadow_MultiLight", "Shadow_MultiLight"),
    )
    for menu_path, alias_path, class_name in checks:
        ark = nuke.menu("Nuke").findItem(menu_path)
        nodes = nuke.toolbar("Nodes").findItem(menu_path)
        alias = nuke.toolbar("Nodes").findItem(alias_path)
        say("MENU %s ark=%s nodes=%s alias=%s" % (class_name, ark, nodes, alias), lines)
        if ark is None:
            failed.append("Ark menu missing: %s" % menu_path)
        if nodes is None:
            failed.append("Nodes toolbar missing: %s" % menu_path)
        if alias is None:
            failed.append("Nodes alias missing: %s" % alias_path)
        created = None
        try:
            created = nuke.createNode(class_name, inpanel=False)
        except Exception as exc:
            failed.append("create %s: %s" % (class_name, exc))
            traceback.print_exc()
        say(
            "CREATED %s" % (None if created is None else "%s %s" % (created.name(), created.Class())),
            lines,
        )
        if created is None or created.Class() != class_name:
            failed.append("%s was not created" % class_name)

    if failed:
        say("PRAMOD_GIZMOS_GUI_FAIL", lines)
        for item in failed:
            say(" - %s" % item, lines)
        finish(lines, 1)
    say("PRAMOD_GIZMOS_GUI_OK", lines)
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
