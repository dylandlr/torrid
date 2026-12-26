"""Check the wing material's trial switches without Unreal: a stand-in records what the import asks for."""
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent


class Thing:
    def __init__(self, kind=""):
        self.kind, self.set, self.wires = kind, {}, {}

    def set_editor_property(self, key, value):
        self.set[key] = value


def build(line):
    """Return the wing material and the names of everything that was made or imported."""
    made, touched = [], []
    ue = mock.MagicMock()
    ue.Material = type("Material", (Thing,), {"get_name": lambda s: s.kind})
    ue.Texture2D = type("Texture2D", (Thing,), {})
    ue.SystemLibrary.get_command_line.return_value = line
    ed, graph, tools = ue.get_editor_subsystem.return_value, ue.MaterialEditingLibrary, ue.AssetToolsHelpers.get_asset_tools.return_value
    ed.does_asset_exist.return_value = False
    ue.Paths.convert_relative_path_to_full.return_value = str(ROOT.parent)
    ed.load_asset.side_effect = lambda path: ue.Texture2D(path)
    ed.save_loaded_asset.side_effect = lambda a, **_: touched.append(a.kind) or True

    def create(name, *_):
        made.append(ue.Material(name)); return made[-1]
    tools.create_asset.side_effect = create
    graph.create_material_expression.side_effect = lambda asset, cls, x, y: Thing(str(cls))
    graph.connect_material_expressions.side_effect = lambda a, out, b, pin: b.wires.__setitem__(pin, a) or True
    graph.connect_material_property.side_effect = lambda node, out, prop: made[-1].wires.__setitem__(str(prop), node) or True
    graph.get_material_property_input_node.side_effect = lambda asset, prop: asset.wires[str(prop)]
    graph.recompile_material.return_value = []
    with mock.patch.dict(sys.modules, {"unreal": ue}), mock.patch.object(sys, "path", [str(ROOT / "cicada"), str(ROOT)] + sys.path):
        for name in ("materials", "unreal_parts"):
            sys.modules.pop(name, None)
        import unreal_parts
        unreal_parts.wings()
        for name in ("materials", "unreal_parts"):
            sys.modules.pop(name, None)
    wing = made[-1]
    kinds, queue = [], list(wing.wires.values())
    while queue:
        n = queue.pop(); kinds.append(n.kind); queue += n.wires.values()
    return wing, touched, " ".join(kinds), ue


class WingSwitches(unittest.TestCase):
    def test_only_the_wing_material_is_saved(self):
        self.assertEqual(build("editor -WingOnly -x")[1], ["M_CicadaWing"])

    def test_without_switches_the_wing_is_as_before(self):
        wing, _, kinds, ue = build("editor -WingOnly -x")
        self.assertIs(wing.set["output_translucent_velocity"], True)
        self.assertEqual(wing.set["translucency_pass"], ue.MaterialTranslucencyPass.MTP_AFTER_DOF)
        self.assertNotIn("SceneDepth", kinds)

    def test_late_wing_hides_itself_and_reports_no_motion(self):
        wing, _, kinds, ue = build("editor -WingOnly -WingLate -x")
        self.assertIs(wing.set["output_translucent_velocity"], False)
        self.assertEqual(wing.set["translucency_pass"], ue.MaterialTranslucencyPass.MTP_AFTER_MOTION_BLUR)
        self.assertIn("SceneDepth", kinds)
        self.assertIn("PixelDepth", kinds)

    def test_clip_switch_changes_only_the_clip_value(self):
        before, _, kinds, _ = build("editor -WingOnly -x")
        after, _, same, ue = build("editor -WingOnly -WingClip -x")
        self.assertEqual((before.set["opacity_mask_clip_value"], after.set["opacity_mask_clip_value"]), (.3333, .05))
        self.assertIs(after.set["output_translucent_velocity"], True)
        self.assertEqual(after.set["translucency_pass"], ue.MaterialTranslucencyPass.MTP_AFTER_DOF)
        self.assertEqual(kinds.count("MaterialExpression"), same.count("MaterialExpression"))


if __name__ == "__main__":
    unittest.main()
