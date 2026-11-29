# Windows upstream baseline

The preserved runnable implementation and SDL dependencies are in [archive/sdl-baseline](../../archive/sdl-baseline). The captured output below is historical; the current native application builds with build/tools/Build.bat and needs no SDL runtime.

Upstream Acid Warp 4.10, dreamlayers/acidwarp commit cf5e52ff7793df1cb2dffaf693b672b66cca3049. The original nine Windows/SDL2 translation units were compiled directly, with optional icon and OpenGL paths omitted. All tracked sources were unchanged. This is a baseline build for development.

## Reproduce the successful build in PowerShell

Requires native i686 MinGW GCC (tested with Strawberry GCC 4.4.3), curl.exe, tar.exe, and the SDL2 2.32.10 MinGW SDK from libsdl-org. The runtime DLL sits beside the executable. The observed SHA-256 for the SDK archive was 83A5D74012311EDC3C0D40EA6FAECBE57AD692AA033FA5DC273CC937E3938FF2.

```powershell
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath 'C:\util2\AcidWarp2030'
$out = 'build/sdl-baseline'
$index = 0
while (Test-Path -LiteralPath $out) { $index++; $out = "build/sdl-baseline ($index)" }
New-Item -ItemType Directory -Path $out | Out-Null
$archive = "$out/SDL2-devel-2.32.10-mingw.tar.gz"
curl.exe -fL --retry 2 -o $archive 'https://github.com/libsdl-org/SDL/releases/download/release-2.32.10/SDL2-devel-2.32.10-mingw.tar.gz'
if ($LASTEXITCODE) { throw "SDL2 download failed: $LASTEXITCODE" }
$sdk = "$out/SDL2-2.32.10/i686-w64-mingw32"
$source = 'src/upstream'
if (Test-Path -LiteralPath $sdk) { throw 'Use a fresh extraction directory' }
tar.exe -xzf $archive -C $out SDL2-2.32.10/i686-w64-mingw32
if ($LASTEXITCODE) { throw 'Extraction failed' }
if (Test-Path -LiteralPath "$out/acidwarp.exe") { throw 'Executable already exists' }
$env:PATH = "C:\strawberry\c\bin;$env:PATH"
& 'C:\strawberry\c\bin\gcc.exe' --version
& 'C:\strawberry\c\bin\gcc.exe' -std=gnu99 -O3 -Wall -Wmissing-prototypes "-I$sdk/include/SDL2" "$source/acidwarp.c" "$source/palinit.c" "$source/rolnfade.c" "$source/display.c" "$source/bit_map.c" "$source/lut.c" "$source/img_int.c" "$source/img_float.c" "$source/draw.c" "-L$sdk/lib" -mwindows -lmingw32 -lSDL2main -lSDL2 -lm -o "$out/acidwarp.exe"
if ($LASTEXITCODE) { throw "GCC failed: $LASTEXITCODE" }
Copy-Item -LiteralPath "$sdk/bin/SDL2.dll" -Destination $out
Get-Item -LiteralPath "$out/acidwarp.exe","$out/SDL2.dll" | Select-Object FullName,Length
```

## Captured build output

GCC exited 0 without compiler or linker diagnostics. Executable SHA-256 was 9D46600CFD3AE1F0918AB631429949232E1506597558E4860310B0E5EAA91548.

```
gcc.exe (GCC) 4.4.3
Copyright (C) 2010 Free Software Foundation, Inc.
This is free software; see the source for copying conditions.  There is NO
warranty; not even for MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.


FullName                                           Length
--------                                           ------
C:\util2\AcidWarp2030\baseline-build\acidwarp.exe  169577
C:\util2\AcidWarp2030\baseline-build\SDL2.dll     1911808
```

## Smoke test

```powershell
$ErrorActionPreference = 'Stop'
$dir = 'C:\util2\AcidWarp2030\archive\sdl-baseline'
$p = Start-Process -FilePath "$dir\acidwarp.exe" -WorkingDirectory $dir -PassThru
Start-Sleep -Seconds 4
$p.Refresh()
if ($p.HasExited) { throw "Exited at startup: $($p.ExitCode)" }
$p | Select-Object Id,MainWindowTitle,MainWindowHandle,Responding | Format-List
if (!$p.MainWindowHandle -or !$p.Responding) { throw 'Expected a responsive window' }
if (!$p.CloseMainWindow() -or !$p.WaitForExit(8000)) { throw 'Window close failed' }
"Normal close exit code: $($p.ExitCode)"
```

```
Id               : 57620
MainWindowTitle  : Acidwarp
MainWindowHandle : 2167060
Responding       : True

Normal close exit code: 0
```

## Initial x64 attempt

Cygwin's x86_64-w64-mingw32-gcc 12.4.0 exited 1. Its cc1.exe could not load cygmpc-3.dll. The switch to the installed native i686 compiler and matching SDK resolved the baseline build. The 64-bit toolchain remains unverified.

## Source map and next milestone

draw.c selects the integer or float generator, both of which compile gen_img.c with different math implementations. The pattern switch is at gen_img.c:102. palinit.c:13 constructs palettes. rolnfade.c rolls channels and applies fades. acidwarp.c:122 drives the timer callback and acidwarp.c:228 waits for ticks. display.c:307 handles fullscreen and display.c:370 already handles Alt+Enter. The SDL2 branch supports desktop fullscreen.

Next milestone: exercise the existing Alt+Enter desktop fullscreen path and confirm it restores the window. Compare a fixed classic scene with the older SDL reference for proportions and palette cadence before changing timing. This run checked GUI startup, responsiveness and normal close only.