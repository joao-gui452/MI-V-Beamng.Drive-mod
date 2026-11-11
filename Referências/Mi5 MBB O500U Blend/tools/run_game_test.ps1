$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$testUser = Join-Path $projectRoot 'build\game_user'
$modFolder = Join-Path $testUser 'mods\unpacked\mi5_o500u'
New-Item -ItemType Directory -Force -Path $modFolder,(Join-Path $testUser 'lua\ge\extensions') | Out-Null
Copy-Item -LiteralPath (Join-Path $projectRoot 'mod\vehicles') -Destination $modFolder -Recurse -Force
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'mi5qa.lua') -Destination (Join-Path $testUser 'lua\ge\extensions\mi5qa.lua') -Force
$game = 'E:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe'
$argsList = @('-userpath', ('"' + $testUser + '"'), '-windowed', '-gfx', 'dx11', '-lua', '"extensions.load(''mi5qa'')"')
$gameProcess = Start-Process -FilePath $game -ArgumentList $argsList -WorkingDirectory (Split-Path (Split-Path $game)) -WindowStyle Hidden -PassThru
Write-Output ('BeamNG test PID: ' + $gameProcess.Id)
Write-Output ('Test user folder: ' + $testUser)
