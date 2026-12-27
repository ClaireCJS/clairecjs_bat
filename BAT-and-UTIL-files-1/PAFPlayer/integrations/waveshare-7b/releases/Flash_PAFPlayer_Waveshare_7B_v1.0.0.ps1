param(
    [ValidatePattern('^COM[1-9][0-9]*$')]
    [string] $Port
)

$ErrorActionPreference = 'Stop'
$firmwarePath = Join-Path $PSScriptRoot 'PAFPlayer_Waveshare_7B_v1.0.0.bin'
if (-not (Test-Path -LiteralPath $firmwarePath -PathType Leaf)) {
    throw 'Keep this flasher in the same folder as PAFPlayer_Waveshare_7B_v1.0.0.bin.'
}

if (-not (Get-Command py.exe -ErrorAction SilentlyContinue)) {
    throw 'Install Python for Windows with the py launcher, or use the manual flashing command in the release notes.'
}

& py -3 -c 'import esptool' 2>$null
if ($LASTEXITCODE -ne 0) {
    throw 'Install the flashing tool once with py -3 -m pip install esptool==4.11.0'
}

if (-not $Port) {
    & py -3 -m serial.tools.list_ports -v
    $Port = (Read-Host 'Enter the Waveshare USB-to-UART port, for example COM5').Trim()
    if ($Port -notmatch '^COM[1-9][0-9]*$') {
        throw 'Enter a Windows COM port such as COM5.'
    }
}

Write-Host "Flashing PAFPlayer Waveshare 7B v1.0.0 to $Port"
& py -3 -m esptool --chip esp32s3 --port $Port --baud 460800 write_flash 0x0 $firmwarePath
if ($LASTEXITCODE -ne 0) {
    throw 'Flashing failed. Check the selected port and USB data cable, then see recovery in the release notes.'
}
Write-Host 'Flash verified. The display will restart into PAFPlayer.'
