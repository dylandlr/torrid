"""Boot leather that draws both sides: /OakumClockHelmet/Materials/Boot/M_<slot>. Run Tools/ImportBootSides.ps1

About a third of the visible surface of Oakum's boots faces inward in the supplied mesh, so Unreal leaves it out and the street
shows through. No surface is missing. This copies the boot's materials into our plugin and makes the copies two-sided.
The original materials and mesh are read, never changed.
"""
import os
import unreal

ROOT = os.environ['TORRID_ROOT']
DEST = '/OakumClockHelmet/Materials/Boot'
MESH = '/Game/Workshop/Player/OakumLeather/SK_Rigger_Boot'
eal = unreal.EditorAssetLibrary


def fail(text):
    raise RuntimeError('BOOTSIDES ' + text)


def log(text):
    unreal.log('BOOTSIDES ' + text)


mesh = unreal.load_asset(MESH)
if not mesh:
    fail('cannot load ' + MESH)
slots = {str(m.get_editor_property('material_slot_name')): m.get_editor_property('material_interface') for m in mesh.get_editor_property('materials')}
if not slots:
    fail('the boot has no materials')
made = []
for slot, source in slots.items():
    name = 'M_' + slot
    if not isinstance(source, unreal.Material):
        fail('%s is a %s, expected a plain material' % (slot, type(source).__name__))
    log('%s is %s, two-sided %s' % (slot, source.get_path_name(), source.get_editor_property('two_sided')))
    if source.get_editor_property('two_sided'):
        fail('%s draws both sides already, so the holes have another cause' % slot)
    if os.path.isfile(os.path.join(ROOT, 'Plugins', 'OakumClockHelmet', 'Content', 'Materials', 'Boot', name + '.uasset')):
        fail(name + ' exists already; move it aside to rebuild it')
    copy = unreal.AssetToolsHelpers.get_asset_tools().duplicate_asset(name, DEST, source)
    if not copy:
        fail('could not copy ' + slot)
    copy.set_editor_property('two_sided', True)
    unreal.MaterialEditingLibrary.recompile_material(copy)
    made.append(name)

foreign = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages() if not p.get_name().startswith('/OakumClockHelmet/')]
if foreign:
    unreal.log_warning('BOOTSIDES not saving ' + ', '.join(foreign))
for name in made:
    if not eal.save_asset('%s/%s' % (DEST, name), only_if_is_dirty=False):
        fail('could not save ' + name)
log('OK %d materials' % len(made))
