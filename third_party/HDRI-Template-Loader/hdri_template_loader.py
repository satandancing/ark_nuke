# -*- coding: utf-8 -*-
"""HDRI Template Loader (Pramod Gurugari), adapted for ark_nuke.

Upstream pasted ``~/.nuke/HDRI_Template.nk`` and imported PySide2.
This module pastes the ``HDRI_Template.nk`` shipped next to it, and builds
the dialog through ``qt_compat`` (PySide6 on Nuke 16, PySide2 on older Nuke).

``mmColorTarget`` is Marco Meyer's gizmo (``third_party/mmColorTarget``).
The gizmo and ``mmColorTarget_colorspace_transforms.json`` must sit in a
directory on ``nuke.pluginPath()``. When that gizmo file is absent, the
node is rewritten to a same-name pass-through Group so the rest of the
template still pastes.
"""
from __future__ import print_function

import os
import re
import tempfile

import nuke

_DIR = os.path.dirname(os.path.abspath(__file__))
_TEMPLATE_NAME = "HDRI_Template.nk"
_dialog = None

_MM_NODE_RE = re.compile(
    br"mmColorTarget \{\r?\n"
    br" name mmColorTarget\r?\n"
    br" note_font Verdana\r?\n"
    br" selected true\r?\n"
    br" xpos 19449\r?\n"
    br" ypos -6287\r?\n"
    br" colorspace_jsonfile mmColorTarget_colorspace_transforms\.json\r?\n"
    br"\}"
)
# HDR_PREPPER's Write was saved with display "ACES" (older OCIO configs).
# Nuke 16's default config has no display by that name, and nodePaste aborts.
_ACES_DISPLAY_RE = re.compile(br"  display ACES\r?\n  view sRGB")


def template_nk_path():
    """Prefer the copy in this package; fall back to the upstream ~/.nuke path."""
    local = os.path.join(_DIR, _TEMPLATE_NAME)
    if os.path.isfile(local):
        return local
    return os.path.join(os.path.expanduser("~"), ".nuke", _TEMPLATE_NAME)


def _plugin_path_file(filename):
    """Return the first ``pluginPath/filename`` that exists.

    mmColorTarget resolves its json the same way: join each plugin path
    with the bare filename, not a nested relative path.
    """
    try:
        paths = nuke.pluginPath()
    except Exception:
        return None
    for path in paths:
        candidate = os.path.join(path, filename)
        if os.path.isfile(candidate):
            return candidate
    return None


def mm_color_target_gizmo_path():
    return _plugin_path_file("mmColorTarget.gizmo")


def mm_color_target_json_path():
    return _plugin_path_file("mmColorTarget_colorspace_transforms.json")


def mm_color_target_available():
    """True when mmColorTarget.gizmo is a direct child of a plugin path."""
    return mm_color_target_gizmo_path() is not None


def _refresh_mm_color_target_nodes():
    """Re-apply the json knob so the gizmo knobChanged loads colorspaces.

    Nuke skips knobChanged when setValue does not change the string, so the
    value is nudged and restored.
    """
    try:
        nodes = nuke.allNodes("mmColorTarget")
    except Exception:
        return
    for node in nodes:
        knob = node.knob("colorspace_jsonfile")
        if knob is None:
            continue
        filename = knob.value() or "mmColorTarget_colorspace_transforms.json"
        try:
            knob.setValue("__reload__")
            knob.setValue(filename)
        except Exception as exc:
            print(
                "[HDRI Template Loader] mmColorTarget refresh failed on %s: %s"
                % (node.name(), exc)
            )


def rewrite_mm_color_target_node(data):
    """Replace the unloaded mmColorTarget node with a 1-input pass-through Group.

    Returns ``(data, replaced)``. ``replaced`` is False when the expected
    node block is not in the script.
    """
    match = _MM_NODE_RE.search(data)
    if match is None:
        return data, False
    newline = b"\r\n" if b"\r\n" in match.group(0) else b"\n"
    lines = [
        b"Group {",
        b" name mmColorTarget",
        b" tile_color 0xffd455ff",
        b' label "<center>placeholder\\nMarco Meyer mmColorTarget v3.1 is not installed\\nPass-through until that gizmo is on the plugin path."',
        b" note_font Verdana",
        b" selected true",
        b" xpos 19449",
        b" ypos -6287",
        b" addUserKnob {20 User}",
        b' addUserKnob {1 colorspace_jsonfile l "colorspace json file"}',
        b" colorspace_jsonfile mmColorTarget_colorspace_transforms.json",
        b"}",
        b" Input {",
        b"  inputs 0",
        b"  name source",
        b" }",
        b" Output {",
        b"  name Output1",
        b" }",
        b"end_group",
    ]
    block = newline.join(lines)
    return data[: match.start()] + block + data[match.end() :], True


def _nk_token(value):
    text = "" if value is None else str(value)
    if text == "" or any(ch.isspace() for ch in text) or any(ch in text for ch in '{}"'):
        escaped = text.replace("\\", "\\\\").replace('"', '\\"')
        return b'"%s"' % escaped.encode("utf-8")
    return text.encode("utf-8")


def rewrite_missing_aces_display(data, display, view):
    """Point the template Write at a display/view that exists in this Nuke.

    Returns ``(data, replaced)``. No-op when the script has no ``display ACES`` line.
    """
    match = _ACES_DISPLAY_RE.search(data)
    if match is None:
        return data, False
    newline = b"\r\n" if b"\r\n" in match.group(0) else b"\n"
    replacement = b"  display %s%s  view %s" % (_nk_token(display), newline, _nk_token(view))
    return data[: match.start()] + replacement + data[match.end() :], True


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
    fd, tmp_path = tempfile.mkstemp(prefix="hdri_template_", suffix=".nk")
    os.close(fd)
    with open(tmp_path, "wb") as handle:
        handle.write(data)
    return tmp_path


