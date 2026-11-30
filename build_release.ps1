# Run from source directory with Python 3.11 and pinned build requirements installed.
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$version='0.10.0-beta'
python -m unittest -q
if($LASTEXITCODE -ne 0){throw 'Tests failed'}
python -m PyInstaller --noconfirm --onedir --windowed --name Einward desktop.py
if($LASTEXITCODE -ne 0){throw 'App build failed'}
Copy-Item README.md,SECURITY.md,COMMERCIAL-READINESS.md,THIRD-PARTY.md dist\Einward
$pyroot=python -c 'import sys; print(sys.base_prefix)'
if(Test-Path "$pyroot\LICENSE.txt"){Copy-Item "$pyroot\LICENSE.txt" dist\Einward\PYTHON-LICENSE.txt}
New-Item -ItemType Directory -Force releases | Out-Null
$zip="releases\Einward-$version-win-x64.zip"
Compress-Archive -Path dist\Einward -DestinationPath $zip -Force
Copy-Item $zip payload.zip -Force
python -c "import hashlib,json,pathlib,zipfile; p=pathlib.Path('payload.zip'); z=zipfile.ZipFile(p); assert z.testzip() is None; assert not any('/missions/' in x or '/workspace/' in x or '/deliveries/' in x or 'team-memory.sqlite3' in x for x in z.namelist()); pathlib.Path('payload.json').write_text(json.dumps({'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}))"
if($LASTEXITCODE -ne 0){throw 'Package validation failed'}
python -m PyInstaller --noconfirm --onefile --windowed --name EinwardSetup --add-data 'payload.zip;.' --add-data 'payload.json;.' setup_windows.py
if($LASTEXITCODE -ne 0){throw 'Setup build failed'}
Copy-Item dist\EinwardSetup.exe "releases\EinwardSetup-$version.exe" -Force
Get-FileHash $zip,"releases\EinwardSetup-$version.exe" -Algorithm SHA256 | ForEach-Object {"$($_.Hash)  $([IO.Path]::GetFileName($_.Path))"} | Set-Content "releases\SHA256-$version.txt"
