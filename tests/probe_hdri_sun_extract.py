# -*- coding: utf-8 -*-
"""Load-check HDRI Sun Extract inside Nuke 16.

Run (ark_nuke already on the plugin path via install_nuke.cmd or NUKE_PATH):

    "C:\\Program Files\\Nuke16.0v7\\Nuke16.0.exe" -t D:\\software_dev\\ark_nuke\\tests\\probe_hdri_sun_extract.py

Prints SUN_EXTRACT_OK on success.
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


def sample_rgb(node, x, y):
    return (
        float(node.sample("rgba.red", x, y)),
        float(node.sample("rgba.green", x, y)),
        float(node.sample("rgba.blue", x, y)),
    )


def close(a, b, tol):
    return abs(a - b) <= tol


def main():
    import nuke

    failed = []
    say("NUKE %s" % nuke.NUKE_VERSION_STRING)

    root = None
    for path in nuke.pluginPath():
        candidate = os.path.join(path, "third_party", "HDRI-Sun-Extract")
        if os.path.isdir(candidate):
            root = path
            break
    if root is None:
        raise RuntimeError("HDRI-Sun-Extract is not under a plugin path")
    pkg = os.path.join(root, "third_party", "HDRI-Sun-Extract")
    say("PKG %s" % pkg.replace("\\", "/"))

    pkg_posix = pkg.replace("\\", "/")
    on_path = [p.replace("\\", "/") for p in nuke.pluginPath()]
    if pkg_posix not in on_path:
        failed.append("package dir missing from pluginPath")
    else:
        say("PLUGIN_PATH ok")

    gizmo_file = os.path.join(pkg, "HDRIsunExtract.gizmo")
    if not os.path.isfile(gizmo_file):
        failed.append("gizmo file missing")
    else:
        with open(gizmo_file, "r", encoding="utf-8", errors="replace") as handle:
            header = handle.read(80)
        say("GIZMO_HEADER %s" % " ".join(header.split()))
        if "Gizmo {" not in header and "version 15.1" not in header:
            failed.append("gizmo header is not the Nuke 15.1 Gizmo script")

    root_menu = open(os.path.join(root, "menu.py"), "r", encoding="utf-8").read()
    if 'm.addCommand("HDRI Sun Extract"' not in root_menu:
        failed.append("Ark menu command missing from menu.py")
    if "nuke.createNode('HDRIsunExtract')" not in root_menu:
        failed.append("Nodes toolbar command missing from menu.py")
    say("MENU_SOURCE ok gui=%s" % nuke.GUI)

    nuke.addFormat("256 256 HDRI_Sun_Test")
    source = nuke.nodes.Constant()
    source["format"].setValue("HDRI_Sun_Test")
    source["channels"].setValue("rgba")
    source["color"].setValue((1.0, 0.8, 0.4, 1.0))

    try:
        gizmo = nuke.createNode("HDRIsunExtract", inpanel=False)
    except Exception as exc:
        say("CREATE_FAIL %s" % exc)
        raise
    gizmo.setInput(0, source)
    say("NODE class=%s name=%s inputs=%s max=%s" % (
        gizmo.Class(), gizmo.name(), gizmo.inputs(), gizmo.maxInputs()
    ))
    if gizmo.Class() != "HDRIsunExtract":
        failed.append("expected class HDRIsunExtract, got %s" % gizmo.Class())
    if gizmo.maxInputs() < 2:
        failed.append("expected image and mask inputs, maxInputs=%s" % gizmo.maxInputs())

    required_knobs = (
        "Enable",
        "SunLocaction",
        "CurveTool",
        "Value",
        "Value1",
        "Value2",
        "Clamp",
        "Neutralize",
        "SunColor",
        "RotoSwitch",
        "SunScale",
        "EdgeSoft",
    )
    missing = [name for name in required_knobs if gizmo.knob(name) is None]
    say("KNOBS missing=%s" % (missing or "-"))
    if missing:
        failed.append("missing knobs: %s" % missing)

    children = list(gizmo.nodes())
    classes = {}
    for child in children:
        classes[child.Class()] = classes.get(child.Class(), 0) + 1
    say("INTERNALS %d %s" % (len(children), classes))
    for required_class in ("Keyer", "Premult", "Clamp", "Saturation", "CurveTool", "Roto", "Switch", "Merge2"):
        if required_class not in classes:
            failed.append("internal class missing: %s" % required_class)

    curve = gizmo.node("CurveTool1")
    if curve is not None and curve.knob("ROI"):
        curve["ROI"].setValue((-8, -8, 264, 264))
        say("CURVE_ROI %s" % (curve["ROI"].value(),))

    if gizmo.knob("Enable"):
        gizmo["Enable"].setValue(False)
    sx, sy = 32.5, 40.5
    src_rgb = sample_rgb(source, sx, sy)
    off_rgb = sample_rgb(gizmo, sx, sy)
    say("SAMPLE_OFF src=%s out=%s" % (src_rgb, off_rgb))
    if not all(close(a, b, 0.02) for a, b in zip(src_rgb, off_rgb)):
        failed.append("Enable off did not pass the source through: %s vs %s" % (src_rgb, off_rgb))

    if gizmo.knob("Enable"):
        gizmo["Enable"].setValue(True)
    if gizmo.knob("SunLocaction"):
        gizmo["SunLocaction"].setValue((sx, sy))
    if gizmo.knob("Value"):
        gizmo["Value"].setValue(0.0)
    if gizmo.knob("Value1"):
        gizmo["Value1"].setValue(10.0)
    if gizmo.knob("Clamp"):
        gizmo["Clamp"].setValue(False)
    if gizmo.knob("Neutralize"):
        gizmo["Neutralize"].setValue(False)
    if gizmo.knob("RotoSwitch"):
        gizmo["RotoSwitch"].setValue(True)
    if gizmo.knob("SunScale"):
        gizmo["SunScale"].setValue(1.0)
    if gizmo.knob("EdgeSoft"):
        gizmo["EdgeSoft"].setValue(0.2)

    on_rgb = sample_rgb(gizmo, sx, sy)
    far_rgb = sample_rgb(gizmo, 200.5, 200.5)
    say("SAMPLE_ON sun=%s far=%s" % (on_rgb, far_rgb))
    for label, rgb in (("sun", on_rgb), ("far", far_rgb)):
        if any(v != v or abs(v) > 1.0e8 for v in rgb):
            failed.append("non-finite sample %s: %s" % (label, rgb))

    bad = []
    for node in [gizmo] + children:
        message = ""
        try:
            if node.hasError():
                message = node.error() or "hasError"
        except Exception as exc:
            message = "error() failed: %s" % exc
        if message:
            bad.append("%s:%s:%s" % (node.name(), node.Class(), message))
    say("HAS_ERROR %d %s" % (len(bad), bad[:12]))
    if bad:
        failed.append("node errors: %s" % bad[:8])

    if failed:
        say("SUN_EXTRACT_FAIL")
        for item in failed:
            say(" - %s" % item)
        raise RuntimeError("HDRI Sun Extract probe failed (%d)" % len(failed))
    say("SUN_EXTRACT_OK")


if __name__ == "__main__":
    main()
