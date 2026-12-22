"""World-view palm surface for the body hands: the shared M_Rigger_WorldSkin that projects the
palm atlas in body space (the camera hands keep M_FP_Palm). The original builder was lost when
Tools/player_surface.py became the Blender surface module; the asset itself is intact."""
import unreal as ue
from materials import ED
def palm_surface(verify):
    path='/Game/Workshop/Player/M_Rigger_WorldSkin'
    obj=ED.load_asset(path)
    if not isinstance(obj,ue.Material):raise ValueError((path,obj))
    return obj
