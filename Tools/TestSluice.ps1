$ErrorActionPreference='Stop'
python -B Tools/studio.py job Review 'Sluice / Windows' 'Testing the standalone build from the cooperative entrance.' running 2 5
python -B Tools/test_valve_keys.py Live --windows
if($LASTEXITCODE){throw 'keys'}
python -B Tools/studio.py job Review 'Sluice / Windows' 'Recording two views of the same pressure drop in the packaged game.' running 3 5
python -B Tools/studio_lathe.py LiveWide --windows --sluice --valve --detail --wide
if($LASTEXITCODE){throw 'wide'}
python -B Tools/studio_lathe.py LiveValve --windows --sluice --valve --detail
if($LASTEXITCODE){throw 'close'}
python -B Tools/check_valve.py Guide GuideWide Sluice LiveValve LiveWide
if($LASTEXITCODE){throw 'motion'}
python -B Tools/studio.py job Review 'Sluice / Windows' 'Testing eight entrances against the previous release.' running 4 5
python -B Tools/studio_lathe.py LiveValve --windows --sluice --detail --rooms
if($LASTEXITCODE){throw 'rooms'}
python -B Tools/studio_paths.py LatheLiveValveRooms
if($LASTEXITCODE){throw 'paths'}
