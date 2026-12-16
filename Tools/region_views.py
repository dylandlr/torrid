"""Publish the Greater Vey photographs from the staged Unreal walk."""
from pathlib import Path
from fleet_views import root,sheet,frame,ffmpeg
import subprocess
tour='Borough'
log=root/'Saved/Logs/BoroughTour.log'
binary=root/'Builds/Windows/Torrid/Binaries/Win64/Torrid.exe'
assert log.stat().st_mtime>=binary.stat().st_mtime
assert 'TORRID REGION PASS' in log.read_text(errors='replace')
def one(name,filename):
    src=frame(tour,name)
    assert (root/src).stat().st_mtime>=binary.stat().st_mtime
    subprocess.run([str(ffmpeg),'-loglevel','error','-i',src,'-frames:v','1','-q:v','2',
        '-y',str(root/'Previews'/f'{filename}.jpg')],cwd=root,check=True)
for name,out in [('WaterGate','GreaterVey'),('Tram','GreaterVeyTram'),('SaltApron','SaltApron'),('NightMarket','NamelessMarket')]:
    one(name,out)
sheet(tour,['Sewer','NightMarket','Bunker','SaltMine'],2,'EighteenCups',860)
sheet(tour,['Trade','ShopFloor','MarketTrade','MarketFloor'],2,'Shopfronts',860)
sheet(tour,['Kettle','WaterGate','SteamCab','SaltApron','Lobby','Tenants'],3,'AcrossVey',870)
print('Verified published views from staged BoroughTour')

