@Echo OFF
@on break cancel

rem Launch Typora detached from the TCC console (and non-elevated so Explorer drag-and-drop works):
        set TYPORA_EXE=%LOCALAPPDATA%\Programs\Typora\Typora.exe
        if not exist "%TYPORA_EXE%" (
                call error "Typora not found at %TYPORA_EXE%"
                goto :END
        )

        set HSTART_EXE=
        if defined UTIL if exist "%UTIL%\hstart64.exe" set HSTART_EXE=%UTIL%\hstart64.exe
        if "%HSTART_EXE%" == "" if exist "C:\UTIL\hstart64.exe" set HSTART_EXE=C:\UTIL\hstart64.exe

        set TARGET=%@UNQUOTE[%1]
        iff "%HSTART_EXE%" != "" then
                iff "%TARGET%" == "" then
                        "%HSTART_EXE%" /nonelevated /d="%_CWD" ""%TYPORA_EXE%""
                elseiff "%2" == "" then
                        "%HSTART_EXE%" /nonelevated /d="%_CWD" ""%TYPORA_EXE%" "%TARGET%""
                else
                        "%HSTART_EXE%" /nonelevated /d="%_CWD" ""%TYPORA_EXE%" %*"
                endiff
        else
                iff "%TARGET%" == "" then
                        *start "Typora" "%TYPORA_EXE%"
                else
                        *start "Typora" "%TYPORA_EXE%" %*
                endiff
        endiff

:END
