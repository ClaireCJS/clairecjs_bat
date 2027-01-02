@REM                              Edit this one only in c:\bat\
@Echo off
on break cancel
rem echo caller to %0 in %_CWD: %_PBATCHNAME %+ pause


:DESCRIPTION:  Used to package BAT/UTIL/helper files from a personal environment into a development project folder for public deployment
:DESCRIPTION:  Copies specific files to "BAT" folder, in a zip
:USAGE:        SET MANIFEST_FILES=ingest_youtube_album.py download-youtube-album.bat or SET MANIFEST_FILES=NONE
:USAGE:        set SECONDARY_BAT_FILES=%MANIFEST_FILES% validate-in-path.bat delete-largest-file.bat add-ReplayGain-tags.bat add-ReplayGain-tags-to-all-FLACs.bat add-ReplayGain-tags-to-all-MP3s.bat change-into-temp-folder.bat set-latestfilename.bat 
:USAGE:        set SECONDARY_BAT_FILES_2=(in case your list of files is longer than 8192, use additional variables)
:USAGE:        set SECONDARY_UTIL_FILES=metamp3.exe metaflac.exe yt-dlp.exe
:USAGE:        call update-from-BAT-via-manifest.bat set-colors.bat
:DEPENDENCIES: insert-before-each-line.bat





REM     I actually do all my development for this in my personal live command line environment,
REM     so for me, these files actually "live" in "c:\bat\" and just need to be refreshed to my 
REM     local GIT repo beore doing anything significant.  Or really, before doing anything ever.

rem Must have parameter!
        set which_file=
        if "%1" == "" (call fatal_error "%0 must have 1ˢᵗ parameter of target folder for example BAT-and-UTIL-files-1")
        if "%2" != "" (set  which_file=%@UNQUOTE[%2])

rem VALIDATION & SETUP:
        set SOURCE_DIR=%BAT%
        set PROJECT_DIR=%_CWD
        set PROJECT_NAME=%@NAME[%PROJECT_DIR]
        set   COPY=*copy /E /Ns /R /Z
        set   COPY=*copy /E /Ns /R /U
        set   COPY=*copy /E /Ns    /U
        set   COPY=*copy    /Ns    /U
        set   COPY=*copy    /Ns /R /U
        set UPDATE=*copy /q /Ns    /U
        set DELETE=*del /z /q
        rem Some stuff we only need to validate once per command-line sessoin:
        iff "%VALIDATED_UPDATEFROMBATVIAMANIFEST_ENV_ALREADY%" != "1" then
            if not isdir %BAT% .or. not isdir %COPY% call validate-environment-variables BAT COPY
            call validate-in-path important_less success errorlevel insert-before-each-line warning
            set  VALIDATED_UPDATEFROMBATVIAMANIFEST_ENV_ALREADY=1
        endiff
        rem Some stuff we need to validate each and every run:
        if not defined MANIFEST_FILES .or. not isdir %SOURCE_DIR% call validate-environment-variables MANIFEST_FILES SOURCE_DIR 

rem Cosmetic kludge:
        rem no this actually tended to break it! call set-ansi force

rem TELL USER:
        rem cls
        echo.
        call important "Updating: “%PROJECT_NAME%” files: " 
              echo %ANSI_COLOR_IMPORTANT%                 To: %[PROJECT_DIR]%ANSI_COLOR_IMPORTANT_LESS%
              rem too big!          Manifest Files: %MANIFEST_FILES%




rem DO COPIES OF PRIMARY FILES TO PRIMARY PROJECT FOLDER:
        if "%MANIFEST_FILES%" == "NONE" (goto :Manifest_File_Update_Complete)               
                for %myFileFull in (%MANIFEST_FILES%) (
                    set myFile=%@UNQUOTE[%myFileFull]
                    set COMMENT=`rem echo %blink_on%[LOOP] myFileFull is currently=%myFileFull%%blink_off%`
                    echos %@RANDFG[]*
                    if not exist "%SOURCE_DIR%\%myFile%" (call error "Uh oh! Project source file “%italics_on%%myFile%%italics_off%” doesn’t seem to exist in %SOURCE_DIR%")
                    set COMMENT=`rem  Taking this out for a speedup: if exist %myFileFull% (%COLOR_WARNING %+ attrib -r  %myFile% >nul %+ %DELETE% %myFile%)`
                    set COMMENT=`rem color bright black on black`
                    (%COPY% /u %SOURCE_DIR%\%myFile% . )            
                )
                rem call debug "setting files to +r in %_CWD"               
        :Manifest_File_Update_Complete