def _notify(msg, notify):
    print("[HDRI Template Loader] %s" % msg)
    if notify and nuke.GUI:
        nuke.message(msg)


def paste_template(notify=True):
    """Paste the HDRI template into the current script. Return True on success."""
    path = template_nk_path()
    if not os.path.isfile(path):
        _notify("File not found:\n%s" % path, notify)
        return False

    notes = []
    try:
        with open(path, "rb") as handle:
            data = handle.read()
        if not mm_color_target_available():
            data, replaced = rewrite_mm_color_target_node(data)
            if not replaced:
                raise RuntimeError("mmColorTarget node block not found in %s" % path)
            notes.append(
                "mmColorTarget v3.1 (Marco Meyer) is not installed. "
                "That node was pasted as a pass-through Group."
            )
        if _ACES_DISPLAY_RE.search(data):
            displays, display, view = _default_write_display_view()
            if "ACES" not in displays:
                data, replaced = rewrite_missing_aces_display(data, display, view)
                if replaced:
                    notes.append(
                        "Write display ACES is not in this OCIO config. "
                        "HDR_PREPPER's Write stays raw EXR and uses display %r / view %r."
                        % (display, view)
                    )
        if notes:
            paste_path = _write_temp_script(data)
            tmp_path = paste_path
        else:
            paste_path = path
            tmp_path = None
    except Exception as exc:
        _notify("HDRI Template failed to prepare:\n%s" % exc, notify)
        return False

    try:
        nuke.nodePaste(paste_path.replace("\\", "/"))
        if mm_color_target_available():
            _refresh_mm_color_target_nodes()
    except Exception as exc:
        _notify("HDRI Template failed to load:\n%s" % exc, notify)
        return False
    finally:
        if tmp_path and os.path.isfile(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass

    msg = "HDRI Template Loaded Successfully!"
    if notes:
        msg = msg + "\n\n" + "\n".join(notes)
    _notify(msg, notify)
    return True


def _alignment_center(qt_core):
    qt = qt_core.Qt
    align = getattr(qt, "AlignCenter", None)
    if align is None:
        align = qt.AlignmentFlag.AlignCenter
    return align


def _main_window():
    try:
        from qt_compat import QtWidgets
    except Exception:
        return None
    app = QtWidgets.QApplication.instance()
    # Terminal Nuke exposes a QCoreApplication, which cannot parent widgets.
    if app is None or not hasattr(app, "topLevelWidgets"):
        return None
    for widget in app.topLevelWidgets():
        try:
            if widget.inherits("QMainWindow"):
                return widget
        except Exception:
            continue
    return None


def create_dialog(parent=None):
    """Build the loader dialog. Requires a QApplication (GUI Nuke, or a test app)."""
    from qt_compat import QtCore, QtWidgets

    align = _alignment_center(QtCore)
    if parent is None:
        parent = _main_window()

    class HDRITemplateLoader(QtWidgets.QDialog):
        def __init__(self, parent=None):
            QtWidgets.QDialog.__init__(self, parent)
            self.setObjectName("HDRITemplateLoader")
            self.setWindowTitle("HDRI TEMPLATE LOADER - PramodG")
            self.setMinimumSize(300, 150)
            layout = QtWidgets.QVBoxLayout()
            self.setLayout(layout)

            title_label = QtWidgets.QLabel("HDRI TEMPLATE LOADER")
            title_label.setAlignment(align)
            title_label.setStyleSheet(
                "QLabel {"
                "font-size: 18px;"
                "font-weight: bold;"
                "color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:0,"
                "stop:0 red, stop:0.5 orange, stop:1 purple);"
                "}"
            )
            layout.addWidget(title_label)

            load_btn = QtWidgets.QPushButton("Load HDRI Template")
            load_btn.setStyleSheet(
                "background-color: #5FB878; color: white; font-size: 14px; padding: 8px;"
            )
            load_btn.clicked.connect(self._load)
            layout.addWidget(load_btn)

            credit = QtWidgets.QLabel("Created by PramodG")
            credit.setAlignment(align)
            credit.setStyleSheet("color: #999; font-size: 12px;")
            layout.addWidget(credit)

            links = QtWidgets.QLabel(
                '<a href="https://www.artstation.com/pramod_pro">ArtStation</a> | '
                '<a href="https://www.linkedin.com/in/pramod-g-38064a53/">LinkedIn</a>'
            )
            links.setAlignment(align)
            links.setOpenExternalLinks(True)
            layout.addWidget(links)

        def _load(self):
            paste_template(notify=True)

    return HDRITemplateLoader(parent)


def launch_hdri_loader():
    """Show the dialog in GUI Nuke. In terminal mode, paste the template."""
    global _dialog
    if not nuke.GUI:
        print("[HDRI Template Loader] GUI is off; pasting the template")
        return paste_template(notify=False)
    try:
        if _dialog is not None:
            _dialog.close()
    except Exception:
        pass
    try:
        _dialog = create_dialog()
    except Exception as exc:
        nuke.message("[HDRI Template Loader] dialog failed:\n%s" % exc)
        return None
    _dialog.show()
    _dialog.raise_()
    try:
        _dialog.activateWindow()
    except Exception:
        pass
    return _dialog
