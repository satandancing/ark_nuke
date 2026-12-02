# -*- coding: utf-8 -*-
"""GUI load check for HDRI Template Loader.

    "C:\\Program Files\\Nuke16.0v7\\Nuke16.0.exe" D:\\software_dev\\ark_nuke\\tests\\probe_hdri_template_loader_gui.py

Prints HDRI_GUI_OK and exits. Does not ask to save.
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
    path = os.path.join(os.environ.get("TEMP", "."), "hdri_gui_report.txt")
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

    ark = nuke.menu("Nuke").findItem("Ark/HDRI Template Loader")
    nodes = nuke.toolbar("Nodes").findItem("Ark/HDRI Template Loader")
    pro = nuke.menu("Nuke").findItem("ProTools/HDRI TEMPLATE LOADER")
    say("ARK %s" % ark, lines)
    say("NODES %s" % nodes, lines)
    say("PROTOOLS %s" % pro, lines)
    if ark is None:
        failed.append("Ark menu item missing")
    if nodes is None:
        failed.append("Nodes toolbar item missing")
    if pro is not None:
        failed.append("ProTools menu was registered")

    loader = None
    try:
        from qt_compat import QT_API, QtWidgets
        import hdri_template_loader as loader

        say("QT_API %s" % QT_API, lines)
        dialog = loader.create_dialog()
        dialog.show()
        buttons = [button.text() for button in dialog.findChildren(QtWidgets.QPushButton)]
        say(
            "DIALOG title=%r buttons=%s visible=%s" % (dialog.windowTitle(), buttons, dialog.isVisible()),
            lines,
        )
        if dialog.windowTitle() != "HDRI TEMPLATE LOADER - PramodG":
            failed.append("unexpected dialog title")
        if "Load HDRI Template" not in buttons:
            failed.append("Load button missing")
        dialog.close()
    except Exception as exc:
        failed.append("dialog: %s" % exc)
        traceback.print_exc()

    if loader is not None:
        before = set(node.name() for node in nuke.allNodes())
        pasted = loader.paste_template(notify=False)
        say("PASTE %s" % pasted, lines)
        if not pasted:
            failed.append("paste_template returned False")
        new_nodes = [node for node in nuke.allNodes() if node.name() not in before]
        say("NEW_NODES %d" % len(new_nodes), lines)
        if len(new_nodes) < 80:
            failed.append("pasted node count %d" % len(new_nodes))
        mm = nuke.toNode("mmColorTarget")
        say("MM %s" % (None if mm is None else mm.Class()), lines)
        if mm is None:
            failed.append("mmColorTarget missing")
        elif mm.Class() != "mmColorTarget":
            failed.append("expected mmColorTarget gizmo, got %s" % mm.Class())
        elif mm.knob("colorspace") is not None:
            count = len(list(mm["colorspace"].values()))
            say("MM_COLORSPACES %d" % count, lines)
            if count < 2:
                failed.append("colorspace list was not loaded")

    if failed:
        say("HDRI_GUI_FAIL", lines)
        for item in failed:
            say(" - %s" % item, lines)
        finish(lines, 1)
    say("HDRI_GUI_OK", lines)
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
