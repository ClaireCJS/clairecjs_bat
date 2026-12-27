# Waveshare 7B firmware v1.0.28

Displays with the same saved PAFPlayer address elect a leader on the local network. A touch takes leadership after peers receive its announcement. Followers read playback status, current artwork and the prefetched next cover from the elected display. PAFPlayer’s existing next-art endpoint supplies the cover only.

Settings includes Upside-down mount (180°). Save applies the orientation at the next boot and rotates the touch map with the image. Short titles leave the clock in the upper-right corner. The surrounding lyric lines are larger and the text has a stronger outline.

An elected display serves its installed app image at port 36661. To install it on a follower with OTA slots, send PAF_UPDATE followed by a space and the published 64-character SHA-256 digest to that follower over USB serial. The follower checks the digest and stages the image in an inactive slot before restarting.

Use the app-only image for ordinary settings-preserving upgrades. Firmware received over Wi-Fi requires the new OTA partition layout and a rollback-enabled bootloader. Existing boards require a sparse USB migration before they can apply peer updates. A full image is for new boards.