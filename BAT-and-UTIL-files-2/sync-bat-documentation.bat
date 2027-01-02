@loadbtm on
@Echo OFF
@on break cancel


rem Configuration: Target DOCs location & List of documentation to sync:
        set DOCS=%BAT%\docs
        set TEMP_DOC_AGPL=%UTIL2%\antigravity-plugins\README.md
        set TEMP_DOC_AGIV=%UTIL2%\antigravity-plugins\plugins\irfanview\README.md
        set TEMP_DOC_AGTY=%UTIL2%\antigravity-plugins\plugins\typora\README.md
        set TEMP_DOC_AMB=%BAT%\audit_music_batch\README.md
        set TEMP_DOC_CCF=%UTIL2%\fonts\Casclairedia Code\README.md
        set TEMP_DOC_C4S=%BAT%\clips4sale_downloader\README.md
        set TEMP_DOC_CMP=%BAT%\txt_comparator.md                      %+ rem Not needed because \bat\*.md is copied, but we will still validate it here
        set TEMP_DOC_GHC=%UTIL2%\google_home_cli\README.md
        set TEMP_DOC_IGF=%BAT%\image_caption_gender_fixer\README.md
        set TEMP_DOC_PAF=%UTIL%\PAFPlayer\PAFPlayer.md

rem Environment validation:
        if not isdir %BAT% .or. not isdir %DOCS% call validate-environment-variables BAT DOCS
        call validate-environment-variables TEMP_DOC_AGPL TEMP_DOC_AGIV TEMP_DOC_AGTY TEMP_DOC_CCF TEMP_DOC_C4S TEMP_DOC_CMP TEMP_DOC_GHC TEMP_DOC_AMB TEMP_DOC_IGF TEMP_DOC_PAF

rem Do the copies in different colors:                                     
        echos %@randcolor_soft[] %+ *copy /u /Ns  %BAT%\*.md       %DOCS%
        echos %@randcolor_soft[] %+ *copy /u /Ns  %TEMP_DOC_C4S%   %DOCS%\clips4sale-preview-downloader.md
        echos %@randcolor_soft[] %+ *copy /u /Ns  %TEMP_DOC_AMB%   %DOCS%\audit-music-batch.md
        echos %@randcolor_soft[] %+ *copy /u /Ns  %TEMP_DOC_IGF%   %DOCS%\image-caption-gender-fixer.md
        echos %@randcolor_soft[] %+ *copy /u /Ns  %TEMP_DOC_PAF%   %DOCS%\PAFPlayer.md
        echos %@randcolor_soft[] %+ *copy /u /Ns "%TEMP_DOC_CCF%"  %DOCS%\casclairedia-code.md
        echos %@randcolor_soft[] %+ *copy /u /Ns  %TEMP_DOC_GHC%   %DOCS%\google-home-cli.md
        echos %@randcolor_soft[] %+ *copy /u /Ns "%TEMP_DOC_AGPL%" %DOCS%\antigravity-plugins.md
        echos %@randcolor_soft[] %+ *copy /u /Ns "%TEMP_DOC_AGIV%" %DOCS%\antigravity-plugin-irfanview.md
        echos %@randcolor_soft[] %+ *copy /u /Ns "%TEMP_DOC_AGTY%" %DOCS%\antigravity-plugin-typora.md
