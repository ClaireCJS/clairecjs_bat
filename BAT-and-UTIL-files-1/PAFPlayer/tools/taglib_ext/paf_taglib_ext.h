/* SPDX-License-Identifier: MPL-1.1
 * Minimal PAFPlayer C helper extensions compiled alongside upstream TagLib 2.3.2
 * tag_c.cpp into runtime/support/taglib/tag_c.dll.
 *
 * Provides only the four operations absent from stock tag_c.h:
 *   - millisecond audio duration
 *   - ID3v2 frame enumeration (matching Alt+3 raw tag browser output)
 *   - embedded plain/timed lyrics read & write (ID3v2, MP4, PropertyMap)
 *   - ReplayGain key/value enumeration including ID3v2 TXXX and MP4 freeform atoms
 *
 * All returned char* strings are freed with taglib_free().
 * All returned char** arrays are freed with taglib_property_free().
 */
#ifndef PAF_TAGLIB_EXT_H
#define PAF_TAGLIB_EXT_H

#include "tag_c.h"

#ifdef __cplusplus
extern "C" {
#endif

int paf_taglib_duration_ms(const TagLib_File *file);

/* Returns NULL-terminated flat array of 5-tuples:
 *   [display_key, frame_id, value_or_byte_length, mime, description, ...]
 * Free with taglib_property_free(). */
char **paf_taglib_id3v2_frames(const TagLib_File *file);

/* Outputs heap-allocated UTF-8 strings for plain, timed, and format fields.
 * Pass NULL for any output not needed. Free non-NULL outputs with taglib_free().
 * Returns 1 if file was valid and inspected, 0 otherwise. */
int paf_taglib_read_lyrics(
    const TagLib_File *file,
    char **plain_out,
    char **timed_out,
    char **format_out);

/* Writes embedded plain/timed lyric tags and saves the file.
 * A NULL input pointer leaves that field untouched (for MP4/PropertyMap) or
 * cleared per ID3v2 PAFPlayer convention; pass "" to store an empty value.
 * Returns TRUE on save success. */
BOOL paf_taglib_write_lyrics(
    TagLib_File *file,
    const char *plain,
    const char *timed,
    const char *timed_format,
    BOOL save_id3v23);

/* Returns NULL-terminated flat array of [key, value, ...] pairs covering
 * PropertyMap, ID3v2 TXXX frames, and MP4 freeform ReplayGain items.
 * Free with taglib_property_free(). */
char **paf_taglib_replaygain_items(const TagLib_File *file);

#ifdef __cplusplus
}
#endif

#endif /* PAF_TAGLIB_EXT_H */
