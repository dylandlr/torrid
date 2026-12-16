"""Upgrade the two existing player outfits to the world shader. No reimport of geometry."""
import unreal as ue
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from player_surface import palm_surface
from materials import ED,save,props
verify='-checkarms' in ue.SystemLibrary.get_command_line().lower()
surface=palm_surface(verify)
for edition in ('Rigger','SaltRunner'):
    mesh=ED.load_asset('/Game/Workshop/Player/'+edition+'/SK_Rigger_Gloves')
    slots=mesh.get_editor_property('materials')
    match=[i for i,s in enumerate(slots) if str(s.get_editor_property('material_slot_name')).split('.')[0]=='RiggerPalm']
    assert len(match)==1
    i=match[0]
    old=slots[i].get_editor_property('material_interface')
    if verify:assert old==surface
    elif old!=surface:
        assert old.get_path_name()=='/Game/Workshop/FirstPerson/M_FP_Nail.M_FP_Nail'
        val=slots[i].copy()
        props(val,material_interface=surface)
        slots[i]=val
        props(mesh,materials=slots)
        save(mesh)
    ue.log('RIGGER_SKIN '+edition+' '+surface.get_name())
ue.log('RIGGER_OK WorldSkin')