rem DO SECONDARY FILES, OR SKIP THEM IF WE SAID TO:
        if "%1" == "skip" .or. "%1" == "fast" .or. "%1" == "quick" (shift %+ goto :Skip)
        if "%2" == "skip" .or. "%2" == "fast" .or. "%2" == "quick" (         goto :Skip)

                    rem SHARE REQUIRED BAT, UTIL FILES THAT WE USE, FOR FURTHER SUPPORT, TO SECONDARY PROJECT FOLDER:
                            set SECONDARY_SUBFOLDER_FOLDERNAME=%1
                            rem for %tmptype in (UTIL BAT) do (gosub process_type %tmptype)
                            gosub process_type UTIL
                            gosub process_type BAT

                            rem Stage updated subfolder once (instead of twice), unless caller handles git add itself:
                            iff "1" != "%SKIP_MANIFEST_GIT_ADD%" then
                                    set SKIP_GIT_ADD_VALIDATION_OLD=%SKIP_GIT_ADD_VALIDATION%
                                    set SKIP_GIT_ADD_VALIDATION=1
                                    echo.
                                    call git.bat add %PROJECT_DIR%\%SECONDARY_SUBFOLDER_FOLDERNAME%\*.*
                                    set SKIP_GIT_ADD_VALIDATION=%SKIP_GIT_ADD_VALIDATION_OLD%
                            endiff
        :Skip


