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
    $imageName = 'PAFPlayer_Waveshare_7B_v1.0.38_app.bin'
    $expectedHash = '9FF88C9B21E271B97A206E80716106718DE47F0817375C0401AF181919479B78'
    if (!$AppOffset) { throw 'Use the fleet web controls for app-only OTA updates, or explicitly supply the verified active partition with -AppOffset. This prevents writing the wrong slot.' }
    $offset = $AppOffset
} else {
    $imageName = 'PAFPlayer_Waveshare_7B_v1.0.38.bin'
    $expectedHash = '252785BB763E1B033F8AC11DDA34A82C3A3E7F562F5EA3DC71E45B9D731D8C9B'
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
