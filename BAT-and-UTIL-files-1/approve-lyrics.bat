@Echo OFF
 @on break cancel
 
for %%tmpfile in (%.txt) do (
       @call approve-lyric-file.bat "%@unquote[%tmpfile]"
)
