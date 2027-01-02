@loadbtm on
@Echo OFF
@on break cancel
@setdos /x0

    
REM old, called the bat file repeatedly which created overhead
        REM for %ee in (%*) do (call c:\bat\validate-environment-variable %ee)

REM Fast-path: check every variable in pure TCC (~0.8 ms/var) and only fall through
REM to the full interactive validate-environment-variable.bat handler for any variable
REM that is undefined, missing on disk, deprecated (.dep), or a relative filename ("."):
        unset /q _VEV_SLOW
        if %# eq 0 goto :Full_Validation
        do _vev_i = 1 to %#
                set _vev_v=%[%_vev_i%]
                iff not defined %_vev_v% then
                        set _VEV_SLOW=%_VEV_SLOW% %_vev_v%
                elseiff "%_vev_v%" == "newline" .or. "%_vev_v%" == "tab" then
                        rem newline/tab are never file locations
                else
                        setdos /x-56
                        set _vev_fv=%@UNQUOTE[%[%_vev_v%]]
                        set _vev_p2=%@INSTR[2,2,"%_vev_fv%___"]
                        iff ":\" == "%_vev_p2%" .or. ":/" == "%_vev_p2%" then
                                if not exist "%_vev_fv%" .and. not isdir "%_vev_fv%" set _VEV_SLOW=%_VEV_SLOW% %_vev_v%
                        elseiff "%_vev_fv%" != " " then
                                set _vev_dot=%@INDEX["%_vev_fv%",.]
                                if %_vev_dot% ge 0 set _VEV_SLOW=%_VEV_SLOW% %_vev_v%
                        endiff
                        setdos /x0
                endiff
        enddo
        unset /q _vev_i _vev_v _vev_fv _vev_p2 _vev_dot
        iff "%_VEV_SLOW%" == "" then
                set ERROR=0
                set any_env_var_validations_failed=0
                set ENVIRONMENT_VALIDATION_FAILED=0
                set ENVIRONMENT_VALIDATION_FAILED_NAME=
                set ENVIRONMENT_VALIDATION_FAILED_VALUE=
                set ERROR_MESSAGE=
                unset /q _VEV_SLOW
                goto :END
        endiff

:Full_Validation
REM new, relies on the VALIDATE_MULTIPLE flag to do the loop internally in validate-environment-variable.bat to reduce overhead
        set  PBATCH2=%_PBATCHNAME
        set  VALIDATE_MULTIPLE=1
        iff defined _VEV_SLOW .and. "%_VEV_SLOW%" != "" then
                call validate-environment-variable %_VEV_SLOW%
        else
                call validate-environment-variable %*
        endiff
        if defined ANSI_CURSOR_VISIBLE echos %ANSI_CURSOR_VISIBLE%
        set  VALIDATE_MULTIPLE=0
        unset /q PBATCH2 _VEV_SLOW
:END
