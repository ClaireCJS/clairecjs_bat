@Echo OFF

                     set SCR=PAFPlayer.SCR
if not exist "%SCR%" set SCR=%UTIL%\PAFPlayer\screensaver\PAFPlayer.SCR
             "%SCR%" /s


