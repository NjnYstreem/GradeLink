param([string]$Python='python',[switch]$PortableOnly)
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
Set-Location -LiteralPath $root
& $Python -c "import sys,struct,os; assert os.name=='nt' and sys.version_info >= (3,10) and struct.calcsize('P')==8, 'Use 64-bit Python 3.10+ on Windows'"
if ($LASTEXITCODE -ne 0) { throw 'A supported 64-bit Python for Windows is required.' }
$venv=Join-Path $root '.build-venv'
if (-not (Test-Path -LiteralPath (Join-Path $venv 'Scripts\python.exe'))) {
    & $Python -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw 'Could not create build environment.' }
}
$py=Join-Path $venv 'Scripts\python.exe'
& $py -m pip install -r requirements-build.txt
if ($LASTEXITCODE -ne 0) { throw 'Build dependencies failed to install.' }
& $py -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw 'Core tests failed; aborting build.' }
$build=Join-Path $root 'build'
$release=Join-Path $build 'release'
New-Item -ItemType Directory -Path $release -Force | Out-Null
& $py -m PyInstaller --noconfirm --clean --onedir --windowed --name GradeLink --distpath "$build\dist" --workpath "$build\work" --specpath $build --add-data "${root}\panel.html:." --add-data "${root}\assets:assets" --icon "$root\assets\gradelink.ico" --collect-submodules mss --collect-submodules qrcode "$root\GradeLink App.pyw"
if ($LASTEXITCODE -ne 0) { throw 'EXE build failed.' }
$app=Join-Path $build 'dist\GradeLink'
foreach ($name in @('LICENSE','README.md','Allow_WiFi.bat','Allow_WiFi.ps1','Remove_WiFi.bat')) {
    Copy-Item -LiteralPath (Join-Path $root $name) -Destination $app -Force
}
& $py scripts/collect_notices.py (Join-Path $app 'third_party_notices')
if ($LASTEXITCODE -ne 0) { throw 'Could not collect third-party notices.' }
$portable=Join-Path $release 'GradeLink-1.0.1-Windows-x64-Portable.zip'
Compress-Archive -Path $app -DestinationPath $portable -Force
Write-Host "Portable build: $portable"
if (-not $PortableOnly) {
    $iscc=Get-Command ISCC.exe -ErrorAction SilentlyContinue
    if ($iscc) { $compiler=$iscc.Source }
    else {
        $compiler=Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'
        if (-not (Test-Path -LiteralPath $compiler)) { throw 'Portable EXE is ready. Install Inno Setup 6.3+ to generate the installer, or select -PortableOnly.' }
    }
    & $compiler (Join-Path $root 'installer\GradeLink.iss')
    if ($LASTEXITCODE -ne 0) { throw 'Installer compilation failed.' }
    Write-Host "Installer: $release\GradeLink-1.0.1-Setup-x64.exe"
}
Get-ChildItem -LiteralPath $release -File | Where-Object { $_.Extension -in '.zip','.exe' } | ForEach-Object {
    $hash=Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256
    "$($hash.Hash.ToLowerInvariant())  $($_.Name)" | Set-Content -LiteralPath ($_.FullName+'.sha256') -Encoding ASCII
}
