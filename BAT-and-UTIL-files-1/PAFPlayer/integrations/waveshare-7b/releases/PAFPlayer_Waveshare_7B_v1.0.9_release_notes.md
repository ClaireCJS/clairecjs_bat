# Bathroom lyrics display v1.0.9

Cover art is fitted inside the display at its original aspect ratio. The network worker tries the original cover first and falls back to the display thumbnail when needed. It scales the image once into a display-sized buffer, removing the cover transform from repeated lyric redraws.
