"""Import the storm cicada for the game, into /Game/Workshop/Cicada. Run through Tools/ImportCicada.ps1."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "cicada"))
import unreal_parts

unreal_parts.wings() if unreal_parts.asked("WingOnly") else unreal_parts.cicada("/Game/Workshop/Cicada")
