param(
    [ValidatePattern('^COM[1-9][0-9]*$')]
    [string] $Port,
    [switch] $AppOnly,
    [ValidateSet('0x10000', '0x320000', '0x620000')]
    [string] $AppOffset,
    [ValidateSet(115200, 460800)]
    [int] $Baud = 460800
)

$ErrorActionPreference = 'Stop'
if ($AppOnly) {
    $imageName = 'PAFPlayer_Waveshare_7B_v1.0.37_app.bin'
    $expectedHash = 'C63D510D44FDD34B0421B3A902D69224ED4DD321503F89B33CA16DB465F8D792'
    if (!$AppOffset) { throw 'Use the fleet web controls for app-only OTA updates, or explicitly supply the verified active partition with -AppOffset. This prevents writing the wrong slot.' }
    $offset = $AppOffset
} else {
    $imageName = 'PAFPlayer_Waveshare_7B_v1.0.37.bin'
    $expectedHash = '3EAB59C1AF6E6998221FB9CE97558EF1A90852FA863BCE8F1B592C39CB697E27'
    $offset = '0x0'
}
$image = Join-Path $PSScriptRoot $imageName
if (!(Test-Path -LiteralPath $image -PathType Leaf)) { throw "Keep this flasher beside $imageName." }
if ((Get-FileHash -LiteralPath $image -Algorithm SHA256).Hash -ne $expectedHash) { throw "SHA-256 verification failed for $imageName." }
if (!(Get-Command py.exe -ErrorAction SilentlyContinue)) { throw 'Install Python for Windows with the py launcher.' }
& py -3 -c 'import esptool' 2>$null
if ($LASTEXITCODE -ne 0) { throw 'Install esptool with py -3 -m pip install esptool==4.11.0' }
if (!$Port) {
    & py -3 -m serial.tools.list_ports -v
    $Port = (Read-Host 'Enter the Waveshare USB-to-UART COM port').Trim()
    if ($Port -notmatch '^COM[1-9][0-9]*$') { throw 'Enter a COM port such as COM5.' }
}
Write-Host "Flashing $imageName at $offset on $Port"
& py -3 -m esptool --chip esp32s3 --port $Port --baud $Baud write_flash $offset $image
if ($LASTEXITCODE -ne 0) { throw 'Flashing failed. Check the USB data cable and COM port.' }
Write-Host 'Flashing and verification completed.'
