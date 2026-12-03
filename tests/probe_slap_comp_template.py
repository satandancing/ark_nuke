# -*- coding: utf-8 -*-
"""Load-check the Lighting Slap Comp template inside Nuke 16.

    "C:\\Program Files\\Nuke16.0v7\\Nuke16.0.exe" -t D:\\software_dev\\ark_nuke\\tests\\probe_slap_comp_template.py

Prints SLAP_COMP_OK on success.
"""
from __future__ import print_function

import os
import sys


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
        candidate = os.path.join(path, "third_party", "Slap-Comp-Template")
        if os.path.isdir(candidate):
            root = path
            break
    if root is None:
        raise RuntimeError("Slap-Comp-Template is not under a plugin path")
    pkg = os.path.join(root, "third_party", "Slap-Comp-Template")
    say("PKG %s" % pkg.replace("\\", "/"))
    if pkg.replace("\\", "/") not in [p.replace("\\", "/") for p in nuke.pluginPath()]:
        failed.append("package dir missing from pluginPath")

    import slap_comp_template as loader

    template = loader.template_nk_path()
    say("TEMPLATE %s" % template.replace("\\", "/"))
    if not os.path.isfile(template):
        failed.append("template file missing")
    with open(template, "rb") as handle:
        original = handle.read()
    say("ACES_BLOCKS %s CONTACT_BLOCKS %s" % (
        len(loader._ACES_DISPLAY_RE.findall(original)),
        len(loader._CONTACT_RE.findall(original)),
    ))
    if len(loader._ACES_DISPLAY_RE.findall(original)) != 3:
        failed.append("expected 3 display ACES writes in the source nk")
    if len(loader._CONTACT_RE.findall(original)) != 2:
        failed.append("expected 2 rm_AOV_Contactsheet nodes in the source nk")

    displays, display, view = loader._default_write_display_view()
    has_sheet = loader.contactsheet_available()
    say("OCIO default=%r/%r aces=%s contactsheet=%s" % (display, view, "ACES" in displays, has_sheet))
    rewritten, notes = loader.prepare_template_bytes(original, displays, display, view, has_sheet)
    if not has_sheet:
        failed.append("rm_AOV_Contactsheet gizmo is not available")
    say("NOTES %s" % notes)
    if "ACES" not in displays and b"display ACES" in rewritten:
        failed.append("ACES display was not rewritten")
    if not has_sheet and b"rm_AOV_Contactsheet {" in rewritten:
        failed.append("contact sheet nodes were not rewritten")
    if not has_sheet and rewritten.count(b"name rm_AOV_Contactsheet1") != 1:
        failed.append("placeholder name rm_AOV_Contactsheet1 missing")

    say("MENU_SOURCE ok gui=%s" % nuke.GUI)

    # v1.1 gizmo: gather rgba from a Constant and build the contact sheet.
    import aov_contactsheet.logic as logic

    made = nuke.createNode("AOV_Contactsheet", inpanel=False)
    say("AOV_V11 class=%s" % made.Class())
    if made.Class() != "AOV_Contactsheet":
        failed.append("expected AOV_Contactsheet, got %s" % made.Class())
    for knob_name in ("res_mult", "show_labels", "global_font_scale", "border_draw", "channel_filter"):
        if made.knob(knob_name) is None:
            failed.append("AOV_Contactsheet missing knob %s" % knob_name)
    source = nuke.nodes.Constant()
    source["format"].setValue("HD_720")
    source["channels"].setValue("rgba")
    source["color"].setValue((0.2, 0.4, 0.6, 1.0))
    made.setInput(0, source)
    logic.gather_aovs(made)
    if made.knob("chk_rgba") is None or not made["chk_rgba"].value():
        failed.append("gather_aovs did not enable chk_rgba")
    logic.create_aov_contactsheet(made)
    built = made.node("AOV_ContactSheet")
    say("AOV_BUILT %s" % (None if built is None else "%s %sx%s" % (
        built.Class(), built["columns"].value(), built["rows"].value()
    )))
    if built is None or built.Class() != "ContactSheet":
        failed.append("Create Contactsheet did not build AOV_ContactSheet")
    built_errors = []
    for node in [made] + list(made.nodes()):
        try:
            if node.hasError():
                built_errors.append("%s:%s:%s" % (node.name(), node.Class(), node.error()))
        except Exception as exc:
            built_errors.append("%s:%s" % (node.name(), exc))
    say("AOV_ERRORS %s" % (built_errors or "-"))
    if built_errors:
        failed.append("AOV contactsheet errors: %s" % built_errors[:8])
    red = float(made.sample("rgba.red", 10.5, 10.5))
    say("AOV_SAMPLE %s" % red)
    if red != red:
        failed.append("AOV contactsheet sample is not finite")

    root_menu = open(os.path.join(root, "menu.py"), "r", encoding="utf-8").read()
    package_menu = open(os.path.join(pkg, "menu.py"), "r", encoding="utf-8").read()
    if 'm.addCommand("Slap Comp Template"' not in root_menu:
        failed.append("Ark menu command missing")
    if "slap_comp_template.paste_template()" not in root_menu:
        failed.append("Nodes toolbar command missing")
    if 'm.addCommand("AOV Contactsheet"' not in root_menu:
        failed.append("Ark AOV Contactsheet command missing")
    if "_REGISTER_PROTOOLS_MENU = False" not in package_menu:
        failed.append("Pro_Tools menu is not suppressed")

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
    if len(new_nodes) < 200:
        failed.append("pasted node count %d < 200" % len(new_nodes))
    for required in ("Switch", "Merge2", "DeepRead", "DeepReformat", "DeepRecolor", "Write", "Cryptomatte", "BackdropNode"):
        if required not in classes:
            failed.append("missing node class %s" % required)

    names = set(node.name() for node in new_nodes)
    for required in ("switch_node", "Write1", "Write2", "Write3", "LGT_SWITCH27", "ScanlineRender1", "Sphere1"):
        if required not in names:
            failed.append("missing pasted node %s" % required)

    master = nuke.toNode("switch_node")
    child = nuke.toNode("LGT_SWITCH27")
    if master is None or child is None:
        failed.append("switch nodes missing after paste")
    else:
        if master.knob("sd") is None:
            failed.append("switch_node has no Select Flow knob")
        else:
            nuke.root()["first_frame"].setValue(1001)
            nuke.root()["last_frame"].setValue(1100)
            nuke.root()["frame"].setValue(1001)
            master["sd"].setValue("NON_Edited")
            off = int(child["which"].value())
            master["sd"].setValue("Edited")
            on = int(child["which"].value())
            say("SWITCH off=%s on=%s" % (off, on))
            if off != 0 or on != 1:
                failed.append("LGT_SWITCH27 did not follow switch_node.sd: %s -> %s" % (off, on))

    for write_name in ("Write1", "Write2", "Write3"):
        write = nuke.toNode(write_name)
        if write is None:
            failed.append("%s missing" % write_name)
            continue
        shown = write["display"].value()
        say("WRITE %s display=%r view=%r" % (write_name, shown, write["view"].value()))
        if shown == "ACES":
            failed.append("%s display is still ACES" % write_name)

    for sheet_name in ("rm_AOV_Contactsheet1", "rm_AOV_Contactsheet2"):
        sheet = nuke.toNode(sheet_name)
        if sheet is None:
            failed.append("%s missing" % sheet_name)
            continue
        say("SHEET %s class=%s" % (sheet_name, sheet.Class()))
        if has_sheet:
            if sheet.Class() != "rm_AOV_Contactsheet":
                failed.append("expected real contact sheet, got %s" % sheet.Class())
            for knob_name in ("res_mult", "font_size_mult", "border_draw", "channel_filter", "chk_AO", "chk_diffuse"):
                if sheet.knob(knob_name) is None:
                    failed.append("%s missing knob %s" % (sheet_name, knob_name))
            if sheet.hasError():
                failed.append("%s has error: %s" % (sheet_name, sheet.error()))
        else:
            if sheet.Class() != "Group":
                failed.append("expected placeholder Group, got %s" % sheet.Class())
            label = sheet["label"].value() if sheet.knob("label") else ""
            if "placeholder" not in label:
                failed.append("placeholder label missing on %s" % sheet_name)

    allowed_error_classes = set(("DeepRead", "DeepReformat", "DeepRecolor", "DeepMerge", "DeepToImage"))
    bad = []
    for node in new_nodes:
        try:
            if not node.hasError():
                continue
        except Exception:
            continue
        if node.Class() in allowed_error_classes:
            continue
        message = ""
        try:
            message = node.error()
        except Exception as exc:
            message = exc
        bad.append("%s:%s:%s" % (node.name(), node.Class(), message))
    say("UNEXPECTED_ERRORS %d %s" % (len(bad), bad[:12]))
    if bad:
        failed.append("unexpected node errors: %s" % bad[:8])

    if failed:
        say("SLAP_COMP_FAIL")
        for item in failed:
            say(" - %s" % item)
        raise RuntimeError("slap comp probe failed (%d)" % len(failed))
    say("SLAP_COMP_OK")


if __name__ == "__main__":
    main()