goto :END_OF_SUBROUTINES

        :process_type [shared_type]
            if "%DEBUG%" != "0" call print-if-debug "Doing shared_type=“%shared_type%%%newline%%tab%echo        iff not defined SECONDARY_%shared_type%_FILES goto :No_Files_Of_This_Type  [SECONDARY_%shared_type%_FILES = %[SECONDARY_%shared_type%_FILES]] GOAT"
            iff not defined SECONDARY_%shared_type%_FILES then
                call warning "no files of type %shared_type% found????"
                goto /i :No_Files_Of_This_Type
            endiff                
                set                                SOURCE_DIR=c:\%shared_type\
                call validate-environment-variable SOURCE_DIR
                set    OUR_FILELIST=%[SECONDARY_%shared_type%_FILES]
                if "%DEBUG%" != "0" (call print-if-debug "echo  OUR_FILELIST is now %lq%%OUR_FILELIST%%rq%")
                set  OUR_FILELIST_2=%[SECONDARY_%shared_type%_FILES_2]
                set  OUR_FILELIST_3=%[SECONDARY_%shared_type%_FILES_3]
                set  OUR_FILELIST_4=%[SECONDARY_%shared_type%_FILES_4]
                set  OUR_FILELIST_5=%[SECONDARY_%shared_type%_FILES_5]
                set  OUR_FILELIST_6=%[SECONDARY_%shared_type%_FILES_6]
                set  OUR_FILELIST_7=%[SECONDARY_%shared_type%_FILES_7]
                set  OUR_FILELIST_8=%[SECONDARY_%shared_type%_FILES_8]
                set  OUR_FILELIST_9=%[SECONDARY_%shared_type%_FILES_9]
                set OUR_FILELIST_10=%[SECONDARY_%shared_type%_FILES_10]
                iff "" != "%which_file%" then
                        set OUR_FILELIST=%which_file%
                        set OUR_FILELIST_2=
                        set OUR_FILELIST_3=
                        set OUR_FILELIST_4=
                        set OUR_FILELIST_5=
                        set OUR_FILELIST_6=
                        set OUR_FILELIST_7=
                        set OUR_FILELIST_8=
                        set OUR_FILELIST_9=
                        set OUR_FILELIST_10=
                        if "%which_file%" == "docs" (set OUR_FILELIST=docs\*.md docs\outtakes\*)
                endiff


                REM Fast Python directory-diff sync + 1-in-1 incremental rainbow ZIP update (fallback to legacy TCC loop if helper missing):
                        set TARGET_DIR=%PROJECT_DIR%\%SECONDARY_SUBFOLDER_FOLDERNAME%
                        if not exist %TARGET_DIR% mkdir /s %TARGET_DIR%
                        if not isdir %TARGET_DIR% call validate-environment-variable  TARGET_DIR

                        set ZIP_FOLDER=%PROJECT_DIR%\%SECONDARY_SUBFOLDER_FOLDERNAME%\zipped
                        if not isdir %ZIP_FOLDER% mkdir /s %ZIP_FOLDER%
                        set OUR_ZIP=%ZIP_FOLDER%\personal-%shared_type%-files-used-in-this-project.zip
                        set OUR_TXT=%ZIP_FOLDER%\personal-%shared_type%-files-used--------filelist.txt

                        iff exist c:\bat\sync_manifest_files.py then
                                call python.bat c:\bat\sync_manifest_files.py --src "%@RTRIM[\,%SOURCE_DIR%]" --dst "%@RTRIM[\,%TARGET_DIR%]" --label "%shared_type%" --zip "%OUR_ZIP%" --zip-list "%OUR_TXT%" --env-vars OUR_FILELIST OUR_FILELIST_2 OUR_FILELIST_3 OUR_FILELIST_4 OUR_FILELIST_5 OUR_FILELIST_6 OUR_FILELIST_7 OUR_FILELIST_8 OUR_FILELIST_9 OUR_FILELIST_10
                                call errorlevel "sync_manifest_files.py reported missing or failed %shared_type% files!"
                                goto /i :No_Files_Of_This_Type
                        endiff

                REM Legacy fallback: Create individual distribution files of our BATs, UTILs, as needed
                        REM Change into source folder to copy our files
                                    pushd .
                                    %SOURCE_DIR%\
                        REM make target folder
                                    rem call print-if-debug "need to make individual distribution of OUR_FILELIST=“%OUR_FILELIST%”"
                                    echos                  ``
                        REM copy each file
                                    for %%tmp_script_file in (%OUR_FILELIST%  %OUR_FILELIST_2%  %OUR_FILELIST_3%  %OUR_FILELIST_4%  %OUR_FILELIST_5%  %OUR_FILELIST_6%  %OUR_FILELIST_7%  %OUR_FILELIST_8%  %OUR_FILELIST_9%  %OUR_FILELIST_10%) do (gosub UpdateScriptFile "%@UNQUOTE[%tmp_script_file%]")
                                    popd

                        REM file-copying subroutine:
                                    goto :EOS_1
                                    :UpdateScriptFile [file]
                                                set file=%@UNQUOTE[%file]
                                                iff exist "%file%" then
                                                        echos %@random_cursor_color[]%@randfg[].
                                                                 %UPDATE%   "%@UNQUOTE[%file%]"   "%@UNQUOTE[%TARGET_DIR%]\%@UNQUOTE[%file%]"
                                                else
                                                        call error "file doesn’t exist: “%italics_on%%file%%italics_off%”"
                                                endiff
                                    return
                                    :EOS_1

                REM Legacy fallback: Create zip distribution files of our BATs, UTILs, as needed
                        if %@RANDOM[0,10] ne 0 (goto :not_this_time)
                        call validate-environment-variable  ZIP_FOLDER "%0 couldn’t ake zip folder of “%ZIP_FOLDER%”"
                        pushd
                        %SOURCE_DIR%\
                        set ZIP_OPTIONS=/P /F /U
                        if not exist %OUR_ZIP% set ZIP_OPTIONS=/A
                        set ZIP_COMMAND=*zip %ZIP_OPTIONS% %OUR_ZIP% %OUR_FILELIST% %OUR_FILELIST_2% %OUR_FILELIST_3% %OUR_FILELIST_4% %OUR_FILELIST_5% %OUR_FILELIST_6% %OUR_FILELIST_7% %OUR_FILELIST_8% %OUR_FILELIST_9% %OUR_FILELIST_10%
                        echos %@ANSI_MOVE_TO_COL[1]%ANSI_EOL%
                        echo.
                        call important_less "Zipping associated %shared_type% files..."
                        %COLOR_SUCCESS
                        %ZIP_COMMAND% >:u8 zip.out
                        call errorlevel "Zipping our associated %shared_type% filfailed?!"
                        type zip.out |:u8 insert-before-each-line "           "
                        if exist zip.out (%COLOR_REMOVAL% %+ echo ray|del /q /r zip.out%>nul)
                        echo.>& nul
                        *unzip /v %OUR_ZIP%  |:u8  call cygsort --ignore-case -k5  > "%OUR_TXT"
                        call errorlevel "Unzipping our associated %shared_type% file failed?!"
                        call validate-environment-variable OUR_ZIP OUR_TXT
                        popd

                        :not_this_time
                                
                :No_Files_Of_This_Type                
        return
        
:END_OF_SUBROUTINES







rem reset our values so they don’t accidentally get re-used, and CELEBRATE:
        set  MANIFEST_FILES=
        set  SECONDARY_BAT_FILES=
        set  SECONDARY_UTIL_FILES=
        call success "Successfully updated from personal to “%ITALICS%%PROJECT_NAME%%ITALICS_OFF%”"
        echo.
        %PROJECT_DIR%\




rem echo %ansi_color_removal%👻 leaving %0 in %_CWD tha was called by %_PBATCHNAME%ansi_color_normal% %+ pause
