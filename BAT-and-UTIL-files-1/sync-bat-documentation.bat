@Echo OFF

set DOCS=%BAT%\docs

if not isdir %BAT%  call validate-environment-variable BAT
if not isdir %DOCS% call validate-environment-variable DOCS


set TEMP_DOC_AMB=%BAT%\audit_music_batch\README.md
set TEMP_DOC_CASCLAIREDIA=%UTIL2%\fonts\Casclairedia Code\README.md
set TEMP_DOC_C4S=%BAT%\clips4sale_downloader\README.md
set TEMP_DOC_CMP=%BAT%\txt_comparator.md
set TEMP_DOC_IGF=%BAT%\image_caption_gender_fixer\README.md
set TEMP_DOC_PAF=%UTIL%\PAFPlayer\PAFPlayer.md

call validate-environment-variables TEMP_DOC_CASCLAIREDIA TEMP_DOC_C4STEMP_DOC_CMP TEMP_DOC_AMB TEMP_DOC_IGF TEMP_DOC_PAF

                                     
echos %@randcolor_soft[] %+ *copy /u /Ns  %BAT%\*.md                %DOCS%
echos %@randcolor_soft[] %+ *copy /u /Ns  %TEMP_DOC_C4S%            %DOCS%\clips4sale-preview-downloader.md
echos %@randcolor_soft[] %+ *copy /u /Ns  %TEMP_DOC_AMB%            %DOCS%\audit-music-batch.md
echos %@randcolor_soft[] %+ *copy /u /Ns  %TEMP_DOC_IGF%            %DOCS%\image-caption-gender-fixer.md
echos %@randcolor_soft[] %+ *copy /u /Ns  %TEMP_DOC_PAF%            %DOCS%\PAFPlayer.md
echos %@randcolor_soft[] %+ *copy /u /Ns "%TEMP_DOC_CASCLAIREDIA%"  %DOCS%\casclairedia-code.md 

echos %@randcolor_soft[] %+ *copy /u /Ns "%BAT%\txt_comparator.md" "C:\codex\clairevironment\docs\txt_comparator.md"
