# -*- coding: utf-8 -*-
"""Load-check F Slate, HDRI Bloom Extract, and Shadow MultiLight in Nuke 16.

    "C:\\Program Files\\Nuke16.0v7\\Nuke16.0.exe" -t D:\\software_dev\\ark_nuke\\tests\\probe_pramod_gizmos.py

Prints PRAMOD_GIZMOS_OK on success.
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


def finite(rgb):
    return all(v == v and abs(v) < 1.0e6 for v in rgb)


def close(a, b, tol):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def node_error(node):
    try:
        if node.hasError():
            return node.error() or "hasError"
    except Exception as exc:
        return "error() failed: %s" % exc
    return ""


def child_classes(gizmo):
    classes = {}
    for child in gizmo.nodes():
        classes[child.Class()] = classes.get(child.Class(), 0) + 1
    return classes


def require_knobs(gizmo, names, failed, label):
    missing = [name for name in names if gizmo.knob(name) is None]
    say("%s KNOBS missing=%s" % (label, missing or "-"))
    if missing:
        failed.append("%s missing knobs: %s" % (label, missing))


def main():
    import nuke

    failed = []
    say("NUKE %s" % nuke.NUKE_VERSION_STRING)
    nuke.addFormat("128 128 pramod_probe")
    # F_slate holds the slate at frame 1000. Widen the project range first so
    # later gizmos are not sampled outside the default 1-100 range.
    nuke.root()["first_frame"].setValue(1)
    nuke.root()["last_frame"].setValue(1000)
    nuke.root()["frame"].setValue(1)

    packages = {
        "F_Slate-Tool": "F_slate.gizmo",
        "HDRI-Bloom-Light-Extract": "HDRIBloomExtract.gizmo",
        "Shadow-MultiLight": "Shadow_MultiLight.gizmo",
    }
    root = None
    for path in nuke.pluginPath():
        if os.path.isdir(os.path.join(path, "third_party", "F_Slate-Tool")):
            root = path
            break
    if root is None:
        raise RuntimeError("F_Slate-Tool is not under a plugin path")
    on_path = [p.replace("\\", "/") for p in nuke.pluginPath()]
    for folder, gizmo_name in packages.items():
        pkg = os.path.join(root, "third_party", folder)
        say("PKG %s" % pkg.replace("\\", "/"))
        if pkg.replace("\\", "/") not in on_path:
            failed.append("%s missing from pluginPath" % folder)
        gizmo_file = os.path.join(pkg, gizmo_name)
        if not os.path.isfile(gizmo_file):
            failed.append("missing %s" % gizmo_file)
        else:
            with open(gizmo_file, "r", encoding="utf-8", errors="replace") as handle:
                text = handle.read()
            if "Viewer {" in text:
                failed.append("%s still contains a Viewer node" % gizmo_name)
            if "Gizmo {" not in text:
                failed.append("%s is not a Gizmo script" % gizmo_name)

    menu_text = open(os.path.join(root, "menu.py"), "r", encoding="utf-8").read()
    for snippet in (
        'm.addCommand("F Slate"',
        'm.addCommand("HDRI Bloom Extract"',
        'm.addCommand("Shadow MultiLight"',
        "nuke.createNode('F_slate')",
        "nuke.createNode('HDRIBloomExtract')",
        "nuke.createNode('Shadow_MultiLight')",
    ):
        if snippet not in menu_text:
            failed.append("menu.py missing %s" % snippet)
    say("MENU_SOURCE ok")

    # --- F Slate: company-name path, empty logo Read is the shipped default ---
    plate = nuke.nodes.Constant()
    plate["format"].setValue("pramod_probe")
    plate["channels"].setValue("rgba")
    plate["color"].setValue((0.2, 0.3, 0.4, 1.0))
    slate = nuke.createNode("F_slate", inpanel=False)
    slate.setInput(0, plate)
    say("F_SLATE class=%s max=%s" % (slate.Class(), slate.maxInputs()))
    if slate.Class() != "F_slate":
        failed.append("expected F_slate, got %s" % slate.Class())
    require_knobs(
        slate,
        ("showname", "artist", "shotname", "department", "status", "companyname", "companylogotext", "refresh"),
        failed,
        "F_SLATE",
    )
    slate_classes = child_classes(slate)
    say("F_SLATE INTERNALS %s" % slate_classes)
    for required in ("Text2", "ColorBars", "AppendClip", "Switch", "Read"):
        if required not in slate_classes:
            failed.append("F_slate missing internal %s" % required)
    if slate.knob("showname"):
        slate["showname"].setValue("ARKPROBE")
    if slate.knob("companylogotext"):
        slate["companylogotext"].setValue("Company Name")
    logo = slate.node("CompanyLogo")
    logo_error = node_error(logo) if logo is not None else "missing"
    say("F_SLATE LOGO_ERROR %s" % (logo_error or "-"))
    slate_errors = []
    for node in [slate] + list(slate.nodes()):
        if logo is not None and node is logo:
            continue
        message = node_error(node)
        if message:
            slate_errors.append("%s:%s:%s" % (node.name(), node.Class(), message))
    say("F_SLATE ERRORS %s" % (slate_errors or "-"))
    if slate_errors:
        failed.append("F_slate node errors: %s" % slate_errors[:6])
    differed = False
    for frame in (1, 1000):
        nuke.root()["frame"].setValue(frame)
        src = sample_rgb(plate, 8.5, 8.5)
        points = ((16.5, 16.5), (64.5, 64.5), (100.5, 40.5))
        samples = []
        for x, y in points:
            rgb = sample_rgb(slate, x, y)
            samples.append(rgb)
            if not finite(rgb):
                failed.append("F_slate non-finite frame %s at %s: %s" % (frame, (x, y), rgb))
            if not close(rgb, src, 0.02):
                differed = True
        say("F_SLATE FRAME %s src=%s samples=%s" % (frame, src, samples))
    if not differed:
        failed.append("F_slate output matched the flat input on every sample")

    nuke.root()["frame"].setValue(1)

    # --- HDRI Bloom: bypass matches the input, then bloom extract stays finite ---
    bloom_src = nuke.nodes.Constant()
    bloom_src["format"].setValue("pramod_probe")
    bloom_src["channels"].setValue("rgba")
    bloom_src["color"].setValue((0.25, 0.5, 0.75, 1.0))
    bloom = nuke.createNode("HDRIBloomExtract", inpanel=False)
    bloom.setInput(0, bloom_src)
    say("BLOOM class=%s max=%s" % (bloom.Class(), bloom.maxInputs()))
    if bloom.Class() != "HDRIBloomExtract":
        failed.append("expected HDRIBloomExtract, got %s" % bloom.Class())
    require_knobs(
        bloom,
        ("exposureCheck", "EnableBloomExtract", "Range", "RangeRolloff", "BlurSize", "EnableSunRemove", "box"),
        failed,
        "BLOOM",
    )
    bloom_classes = child_classes(bloom)
    say("BLOOM INTERNALS %s" % bloom_classes)
    for required in ("HSVTool", "EdgeBlur", "Crop", "Switch", "Merge2"):
        if required not in bloom_classes:
            failed.append("HDRIBloomExtract missing internal %s" % required)
    if "Viewer" in bloom_classes:
        failed.append("HDRIBloomExtract still contains a Viewer")
    bloom["exposureCheck"].setValue(False)
    bloom["EnableBloomExtract"].setValue(False)
    bloom["EnableSunRemove"].setValue(False)
    nuke.root()["frame"].setValue(1)
    src = sample_rgb(bloom_src, 20.5, 30.5)
    bypass = sample_rgb(bloom, 20.5, 30.5)
    say("BLOOM BYPASS src=%s out=%s" % (src, bypass))
    if not close(src, bypass, 0.02):
        failed.append("bloom bypass did not pass the source through: %s vs %s" % (src, bypass))
    hot = nuke.nodes.Constant()
    hot["format"].setValue("pramod_probe")
    hot["channels"].setValue("rgba")
    hot["color"].setValue((12.0, 8.0, 3.0, 1.0))
    bloom.setInput(0, hot)
    bloom["EnableBloomExtract"].setValue(True)
    bloom["Range"].setValue(2.0)
    bloom["BlurSize"].setValue(0)
    bloom["BlurEdge"].setValue(0)
    extracted = sample_rgb(bloom, 20.5, 30.5)
    say("BLOOM EXTRACT %s" % (extracted,))
    if not finite(extracted):
        failed.append("bloom extract sample is not finite: %s" % (extracted,))
    bloom_errors = []
    if bloom.hasError() or bloom.treeHasError():
        for node in [bloom] + list(bloom.nodes()):
            message = node_error(node)
            if message:
                bloom_errors.append("%s:%s:%s" % (node.name(), node.Class(), message))
    say("BLOOM ERRORS gizmo=%s tree=%s %s" % (bloom.hasError(), bloom.treeHasError(), bloom_errors or "-"))
    if bloom.hasError() or bloom.treeHasError() or bloom_errors:
        failed.append("bloom node errors: %s" % (bloom_errors[:6] or "gizmo error flag"))

    # --- Shadow MultiLight: mix 0 keeps the plate, mix 1 changes it ---
    shadow_plate = nuke.nodes.Constant()
    shadow_plate["format"].setValue("pramod_probe")
    shadow_plate["channels"].setValue("rgba")
    shadow_plate["color"].setValue((0.15, 0.25, 0.35, 1.0))
    shadow_cg = nuke.nodes.Constant()
    shadow_cg["format"].setValue("pramod_probe")
    shadow_cg["channels"].setValue("rgba")
    shadow_cg["color"].setValue((0.15, 0.25, 0.35, 1.0))
    shadow = nuke.createNode("Shadow_MultiLight", inpanel=False)
    say("SHADOW class=%s max=%s" % (shadow.Class(), shadow.maxInputs()))
    if shadow.Class() != "Shadow_MultiLight":
        failed.append("expected Shadow_MultiLight, got %s" % shadow.Class())
    require_knobs(
        shadow,
        ("multiLight01", "multiLight01_Blur", "ML01_Multiplay", "multiLight09", "Constact", "Contact_Multiplay"),
        failed,
        "SHADOW",
    )
    shadow_classes = child_classes(shadow)
    say("SHADOW INTERNALS %s" % shadow_classes)
    for required in ("Shuffle2", "Multiply", "Grade", "Blur", "Merge2"):
        if required not in shadow_classes:
            failed.append("Shadow_MultiLight missing internal %s" % required)
    copied = nuke.nodes.Copy()
    copied.setInput(0, shadow_cg)
    copied.setInput(1, shadow_cg)
    copied["from0"].setValue("rgba.alpha")
    copied["to0"].setValue("shadow_multiLight01.alpha")
    shadow.setInput(0, copied)
    shadow.setInput(1, shadow_plate)
    shadow["multiLight01"].setValue(0)
    shadow["multiLight01_Blur"].setValue(0)
    for name in (
        "multiLight02", "multiLight03", "multiLight04", "multiLight05",
        "multiLight06", "multiLight07", "multiLight08", "multiLight09", "Constact",
    ):
        if shadow.knob(name):
            shadow[name].setValue(0)
    plate_rgb = sample_rgb(shadow_plate, 40.5, 50.5)
    mixed_off = sample_rgb(shadow, 40.5, 50.5)
    say("SHADOW MIX0 plate=%s out=%s" % (plate_rgb, mixed_off))
    if not close(plate_rgb, mixed_off, 0.02):
        failed.append("shadow mix 0 did not keep the plate: %s vs %s" % (plate_rgb, mixed_off))
    shadow["multiLight01"].setValue(1)
    shadow["ML01_Multiplay"].setValue(0)
    mixed_on = sample_rgb(shadow, 40.5, 50.5)
    say("SHADOW MIX1 %s" % (mixed_on,))
    if not finite(mixed_on):
        failed.append("shadow mix 1 sample is not finite: %s" % (mixed_on,))
    if close(plate_rgb, mixed_on, 0.02):
        failed.append("shadow mix 1 did not change the plate: %s" % (mixed_on,))
    shadow_errors = []
    if shadow.hasError() or shadow.treeHasError():
        for node in [shadow] + list(shadow.nodes()):
            message = node_error(node)
            if message:
                shadow_errors.append("%s:%s:%s" % (node.name(), node.Class(), message))
    say("SHADOW ERRORS gizmo=%s tree=%s %s" % (shadow.hasError(), shadow.treeHasError(), shadow_errors or "-"))
    if shadow.hasError() or shadow.treeHasError() or shadow_errors:
        failed.append("shadow node errors: %s" % (shadow_errors[:6] or "gizmo error flag"))

    if failed:
        say("PRAMOD_GIZMOS_FAIL")
        for item in failed:
            say(" - %s" % item)
        raise RuntimeError("pramod gizmo probe failed (%d)" % len(failed))
    say("PRAMOD_GIZMOS_OK")


if __name__ == "__main__":
    main()
