"""What each family and sound in the bank needs: how many takes, how the clip is cut, how it is mastered.

Levels in the WAVs are even inside the whole bank. How loud a sound is in the game is a separate number (HEARD),
so the mix can be changed without touching a file.
"""
ONE = set('''DH_Hit CI_Takeoff CI_Land CI_Click CI_Drink VS_Blades VS_Pot MC_Drip OB_LampLight OB_Sign UI_Find MC_Burst BL_ReedsRing
PW_Slip OB_Coin UI_Fail MC_TramGong AR_Arm AR_Vent PW_Brine DH_Fall CI_Pass CI_Song CI_Break VS_Joint AR_Seal MC_TramDoors MC_Valve
MC_Hoopoe OB_DoorOpen OB_IronDoorOpen OB_Tap OB_Shutter OB_ShopBell OB_Bottle UI_Done PW_ListenIn PW_ListenOut PW_Still OB_Stamp
MC_TramArrive MC_TramDepart MC_Carriage MC_Hoist MC_TowerBell SP_BellFar SP_ShoutFar SP_BirdBig SP_SteamFar SP_Gust SP_Thunder
SP_Speaker SP_IronGroan SP_BirdSmall SP_Cough SP_TramFar SP_DoorFar SP_Laugh'''.split())   # one event a clip

LOOP = ('AM_', 'WX_', 'DR_', 'LP_')
# A sound that is heard all the time needs the most takes (Dishonored 2 used at least 3, and 10 to 15 for the most heard).
TAKES = dict(FT=10, FO=6, BL=6, DH=4, CI=3, VS=3, AR=4, MC=3, OB=4, UI=3, PW=3, SP=4)
TAKES1 = dict(FT_LandSoft=5, FT_LandHard=5, FT_Scuff=6, FO_MaskOpen=3, FO_MaskClose=3, BL_ReedsRing=2, DH_Step=10, DH_Joint=8,
              VS_Step=8, AR_Step=8, AR_Hit=6, MC_Chuff=6, MC_Drip=6, UI_Move=6, UI_Done=1, UI_Find=2, UI_Fail=1, MC_TowerBell=1,
              PW_Hurt=6, OB_Lock=5, OB_Cup=6, OB_Glass=6)
# Silence, in seconds, that separates two events.
GAP = dict(FT=.13, FO=.3, BL=.25, DH=.2, CI=.6, VS=.25, AR=.35, MC=.6, OB=.35, UI=.2, PW=.9, SP=.9)
GAP1 = dict(FT_LandSoft=.3, FT_LandHard=.35, FT_StairUp=.16, FO_MaskOpen=.4, FO_MaskClose=.4, BL_Draw=.4, BL_Sheathe=.4, BL_HitBrass=.2,
            CI_Click=.3, DH_Fall=.8, CI_Break=.8, AR_Seal=1.5, AR_Vent=.6, MC_Burst=.5, MC_Chuff=.15, MC_Drip=.3, MC_TramArrive=2.5, MC_TramDepart=2.5,
            MC_TramGong=.8, MC_Carriage=2, MC_Hoist=2, MC_TramDoors=1.2, MC_Valve=.9, MC_TowerBell=4, OB_Cup=.25, OB_Glass=.25, OB_IronDoorOpen=1.2,
            OB_IronDoorClose=.8, OB_Bottle=.7, OB_Coin=.6, OB_Tap=1.5, OB_Shutter=1, OB_ShopBell=.8, OB_Stamp=1.6, OB_LampLight=.8, OB_Sign=.8,
            UI_Open=.45, UI_Close=.45, UI_Map=.6, UI_Find=1, UI_Done=1.5, UI_Fail=1, UI_Shutter=.4, PW_Hurt=.4, PW_Flask=.7, PW_Slip=1.2,
            PW_ListenIn=1.5, PW_ListenOut=1.5, PW_Still=1.5, SP_BirdSmall=.7, SP_Cough=.6, SP_BellFar=4, SP_Thunder=3, OB_DoorOpen=1, OB_DoorClose=.6,
            VS_Joint=.7, VS_Blades=.5, VS_Pot=.7, DH_Hit=.6, BL_ReedsRing=1)
# Longest useful take, in seconds. A longer one is a clip that smeared several events together.
LONG = dict(FT=1.1, FO=2.2, BL=2.2, DH=1.2, CI=3.2, VS=1.6, AR=3, MC=4.5, OB=3.5, UI=2.5, PW=4, SP=6)
LONG1 = dict(FT_LandSoft=1.6, FT_LandHard=2, CI_Pass=5, CI_Song=5.2, CI_Break=4, DH_Fall=5, VS_Joint=5, AR_Seal=5.2, MC_TramArrive=12, MC_TramDepart=12,
             MC_Carriage=12, MC_Hoist=11, MC_TramDoors=5.2, MC_Valve=5.2, MC_TowerBell=21, MC_TramGong=3.2, OB_DoorOpen=5.2, OB_IronDoorOpen=5.2,
             OB_Tap=5.2, OB_Shutter=5.2, UI_Done=5.2, UI_Find=3.2, PW_ListenIn=5.2, PW_ListenOut=5.2, PW_Still=5.2, SP_BellFar=22, SP_Thunder=20,
             SP_TramFar=22, SP_IronGroan=17, SP_SteamFar=12, SP_Gust=14, SP_HornFar=9, UI_Map=3.5)
