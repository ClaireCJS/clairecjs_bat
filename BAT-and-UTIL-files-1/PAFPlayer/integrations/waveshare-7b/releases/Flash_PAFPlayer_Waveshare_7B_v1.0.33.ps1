param(
    [ValidatePattern('^COM[1-9][0-9]*$')]
    [string] $Port,
    [switch] $AppOnly,
    [ValidateSet(115200, 460800)]
    [int] $Baud = 460800
)

$ErrorActionPreference = 'Stop'
if ($AppOnly) {
    $imageName = 'PAFPlayer_Waveshare_7B_v1.0.33_app.bin'
    $expectedHash = 'A01EC5C93D83D8B3349809389C6CC0891C77DC57D72110E43C1193FCA1681A79'
    $offset = '0x10000'
} else {
    $imageName = 'PAFPlayer_Waveshare_7B_v1.0.33.bin'
    $expectedHash = 'C63D59DECEC10D1CF9849D39176084BC5FD2A51808575587AE36F1A382A9D94D'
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
