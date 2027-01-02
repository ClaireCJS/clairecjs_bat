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
    $imageName = 'PAFPlayer_Waveshare_7B_v1.0.36_app.bin'
    $expectedHash = '5535019E8E55840E51874E8B3D40D5908F44E18384B7AA3334126545BB912BC1'
    if (!$AppOffset) { throw 'Use the fleet web controls for app-only OTA updates, or explicitly supply the verified active partition with -AppOffset. This prevents writing the wrong slot.' }
    $offset = $AppOffset
} else {
    $imageName = 'PAFPlayer_Waveshare_7B_v1.0.36.bin'
    $expectedHash = '69D851B203A8398ACB1C18D2E1899F4D8D35181DF7E30F492E00984A58119600'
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
