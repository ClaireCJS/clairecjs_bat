param(
    [ValidatePattern('^COM[1-9][0-9]*$')]
    [string] $Port,
    [switch] $AppOnly,
    [ValidateSet(115200, 460800)]
    [int] $Baud = 460800
)

$ErrorActionPreference = 'Stop'
if ($AppOnly) {
    $imageName = 'PAFPlayer_Waveshare_7B_v1.0.22_app.bin'
    $expectedHash = '0F52A438267B16229C2D697807964AB4A1D17620E27A0F23B73C8E5F9A977C32'
    $offset = '0x10000'
} else {
    $imageName = 'PAFPlayer_Waveshare_7B_v1.0.22.bin'
    $expectedHash = 'C764EE660A5FCA4A52F14BBF534A3F987316622211910BD8B6FDF56F95AFE8CC'
    $offset = '0x0'
}
$image = Join-Path $PSScriptRoot $imageName
if (!(Test-Path -LiteralPath $image -PathType Leaf)) {
    throw "Keep this flasher beside $imageName."
}
if ((Get-FileHash -LiteralPath $image -Algorithm SHA256).Hash -ne $expectedHash) {
    throw "SHA-256 verification failed for $imageName."
}
if (!(Get-Command py.exe -ErrorAction SilentlyContinue)) {
    throw 'Install Python for Windows with the py launcher, or use Espressif Flash Download Tool.'
}
& py -3 -c 'import esptool' 2>$null
if ($LASTEXITCODE -ne 0) {
    throw 'Install esptool with py -3 -m pip install esptool==4.11.0'
}
if (!$Port) {
    & py -3 -m serial.tools.list_ports -v
    $Port = (Read-Host 'Enter the Waveshare USB-to-UART COM port').Trim()
    if ($Port -notmatch '^COM[1-9][0-9]*$') {
        throw 'Enter a Windows COM port such as COM5.'
    }
}

Write-Host "Flashing $imageName at $offset on $Port"
& py -3 -m esptool --chip esp32s3 --port $Port --baud $Baud write_flash $offset $image
if ($LASTEXITCODE -ne 0) {
    throw 'Flashing failed. Check the USB data cable, COM port and download-mode steps in the release notes.'
}
Write-Host 'Flashing and verification completed.'
