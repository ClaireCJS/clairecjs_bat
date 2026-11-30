# PAFPlayer V781

November 28, 2026

PAFPlayer stores reversed audio, track analysis, and compiled playback workers
in `%TEMP%\PAFPlayer\runtime-cache\<installation-id>`. Start this version to
migrate the `runtime/cache` directory beside the player on first use. PAFPlayer
preserves conflicting filenames and can rebuild the cache after Windows clears
temporary files.

The app-private Python runtime and default model store still live under the
installation's `runtime` directory. Explicit model locations remain in use.

[Player documentation](../docs/README.md)
