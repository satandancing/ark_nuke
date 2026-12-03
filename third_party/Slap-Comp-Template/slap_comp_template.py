# -*- coding: utf-8 -*-
"""Lighting Slap Comp template, adapted for ark_nuke.

Upstream installed ``pro_Tools`` under ``~/.nuke`` and opened the .nk with
``nuke.scriptOpen``, which replaces the current script. This module pastes
``LGT_Slap_Comp_Template.nk`` into the current script instead.

Nuke 16's default OCIO config has no display named ``ACES``. The three Write
nodes are pointed at the current default display/view before pasting.

``rm_AOV_Contactsheet`` is Ravi Motwani's gizmo in ``third_party/aov_contactsheet``.
Slap Comp was saved against that v1.0 knob set. When the gizmo is missing,
those two nodes become same-name pass-through Groups so the rest of the
template still loads.
"""
from __future__ import print_function

import os
import re
import tempfile

import nuke

_DIR = os.path.dirname(os.path.abspath(__file__))
_TEMPLATE_NAME = "LGT_Slap_Comp_Template.nk"
_ACES_DISPLAY_RE = re.compile(br"^([ ]*)display ACES\r?\n([ ]*)view sRGB", re.M)
_CONTACT_RE = re.compile(
    br"^rm_AOV_Contactsheet \{\r?\n name (rm_AOV_Contactsheet\d+)\r?\n.*?\r?\n\}",
    re.M | re.S,
)


def template_nk_path():
    return os.path.join(_DIR, _TEMPLATE_NAME)


def _nk_token(value):
    text = "" if value is None else str(value)
    if text == "" or any(ch.isspace() for ch in text) or any(ch in text for ch in '{}"'):
        escaped = text.replace("\\", "\\\\").replace('"', '\\"')
        return b'"%s"' % escaped.encode("utf-8")
    return text.encode("utf-8")


def rewrite_missing_aces_display(data, display, view):
    """Point every ``display ACES`` / ``view sRGB`` pair at a display that exists.

    Returns ``(data, count)``.
    """
    newline = b"\r\n" if b"\r\n" in data else b"\n"
    display_token = _nk_token(display)
    view_token = _nk_token(view)

    def _replace(match):
        return b"%sdisplay %s%s%sview %s" % (
            match.group(1),
            display_token,
            newline,
            match.group(2),
            view_token,
        )

    rewritten, count = _ACES_DISPLAY_RE.subn(_replace, data)
    return rewritten, count


def rewrite_contactsheet_nodes(data):
    """Replace missing ``rm_AOV_Contactsheet`` nodes with pass-through Groups.

    Returns ``(data, count)``.
    """
    newline = b"\r\n" if b"\r\n" in data else b"\n"

    def _replace(match):
        name = match.group(1)
        lines = [
            b"Group {",
            b" name %s" % name,
            b' label "<center>placeholder\\nrm_AOV_Contactsheet is not installed\\nPass-through until that gizmo is on the plugin path."',
            b"}",
            b" Input {",
            b"  inputs 0",
            b"  name Input1",
            b" }",
            b" Output {",
            b"  name Output1",
            b" }",
            b"end_group",
        ]
        return newline.join(lines)

    rewritten, count = _CONTACT_RE.subn(_replace, data)
    return rewritten, count


def contactsheet_available():
    """True when Nuke can create an ``rm_AOV_Contactsheet`` node."""
    try:
        node = nuke.createNode("rm_AOV_Contactsheet", inpanel=False)
    except Exception:
        return False
    try:
        return node.Class() == "rm_AOV_Contactsheet"
    finally:
        try:
            nuke.delete(node)
        except Exception:
            pass


def _default_write_display_view():
    node = nuke.nodes.Write()
    try:
        displays = list(node["display"].values())
        display = node["display"].value()
        view = node["view"].value()
    finally:
        nuke.delete(node)
    return displays, display, view


def _write_temp_script(data):
    fd, tmp_path = tempfile.mkstemp(prefix="slap_comp_", suffix=".nk")
    os.close(fd)
    with open(tmp_path, "wb") as handle:
        handle.write(data)
    return tmp_path


def _notify(msg, notify):
    print("[Slap Comp] %s" % msg)
    if notify and nuke.GUI:
        nuke.message(msg)


def prepare_template_bytes(data, displays, display, view, has_contactsheet):
    """Return ``(data, notes)`` after Nuke 16 compatibility rewrites."""
    notes = []
    if not has_contactsheet:
        data, count = rewrite_contactsheet_nodes(data)
        if count != 2:
            raise RuntimeError("expected 2 rm_AOV_Contactsheet nodes, rewrote %s" % count)
        notes.append(
            "rm_AOV_Contactsheet is not installed. "
            "Those two nodes were pasted as pass-through Groups."
        )
    if _ACES_DISPLAY_RE.search(data) and "ACES" not in displays:
        data, count = rewrite_missing_aces_display(data, display, view)
        if count < 1:
            raise RuntimeError("display ACES was not rewritten")
        notes.append(
            "Write display ACES is not in this OCIO config. "
            "The Write nodes stay raw EXR and use display %r / view %r."
            % (display, view)
        )
    return data, notes


def paste_template(notify=True):
    """Paste the slap comp template into the current script. Return True on success."""
    path = template_nk_path()
    if not os.path.isfile(path):
        _notify("File not found:\n%s" % path, notify)
        return False

    tmp_path = None
    try:
        with open(path, "rb") as handle:
            data = handle.read()
        displays, display, view = _default_write_display_view()
        data, notes = prepare_template_bytes(
            data, displays, display, view, contactsheet_available()
        )
        if notes or data:
            paste_path = _write_temp_script(data)
            tmp_path = paste_path
        else:
            paste_path = path
    except Exception as exc:
        _notify("Slap Comp template failed to prepare:\n%s" % exc, notify)
        return False

    try:
        nuke.nodePaste(paste_path.replace("\\", "/"))
    except Exception as exc:
        _notify("Slap Comp template failed to load:\n%s" % exc, notify)
        return False
    finally:
        if tmp_path and os.path.isfile(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass

    msg = "Slap Comp template loaded."
    if notes:
        msg = msg + "\n\n" + "\n".join(notes)
    _notify(msg, notify)
    return True
