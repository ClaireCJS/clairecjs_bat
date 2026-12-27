param(
    [ValidatePattern('^COM[1-9][0-9]*$')]
    [string] $Port,
    [switch] $AppOnly,
    [ValidateSet(115200, 460800)]
    [int] $Baud = 460800
)

$ErrorActionPreference = 'Stop'
if ($AppOnly) {
    $imageName = 'PAFPlayer_Waveshare_7B_v1.0.29_app.bin'
    $expectedHash = '6F5B9B0569E82B676E0142BE15E1342A7B1AA4E9EDD64D42A2A7A7AB0E9844A4'
    $offset = '0x10000'
} else {
    $imageName = 'PAFPlayer_Waveshare_7B_v1.0.29.bin'
    $expectedHash = '477ED90EBC95258E0468700A12BE93C8A03BF20159D4F00E83A7F25C31ED9086'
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
