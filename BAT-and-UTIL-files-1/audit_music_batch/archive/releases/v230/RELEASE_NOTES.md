# audit_music_batch.py v230 — Artwork precedence and review

- Exact track-named artwork takes precedence over a verified album's
  cover/folder image, including numbered tracks released as singles.
  Loose or mixed-release folders do not inherit a common cover by guesswork.
- Normal scans compare embedded artwork with the preferred sidecar.
  Resized and re-encoded copies that still look like the same image are not
  treated as different covers. A different sidecar can replace existing
  art only after explicit approval and only without a resolution loss.
  The prompt shows both images' dimensions and byte sizes, and previews
  the proposed sidecar. It verifies the exact pair again before writing.
- Suspected blank/placeholder artwork, unreadable images, image-format/
  extension mismatches and album-art outliers are reported for manual
  review. Recognized compilations and tracks with their own exact sidecars
  are exempt from the outlier heuristic. These reports never modify art.
- Reducing multiple embedded images to one retains the preferred existing
  image instead of silently substituting a different sidecar.
- Tests use synthetic images and silent MP3/FLAC fixtures, and check
  precedence, resolution retention, approval, backup verification,
  stale approvals, and review-only exceptions.