# High-pass and low-pass, Hz. Body sounds are close, with no air and no rumble. Sneaking has no low end at all.
HP = dict(FT=45, FO=95, BL=60, DH=70, CI=250, VS=70, AR=30, MC=35, OB=60, UI=60, PW=30, SP=45, AM=35, WX=40, DR=25, LP=35)
HP1 = dict(FT_SneakStone=190, FT_SneakWood=170, FT_Rug=60, BL_Swing=140, BL_HitBody=50, MC_Drip=300, LP_CicadaWings=250, LP_CicadaFlock=250,
           LP_GearsSmall=180, LP_DryhandIdle=150, LP_Hiss=200, LP_Tap=120, LP_GasLamp=80, LP_MaskBreath=90, SP_BirdBig=250, SP_BirdSmall=350,
           SP_Cough=160, SP_ShoutFar=200, SP_Laugh=160, SP_Speaker=250, SP_Hum=110, OB_ShopBell=250, OB_Glass=200, OB_Page=120, OB_Letter=120)
LP = dict(FO=9000)
LP1 = dict(FT_SneakStone=8000, FT_SneakWood=8000, UI_Move=9000, UI_Back=8000, SP_DoorFar=6500, SP_SteamFar=6000, SP_HammerFar=6500, SP_ShoutFar=5500,
           SP_Laugh=4500, SP_Hum=4000, SP_BellFar=6000, SP_TramFar=5000, LP_Listen=2500, LP_LowLife=1800)
# These are noise from end to end, so noise reduction would eat the sound itself.
RAW = set('SP_Gust SP_SteamFar SP_TramFar PW_Slip PW_Brine PW_Still PW_ListenIn PW_ListenOut MC_Burst MC_Chuff AR_Vent OB_Tap MC_TramArrive MC_TramDepart MC_Carriage CI_Pass CI_Song CI_Drink'.split())
# Usable part of a loop, seconds, where the clip starts or stops something midway.
PART = {}
# Blows and steps: the hit itself must land on the animation's frame, so a quiet rustle before it is cut off.
SNAP = ('FT_', 'DH_Step', 'DH_Hit', 'AR_Step', 'AR_Hit', 'VS_Step', 'BL_Hit', 'BL_Parry', 'PW_Hurt', 'FO_Pickup', 'UI_Move', 'UI_Back', 'UI_Confirm', 'CI_Click')
STEREO = ('AM_', 'WX_', 'DR_', 'UI_', 'PW_')   # everything else is a point in the world


def get(d, name, default=None):
    one = globals().get(d + '1', {})
    return one.get(name, globals()[d].get(name[:2], default))


# How loud each family is in the game: the loudest tenth of a second, in dBFS, before distance. Old steps play at -26, the tower bell at -17.
HEARD = dict(FT=-26, FO=-36, BL=-20, DH=-27, CI=-24, VS=-25, AR=-19, MC=-20, OB=-22, UI=-25, PW=-18, SP=-24, AM=-32, WX=-29, DR=-38, LP=-32)
HEARD1 = dict(FT_SneakStone=-38, FT_SneakWood=-37, FT_CobbleRun=-23, FT_FlagRun=-23, FT_WoodRun=-23, FT_IronRun=-22, FT_LandSoft=-24, FT_LandHard=-18,
              FT_Scuff=-34, FO_CoatRun=-33, FO_Buckle=-40, FO_Leather=-40, FO_MaskOpen=-26, FO_MaskClose=-26, FO_Pickup=-26, DH_Joint=-35, DH_Fall=-21,
              DH_Hit=-20, BL_Swing=-25, BL_SwingHeavy=-22, BL_ReedsRing=-32, BL_Brine=-30, AR_Step=-21, AR_Arm=-26, MC_Drip=-36, MC_TowerBell=-17, MC_Hoopoe=-26,
              MC_TramArrive=-26, MC_TramDepart=-25, MC_Carriage=-26, MC_Hoist=-27, MC_TramDoors=-23, MC_Burst=-22, OB_Bottle=-19, OB_Cup=-29, OB_Glass=-29, OB_Page=-31, OB_Letter=-31, OB_Sign=-28,
              UI_Move=-32, UI_Back=-29, UI_Find=-19, UI_Done=-24, UI_Fail=-19, PW_Hurt=-20,
              # Long sounds are heard as louder than a knock of the same height. A power used all day has to stay airy.
              PW_ListenIn=-29, PW_ListenOut=-31, PW_Slip=-24, PW_Still=-23, PW_Brine=-23, CI_Song=-28, OB_Awning=-28, SP_HornFar=-29, SP_IronGroan=-31,
              SP_TramFar=-31, SP_SteamFar=-29, SP_Gust=-29, SP_Thunder=-21, SP_Cough=-29, SP_Hum=-31, SP_Laugh=-30,
              AM_Works=-28, AM_Hotel=-36, AM_BackStreet=-33, WX_Storm=-25, LP_Listen=-26, LP_LowLife=-24, LP_MaskBreath=-32, LP_DryhandIdle=-38)
SHOT, BED = -18, -25        # what the files themselves are mastered to
RANK = dict(FT='Body', FO='Body', BL='Fight', DH='World', CI='World', VS='World', AR='World', MC='World', OB='World', UI='Signal', PW='Signal', SP='City',
            AM='City', WX='City', DR='City', LP='World')
RANK1 = dict(DH_Step='Body', DH_Joint='Body', DH_Hit='Fight', AR_Hit='Fight', UI_Move='World', UI_Back='World')


def gain(name):
    return round(10 ** ((get('HEARD', name) - (BED if name.startswith(LOOP) else SHOT)) / 20), 3)
