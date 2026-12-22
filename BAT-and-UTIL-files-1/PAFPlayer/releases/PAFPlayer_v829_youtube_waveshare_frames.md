# PAFPlayer V829 - YouTube pictures on Waveshare

The Waveshare display feed now follows a foreground YouTube browser window on Windows and refreshes its screenshot about every five seconds. VLC retains priority. When the browser is no longer eligible, the display returns to the music feed.

The capture includes visible browser content. Fullscreen video gives the cleanest result. Detection uses the browser executable and window title, so non-playing YouTube pages may also qualify. Pillow and an interactive Windows desktop are required. Screenshots travel over the existing PAFPlayer web connection.
