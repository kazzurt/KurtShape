"""Document observers must not read ``Object`` on a view provider FreeCAD is still building.

In FreeCAD 1.1.4 a view provider reports property changes from its C++ constructor, before a
model object is attached. Its ``Object`` getter does not check for that. On Windows the access
violation is translated into a Python exception; on macOS and Linux the process dies, which
stopped the desktop app at startup (macOS support, 2026-12-01). These cases pin the rule with
recorded providers; the real notifications are exercised by the GUI recipes ``cylinder-seams``,
``sketch-regions``, ``sketch-dimension-point-colors`` and ``unused-sketch-visibility`` and by
the Mac desktop check (``tools/ci/check_macos_gui.py``).
"""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

import support  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import FreeCAD as App
from kurtshape import cylinder_seams, sketch_colors, sketch_history
from kurtshape.bodies import observed_model_object


class Provider:
    """A recorded view provider; ``model`` None is one whose constructor is still running."""
    TypeId = "PartGui::ViewProviderPartExt"

    def __init__(self, model=None):
        self.model = model
        self.object_reads = 0

    def isDerivedFrom(self, name):
        return name == "Gui::ViewProvider"

    @property
    def Document(self):
        if self.model is None:
            raise RuntimeError("View provider detached")
        return SimpleNamespace(Document=self.model.Document)

    @property
    def Object(self):
        self.object_reads += 1
        if self.model is None:
            raise RuntimeError("the native getter dereferences a null object here")
        return self.model


def model(name="Pad", document="Doc"):
    return SimpleNamespace(Name=name, Document=SimpleNamespace(Name=document), TypeId="PartDesign::Pad",
                           isDerivedFrom=lambda kind: kind in {"App::DocumentObject", "Part::Feature"})


class ObserverSubjectTests(unittest.TestCase):
    def test_a_model_object_is_returned_as_it_is(self):
        doc = App.newDocument("ObserverSubject")
        try:
            feature = doc.addObject("Part::Feature", "Solid")
            self.assertIs(observed_model_object(feature), feature)
        finally:
            App.closeDocument(doc.Name)

    def test_an_attached_provider_resolves_to_its_model_object(self):
        pad = model()
        self.assertIs(observed_model_object(Provider(pad)), pad)

    def test_an_unattached_provider_resolves_to_nothing_without_reading_object(self):
        nascent = Provider()
        self.assertIsNone(observed_model_object(nascent))
        self.assertEqual(nascent.object_reads, 0)

    def test_a_provider_without_a_model_binding_resolves_to_nothing(self):
        plain = SimpleNamespace(isDerivedFrom=lambda kind: False)  # no Document, no Object
        self.assertIsNone(observed_model_object(plain))

    def test_cylinder_seams_ignores_an_unattached_provider(self):
        seams = cylinder_seams.CylinderSeams.__new__(cylinder_seams.CylinderSeams)
        seams.closed, seams.pending, seams.entries = False, {}, {}
        seams.timer = SimpleNamespace(isActive=lambda: True, start=lambda *args: None)
        nascent = Provider()
        seams.slotCreatedObject(nascent)
        seams.slotChangedObject(nascent, "Visibility")
        seams.slotDeletedObject(nascent)
        self.assertEqual((nascent.object_reads, seams.pending), (0, {}))
        pad = model()
        seams.slotChangedObject(Provider(pad), "Visibility")
        self.assertEqual(list(seams.pending), [("Doc", "Pad")])
        seams.slotDeletedObject(pad)
        self.assertEqual(seams.pending, {})

    def test_sketch_colors_compares_from_the_tracked_sketch(self):
        colors = sketch_colors.NativeSketchColors.__new__(sketch_colors.NativeSketchColors)
        view = Provider()
        colors.sketch = SimpleNamespace(ViewObject=view)
        colors.mapping_dirty = colors.bindings_dirty = False
        nascent = Provider()
        colors.slotChangedObject(nascent, "Visibility")
        colors.slotDeletedObject(nascent)
        self.assertEqual((nascent.object_reads, colors.mapping_dirty, colors.sketch.ViewObject), (0, False, view))
        colors.slotChangedObject(view, "Visibility")
        self.assertTrue(colors.mapping_dirty and colors.bindings_dirty)
        colors.mapping_dirty = colors.bindings_dirty = False
        colors.slotChangedObject(colors.sketch, "Geometry")
        self.assertTrue(colors.mapping_dirty and colors.bindings_dirty)
        self.assertEqual(view.object_reads, 0)

    def test_historical_sketch_view_ignores_an_unattached_provider(self):
        history = sketch_history.HistoricalSketchView()
        history.document_name, history.desired, history.dirty = "Doc", {"Pad": True}, False
        nascent = Provider()
        history.slotChangedObject(nascent, "Visibility")
        self.assertEqual((nascent.object_reads, history.dirty), (0, False))
        history.slotChangedObject(Provider(model("Other")), "Visibility")
        self.assertFalse(history.dirty)
        history.slotChangedObject(Provider(model()), "Visibility")
        self.assertTrue(history.dirty)


if __name__ == "__main__":
    unittest.main()
