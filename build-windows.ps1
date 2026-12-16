param(
    [string]$Python = (Join-Path $PSScriptRoot '.venv\Scripts\python.exe')
)

$ErrorActionPreference = 'Stop'
$project = $PSScriptRoot
$packaging = Join-Path $project 'build\packaging'
$distribution = Join-Path $project 'dist'
$icon = Join-Path $project 'assets\icons\poker.ico'
New-Item -ItemType Directory -Force -Path $packaging, $distribution | Out-Null

& $Python -m PyInstaller --noconfirm --onedir --windowed --name PokerAnalyzer `
    --icon $icon --add-data "${icon}:assets/icons" `
    --specpath $packaging --workpath $packaging --distpath $distribution `
    (Join-Path $project 'main.py')
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed to build Poker Analyzer.' }

$app = Join-Path $distribution 'PokerAnalyzer'
$licenseFolder = Join-Path $app 'licenses'
New-Item -ItemType Directory -Force -Path $licenseFolder | Out-Null
foreach ($license in 'GPL-3.0.txt', 'LGPL-3.0.txt') {
    Copy-Item -LiteralPath (Join-Path $project "licenses\$license") -Destination $licenseFolder
}

$pythonLicense = & $Python -c 'from pathlib import Path; import sys; print(Path(sys.base_prefix) / "LICENSE.txt")'
if ($LASTEXITCODE -ne 0) { throw 'Could not locate the Python license.' }
Copy-Item -LiteralPath $pythonLicense -Destination (Join-Path $licenseFolder 'Python-LICENSE.txt')
$pyinstallerLicense = & $Python -c 'from importlib.metadata import distribution; d = distribution("pyinstaller"); print(next(d.locate_file(f) for f in d.files if f.name == "COPYING.txt"))'
if ($LASTEXITCODE -ne 0) { throw 'Could not locate the PyInstaller license.' }
Copy-Item -LiteralPath $pyinstallerLicense -Destination (Join-Path $licenseFolder 'PyInstaller-COPYING.txt')
Copy-Item -LiteralPath (Join-Path $project 'THIRD_PARTY_NOTICES.md') -Destination $app

@'
Poker Analyzer · 德州扑克分析器

在 64 位 Windows 上完整解压 ZIP，再双击 PokerAnalyzer.exe。
请保留 EXE 和 _internal 文件夹。无需安装 Python。
顶部菜单可切换简体中文和 English。

Extract the entire ZIP on 64-bit Windows, then double-click PokerAnalyzer.exe.
Keep the EXE and the _internal folder together. Python is not required.
Use the menu at the top to switch languages.

See THIRD_PARTY_NOTICES.md and the licenses directory for license texts and source links.
'@ | Set-Content -LiteralPath (Join-Path $app 'START-HERE.txt') -Encoding utf8

$archive = Join-Path $distribution 'PokerAnalyzer-Windows-x64.zip'
Compress-Archive -LiteralPath $app -DestinationPath $archive -CompressionLevel Optimal -Force
Get-Item -LiteralPath $archive
