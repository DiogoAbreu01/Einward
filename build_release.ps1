# Run with the approved Python 3.14.10 build environment and pinned dependencies.
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$version='0.16.0-beta'
python -c "import sys; assert sys.version_info[:3] == (3,14,10), 'Approved runtime required'"
if($LASTEXITCODE -ne 0){throw 'Runtime security gate failed'}
python -m unittest -q
if($LASTEXITCODE -ne 0){throw 'Tests failed'}
python -m PyInstaller --clean --noconfirm --onedir --windowed --name Einward desktop.py
if($LASTEXITCODE -ne 0){throw 'App build failed'}
Copy-Item README.md,SECURITY.md,COMMERCIAL-READINESS.md,THIRD-PARTY.md,PRODUCTS.md dist\Einward
$pyroot=python -c 'import sys; print(sys.base_prefix)'
if(Test-Path "$pyroot\LICENSE.txt"){Copy-Item "$pyroot\LICENSE.txt" dist\Einward\PYTHON-LICENSE.txt}
$site=python -c "import sysconfig; print(sysconfig.get_path('purelib'))"
if($LASTEXITCODE -ne 0 -or !(Test-Path $site)){throw 'Cannot locate dependency notices'}
$notice=Join-Path $PSScriptRoot 'dist\Einward\third-party-notices'
New-Item -ItemType Directory -Force $notice | Out-Null
Get-ChildItem $site -Directory -Filter '*.dist-info' | Where-Object {$_.Name -match '^(cryptography|cffi|pycparser)-'} | ForEach-Object {
    $dest=Join-Path $notice $_.Name
    New-Item -ItemType Directory -Force $dest | Out-Null
    Get-ChildItem $_.FullName -Recurse -File | Where-Object {$_.Name -match 'LICENSE|COPYING|NOTICE'} | ForEach-Object {Copy-Item $_.FullName $dest}
}
New-Item -ItemType Directory -Force releases | Out-Null
$zip="releases\Einward-$version-win-x64.zip"
Compress-Archive -Path dist\Einward -DestinationPath $zip -Force
Copy-Item $zip payload.zip -Force
python -c "import hashlib,json,pathlib,zipfile; p=pathlib.Path('payload.zip'); z=zipfile.ZipFile(p); assert z.testzip() is None; assert not any('/missions/' in x or '/workspace/' in x or '/deliveries/' in x or 'team-memory.sqlite3' in x or '/activation.json' in x or 'license_admin' in x or x.endswith('.pem') or x.endswith('.key') for x in z.namelist()); pathlib.Path('payload.json').write_text(json.dumps({'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}))"
if($LASTEXITCODE -ne 0){throw 'Package validation failed'}
python -m PyInstaller --clean --noconfirm --onefile --windowed --name EinwardSetup --add-data 'payload.zip;.' --add-data 'payload.json;.' setup_windows.py
if($LASTEXITCODE -ne 0){throw 'Setup build failed'}
Copy-Item dist\EinwardSetup.exe "releases\EinwardSetup-$version.exe" -Force
Get-FileHash $zip,"releases\EinwardSetup-$version.exe" -Algorithm SHA256 | ForEach-Object {"$($_.Hash)  $([IO.Path]::GetFileName($_.Path))"} | Set-Content "releases\SHA256-$version.txt"
