"""Q-0250 focused native Atlas fallback and pick-callback regression.

Run on Windows with the desktop package installed:
  set QT_QPA_PLATFORM=offscreen
  python -m unittest discover -s tests -p test_q0250_atlas_picking.py -v

This is NOT proof of GPU ray intersection or Windows native paint acceptance.
That requires a real VTK viewport, mouse ray hit and Windows screenshot.
"""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "desktop" / "src"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from aetherion_desktop.atlas3d import BodyAtlas3D, approved_models


class AtlasPickingFallbackTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_verified_geometry_falls_back_to_real_keyboard_list(self):
        models = approved_models()
        self.assertTrue(models, "No SHA-verified approved mesh; cannot claim 2D fallback")
        with patch(
            "aetherion_desktop.render3d.backend_policy.load_native_renderer",
            side_effect=ImportError("VTK intentionally unavailable for fallback QA"),
        ):
            widget = BodyAtlas3D(locale="en")
            try:
                self.assertIsNone(widget.viewer)
                fallback = widget.fallback_2d
                self.assertIsNotNone(fallback, "Missing genuine Qt 2D fallback")
                self.assertEqual(fallback.objectName(), "aetherionAnatomy2D")
                self.assertIn("2D", widget.status.text())
                self.assertTrue(fallback.structures.count() > 0)
                self.assertEqual(fallback.structures.focusPolicy(), Qt.FocusPolicy.StrongFocus)
                selected = fallback.current_id()
                self.assertIn(selected, widget.models)
                self.assertTrue(fallback.source_button.isEnabled())
                self.assertIn("SHA-256", fallback.provenance.text())

                # Keyboard activation must select a real model identity.
                events = []
                fallback.structure_selected.connect(events.append)
                fallback._activate(fallback.structures.currentItem())
                self.assertEqual(events, [selected])
                self.assertEqual(widget._active_id, selected)
                self.assertIn("2D", widget.status.text())

                # Switching locale must preserve identity and evidence.
                widget.set_locale("vi")
                self.assertEqual(fallback.current_id(), selected)
                self.assertEqual(widget._active_id, selected)
                self.assertIn("SHA-256", fallback.provenance.text())

                # The mesh-pick callback is a separate 3D event, never
                # synthesized by the 2D keyboard path.
                widget.set_locale("en")
                widget.on_pick(None)
                self.assertIn("2D", widget.status.text())
            finally:
                widget.close()

    def test_pick_callback_requires_real_non_null_mesh(self):
        with patch("aetherion_desktop.atlas3d.approved_models", return_value=[]):
            widget = BodyAtlas3D(locale="en")
            try:
                widget._active_id = "fixture"
                widget.selector.addItem("Fixture", "fixture")
                widget.status.setText("before")
                widget.on_pick(None)
                self.assertEqual(widget.status.text(), "before")
                widget.on_pick(object())
                self.assertIn("Selected", widget.status.text())
            finally:
                widget.close()


if __name__ == "__main__":
    unittest.main()
