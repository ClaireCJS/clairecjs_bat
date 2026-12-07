# AcidWarp2030 1.15.0

The tray and visualizer-surface Settings menus now include a checked **Start with Windows** toggle. It is off until explicitly selected. Enabling creates a per-user `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` value named `Claire.AcidWarp2030` containing the quoted path to the running executable. Windows launches it at sign-in with the application's saved startup decade and fullscreen defaults. Disabling removes only that value. No administrator rights or INI changes are required.

The menu reads the registry state when opened, and toggling reports success in the upper-left feedback overlay. Windows may delay Run entries at sign-in, and Task Manager can separately disable startup apps. After moving the executable, toggle the option off and back on to update the path.

Verification: Windows x64 build; live tray-menu test checked the initial state, enabled and disabled the Run value, verified the quoted executable path and checkmark, confirmed the GUI stayed responsive, and restored the original registry state. The installation remains opted out. The console help, tray ANSiWarp launcher, and folder/documentation audits also passed. A full sign-out/sign-in test was not performed.

[Microsoft's Run and RunOnce documentation](https://learn.microsoft.com/windows/win32/setupapi/run-and-runonce-registry-keys) describes the per-user Run key.
