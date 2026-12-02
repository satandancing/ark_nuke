# -*- coding: utf-8 -*-
"""Load-check HDRI Template Loader inside Nuke 16.

Run (ark_nuke already on the plugin path via install_nuke.cmd or NUKE_PATH):

    "C:\\Program Files\\Nuke16.0v7\\Nuke16.0.exe" -t D:\\software_dev\\ark_nuke\\tests\\probe_hdri_template_loader.py

Prints HDRI_PROBE_OK on success.
"""
from __future__ import print_function

import os
import sys
import traceback


def say(msg):
    print(msg)
    try:
        sys.stdout.flush()
    except Exception:
        pass


def main():
    import nuke

    failed = []
    say("NUKE %s" % nuke.NUKE_VERSION_STRING)

    root = None
    for path in nuke.pluginPath():
        candidate = os.path.join(path, "third_party", "HDRI-Template-Loader")
        if os.path.isdir(candidate):
            root = path
            break
    if root is None:
        raise RuntimeError("HDRI-Template-Loader is not under a plugin path")
    pkg = os.path.join(root, "third_party", "HDRI-Template-Loader")
    say("PKG %s" % pkg.replace("\\", "/"))

    pkg_posix = pkg.replace("\\", "/")
    on_path = [p.replace("\\", "/") for p in nuke.pluginPath()]
    if pkg_posix not in on_path:
        failed.append("package dir missing from pluginPath")
    else:
        say("PLUGIN_PATH ok")

    import hdri_template_loader as loader

    template = loader.template_nk_path()
    say("TEMPLATE %s" % template.replace("\\", "/"))
    if os.path.basename(template) != "HDRI_Template.nk" or not os.path.isfile(template):
        failed.append("template missing: %s" % template)
    if os.path.normcase(os.path.abspath(template)) != os.path.normcase(
        os.path.abspath(os.path.join(pkg, "HDRI_Template.nk"))
    ):
        failed.append("template path is not the package copy: %s" % template)

    with open(template, "rb") as handle:
        original = handle.read()
    rewritten, replaced = loader.rewrite_mm_color_target_node(original)
    say(
        "REWRITE replaced=%s mm_blocks_before=%s mm_blocks_after=%s bytes=%s->%s"
        % (
            replaced,
            original.count(b"mmColorTarget {"),
            rewritten.count(b"mmColorTarget {"),
            len(original),
            len(rewritten),
        )
    )
    if not replaced or rewritten.count(b"mmColorTarget {") != 0:
        failed.append("mmColorTarget rewrite did not match the node block")
    if b"name StickyNote3" not in rewritten or b"name HDR_PREPPER" not in rewritten:
        failed.append("rewritten script dropped later nodes")

    try:
        from qt_compat import QT_API, is_pyside6

        say("QT_API %s pyside6=%s" % (QT_API, is_pyside6))
        if QT_API != "PySide6":
            failed.append("expected PySide6 on Nuke 16, got %s" % QT_API)
    except Exception as exc:
        failed.append("qt_compat import: %s" % exc)
        say("QT_IMPORT_FAIL %s" % exc)

    # nuke.menu() is GUI-only. Terminal mode checks the registration text;
    # tests/probe_hdri_template_loader_gui.py checks the live menus.
    package_menu = open(os.path.join(pkg, "menu.py"), "r", encoding="utf-8").read()
    root_menu = open(os.path.join(root, "menu.py"), "r", encoding="utf-8").read()
    if "_REGISTER_PROTOOLS_MENU = False" not in package_menu:
        failed.append("ProTools flag is not suppressed")
    if 'm.addCommand("HDRI Template Loader"' not in root_menu:
        failed.append("Ark menu command missing from menu.py")
    if "hdri_template_loader.launch_hdri_loader()" not in root_menu:
        failed.append("Nodes toolbar command missing from menu.py")
    say("MENU_SOURCE ok gui=%s" % nuke.GUI)

    say("MM_PLUGIN %s" % loader.mm_color_target_available())
    before = set(node.name() for node in nuke.allNodes())
    pasted = loader.paste_template(notify=False)
    say("PASTE %s" % pasted)
    if not pasted:
        failed.append("paste_template returned False")
    new_nodes = [node for node in nuke.allNodes() if node.name() not in before]
    classes = {}
    for node in new_nodes:
        classes[node.Class()] = classes.get(node.Class(), 0) + 1
    say("NEW_NODES %d" % len(new_nodes))
    say("NEW_CLASSES %s" % classes)
    names = set(node.name() for node in new_nodes)
    for required in ("HDR_PREPPER", "mmColorTarget", "Aces_Gery_Balance", "BackdropNode1"):
        if required not in names:
            failed.append("missing pasted node %s" % required)
    if len(new_nodes) < 80:
        failed.append("pasted node count %d < 80" % len(new_nodes))
    for required_class in ("SphericalTransform2", "Camera2", "Sphere", "OCIOColorSpace"):
        if required_class not in classes:
            failed.append("missing node class %s" % required_class)

    mm = nuke.toNode("mmColorTarget")
    if mm is None:
        failed.append("mmColorTarget node missing after paste")
    else:
        label = ""
        if mm.knob("label"):
            label = mm["label"].value()
        say("MM_NODE class=%s label=%r inputs=%s max=%s" % (
            mm.Class(),
            label,
            mm.inputs(),
            mm.maxInputs(),
        ))
        if loader.mm_color_target_available():
            if mm.Class() != "mmColorTarget":
                failed.append("expected real mmColorTarget, got %s" % mm.Class())
            json_path = loader.mm_color_target_json_path()
            say("MM_JSON %s" % (None if json_path is None else json_path.replace("\\", "/")))
            if not json_path:
                failed.append("colorspace json is not on pluginPath")
            if mm.knob("colorspace") is None:
                failed.append("mmColorTarget has no colorspace knob")
            else:
                values = list(mm["colorspace"].values())
                credit = ""
                if mm.knob("colorspace_credit"):
                    credit = mm["colorspace_credit"].value()
                say("MM_COLORSPACES %d credit=%r" % (len(values), credit))
                if len(values) < 2:
                    failed.append("colorspace list was not loaded: %s" % values)
                if "not found" in credit.lower():
                    failed.append("colorspace file was not found: %s" % credit)
            if "placeholder" in label:
                failed.append("real gizmo still has the placeholder label")
        else:
            if mm.Class() != "Group":
                failed.append("expected placeholder Group, got %s" % mm.Class())
            if "placeholder" not in label:
                failed.append("placeholder label missing")
            if mm.knob("colorspace_jsonfile") is None:
                failed.append("placeholder is missing colorspace_jsonfile")

    bad = []
    for node in new_nodes:
        try:
            if node.hasError():
                bad.append("%s:%s" % (node.name(), node.Class()))
        except Exception:
            pass

    prepper = nuke.toNode("HDR_PREPPER")
    write = prepper.node("Write1") if prepper is not None else None
    if write is None:
        failed.append("HDR_PREPPER.Write1 missing")
    else:
        say(
            "WRITE display=%r view=%r raw=%s"
            % (write["display"].value(), write["view"].value(), write["raw"].value())
        )
        if write["display"].value() == "ACES":
            failed.append("Write display is still ACES")

    say("HAS_ERROR %d %s" % (len(bad), bad[:25]))
    view_errors = [item for item in bad if item.startswith("SphericalTransform")]
    other_errors = [item for item in bad if item not in view_errors]
    if other_errors:
        failed.append("unexpected node errors: %s" % other_errors[:10])
    if view_errors:
        say(
            "VIEW_SETUP_WARN %d SphericalTransform nodes use packingTypeOutput Views; "
            "terminal mode cannot open the panel that creates those views"
            % len(view_errors)
        )

    if nuke.GUI:
        say("--- dialog ---")
        try:
            from qt_compat import QtWidgets

            dialog = loader.create_dialog()
            buttons = [button.text() for button in dialog.findChildren(QtWidgets.QPushButton)]
            labels = [label.text() for label in dialog.findChildren(QtWidgets.QLabel)]
            say("DIALOG title=%r buttons=%s labels=%s" % (dialog.windowTitle(), buttons, labels))
            if dialog.windowTitle() != "HDRI TEMPLATE LOADER - PramodG":
                failed.append("unexpected dialog title %r" % dialog.windowTitle())
            if "Load HDRI Template" not in buttons:
                failed.append("Load button missing: %s" % buttons)
            if not any("HDRI TEMPLATE LOADER" in text for text in labels):
                failed.append("title label missing: %s" % labels)
            dialog.close()
        except Exception as exc:
            failed.append("dialog: %s" % exc)
            traceback.print_exc()
    else:
        say("DIALOG skipped in terminal mode")

    if failed:
        say("HDRI_PROBE_FAIL")
        for item in failed:
            say(" - %s" % item)
        raise RuntimeError("HDRI probe failed (%d)" % len(failed))
    say("HDRI_PROBE_OK")


if __name__ == "__main__":
    main()
