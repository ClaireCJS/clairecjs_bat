# AcidWarp2030 1.14.0

The tray and visualizer-surface menus now include **Launch ANSiWarp (fullscreen terminal)**. It launches a separate AcidWarp2030.exe --ansi session at the graphical copy's current decade while leaving the graphical process running.

When wt.exe is available, AcidWarp asks Windows Terminal for a new fullscreen window with an ANSiWarp title and the project directory as its starting directory. The command uses Microsoft's documented -w new and -F options. When wt.exe is absent or cannot start, AcidWarp creates a separate Windows console, requests fullscreen, and keeps the window maximized if the console host refuses fullscreen. ANSiWarp's Q confirmation and Ctrl+C/Ctrl+Break exits still work.

Verification: Windows x64 build; a test wt.exe verified the new-window, fullscreen, title, directory, executable and decade arguments from the actual tray command. On this machine, which has no discoverable wt.exe, the real fallback opened an independent ANSiWarp process and its foreground console window was maximized; the graphical controller remained responsive. ANSiWarp and console help regressions passed. The actual Windows Terminal UI could not be exercised here because Terminal was unavailable.

[Windows Terminal command-line options](https://learn.microsoft.com/en-us/windows/terminal/command-line-arguments) document -w new and -F.
