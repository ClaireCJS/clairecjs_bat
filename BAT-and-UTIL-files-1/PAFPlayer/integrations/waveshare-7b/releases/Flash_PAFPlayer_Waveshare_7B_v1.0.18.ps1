param(
    [ValidatePattern('^COM[1-9][0-9]*$')]
    [string] $Port,
    [switch] $AppOnly,
    [ValidateSet(115200, 460800)]
    [int] $Baud = 460800
)

$ErrorActionPreference = 'Stop'
if ($AppOnly) {
    $imageName = 'PAFPlayer_Waveshare_7B_v1.0.18_app.bin'
    $expectedHash = 'A2B39632340422C3FF99C2E206473827CFB13BC12013F16BDD77C373B6AF3852'
    $offset = '0x10000'
} else {
    $imageName = 'PAFPlayer_Waveshare_7B_v1.0.18.bin'
    $expectedHash = '99DA66D1D856C4ECE892AB910CDE1823BCD3AA0FDAF3EF363EAC0BB35A302B90'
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
