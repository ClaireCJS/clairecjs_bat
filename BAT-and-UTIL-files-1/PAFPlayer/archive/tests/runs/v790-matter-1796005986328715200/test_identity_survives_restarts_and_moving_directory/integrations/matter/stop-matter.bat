@echo off
setlocal
set "PAF_ROOT=%~dp0..\..\"
echo %ansi_color_less_important%%star2% Disabling PAFPlayer Matter support%ansi_color_normal%
call "%PAF_ROOT%PAFPlayer.bat" --matter disable
exit /b %errorlevel%
