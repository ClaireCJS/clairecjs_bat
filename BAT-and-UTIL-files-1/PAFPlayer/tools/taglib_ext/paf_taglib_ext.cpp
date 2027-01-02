/* SPDX-License-Identifier: MPL-1.1
 * Minimal PAFPlayer C helper extensions for TagLib 2.3.2.
 * See paf_taglib_ext.h for API and memory ownership rules.
 */
#include "paf_taglib_ext.h"

#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

#include "audioproperties.h"
#include "attachedpictureframe.h"
#include "fileref.h"
#include "generalencapsulatedobjectframe.h"
#include "id3v2frame.h"
#include "id3v2header.h"
#include "id3v2tag.h"
#include "mp4file.h"
#include "mp4item.h"
#include "mp4tag.h"
#include "mpegfile.h"
#include "privateframe.h"
#include "textidentificationframe.h"
#include "tpropertymap.h"
#include "tstring.h"
#include "tstringlist.h"
#include "unsynchronizedlyricsframe.h"

using namespace TagLib;

namespace {

char *dupUtf8(const String &s) {
  const std::string utf8 = s.to8Bit(true);
#ifdef _MSC_VER
  return ::_strdup(utf8.c_str());
#else
  return ::strdup(utf8.c_str());
#endif
}

char *dupStd(const std::string &s) {
#ifdef _MSC_VER
  return ::_strdup(s.c_str());
#else
  return ::strdup(s.c_str());
#endif
}

char **toCStringArray(const std::vector<std::string> &items) {
  if(items.empty()) {
    return nullptr;
  }
  auto arr = static_cast<char **>(std::malloc(sizeof(char *) * (items.size() + 1)));
  if(!arr) {
    return nullptr;
  }
  for(size_t i = 0; i < items.size(); ++i) {
    arr[i] = dupStd(items[i]);
  }
  arr[items.size()] = nullptr;
  return arr;
}

std::string toLowerAscii(std::string s) {
  for(char &c : s) {
    if(c >= 'A' && c <= 'Z') {
      c = static_cast<char>(c - 'A' + 'a');
    }
  }
  return s;
}

String findId3Txxx(ID3v2::Tag *tag, const String &desc) {
  if(!tag) {
    return String();
  }
  const auto *frame = ID3v2::UserTextIdentificationFrame::find(tag, desc);
  if(!frame) {
    return String();
  }
  const StringList fields = frame->fieldList();
  if(fields.size() >= 2) {
    return fields[1];
  }
  return String();
}

void removeId3Txxx(ID3v2::Tag *tag, const String &desc) {
  std::vector<ID3v2::Frame *> doomed;
  const auto list = tag->frameList("TXXX");
  for(auto *frame : list) {
    auto *txxx = dynamic_cast<ID3v2::UserTextIdentificationFrame *>(frame);
    if(txxx && txxx->description() == desc) {
      doomed.push_back(frame);
    }
  }
  for(auto *frame : doomed) {
    tag->removeFrame(frame, true);
  }
}

void removeId3Uslt(ID3v2::Tag *tag, const String &desc) {
  std::vector<ID3v2::Frame *> doomed;
  const auto list = tag->frameList("USLT");
  for(auto *frame : list) {
    auto *uslt = dynamic_cast<ID3v2::UnsynchronizedLyricsFrame *>(frame);
    if(uslt && uslt->description() == desc) {
      doomed.push_back(frame);
    }
  }
  for(auto *frame : doomed) {
    tag->removeFrame(frame, true);
  }
}

String mp4ItemFirstString(const MP4::ItemMap &items, const String &key) {
  auto it = items.find(key);
  if(it == items.end() || !it->second.isValid()) {
    return String();
  }
  const StringList strs = it->second.toStringList();
  if(!strs.isEmpty()) {
    return strs.front();
  }
  return String();
}

String propertyFirstCaseInsensitive(const PropertyMap &map, const std::string &upperKey) {
  for(const auto &[k, v] : map) {
    if(toLowerAscii(k.to8Bit(true)) == toLowerAscii(upperKey) && !v.isEmpty()) {
      return v.front();
    }
  }
  return String();
}

}  // namespace

extern "C" {

int paf_taglib_duration_ms(const TagLib_File *file) {
  if(!file) {
    return -1;
  }
  const auto *ref = reinterpret_cast<const FileRef *>(file);
  if(ref->isNull() || !ref->audioProperties()) {
    return -1;
  }
  return ref->audioProperties()->lengthInMilliseconds();
}

char **paf_taglib_id3v2_frames(const TagLib_File *file) {
  if(!file) {
    return nullptr;
  }
  const auto *ref = reinterpret_cast<const FileRef *>(file);
  if(ref->isNull() || !ref->file()) {
    return nullptr;
  }
  auto *mpeg = dynamic_cast<MPEG::File *>(ref->file());
  if(!mpeg || !mpeg->hasID3v2Tag()) {
    return nullptr;
  }
  ID3v2::Tag *id3 = mpeg->ID3v2Tag(false);
  if(!id3) {
    return nullptr;
  }

  std::vector<std::string> out;
  for(const auto *frame : id3->frameList()) {
    if(!frame) {
      continue;
    }
    const ByteVector idBytes = frame->frameID();
    const std::string frameId(idBytes.data(), idBytes.size());
    std::string displayKey = frameId;
    std::string value;
    std::string mime;
    std::string desc;

    if(const auto *apic = dynamic_cast<const ID3v2::AttachedPictureFrame *>(frame)) {
      desc = apic->description().to8Bit(true);
      mime = apic->mimeType().to8Bit(true);
      displayKey = desc.empty() ? "APIC:" : ("APIC:" + desc);
      value = std::to_string(apic->picture().size());
    }
    else if(const auto *geob = dynamic_cast<const ID3v2::GeneralEncapsulatedObjectFrame *>(frame)) {
      desc = geob->description().to8Bit(true);
      mime = geob->mimeType().to8Bit(true);
      displayKey = desc.empty() ? "GEOB:" : ("GEOB:" + desc);
      value = std::to_string(geob->object().size());
    }
    else if(const auto *priv = dynamic_cast<const ID3v2::PrivateFrame *>(frame)) {
      desc = priv->owner().to8Bit(true);
      displayKey = desc.empty() ? "PRIV:" : ("PRIV:" + desc);
      value = std::to_string(priv->data().size());
    }
    else if(const auto *txxx = dynamic_cast<const ID3v2::UserTextIdentificationFrame *>(frame)) {
      desc = txxx->description().to8Bit(true);
      displayKey = "TXXX:" + desc;
      const StringList fields = txxx->fieldList();
      std::string joined;
      for(unsigned int i = 1; i < fields.size(); ++i) {
        if(!joined.empty()) {
          joined += " / ";
        }
        joined += fields[i].to8Bit(true);
      }
      value = joined;
    }
    else if(const auto *uslt = dynamic_cast<const ID3v2::UnsynchronizedLyricsFrame *>(frame)) {
      desc = uslt->description().to8Bit(true);
      const ByteVector langBytes = uslt->language();
      const std::string lang(langBytes.data(), langBytes.size());
      displayKey = "USLT:" + desc + ":" + lang;
      value = uslt->text().to8Bit(true);
    }
    else {
      value = frame->toString().to8Bit(true);
    }

    out.push_back(displayKey);
    out.push_back(frameId);
    out.push_back(value);
    out.push_back(mime);
    out.push_back(desc);
  }
  return toCStringArray(out);
}

int paf_taglib_read_lyrics(
    const TagLib_File *file,
    char **plain_out,
    char **timed_out,
    char **format_out) {
  if(plain_out) *plain_out = nullptr;
  if(timed_out) *timed_out = nullptr;
  if(format_out) *format_out = nullptr;
  if(!file) {
    return 0;
  }
  const auto *ref = reinterpret_cast<const FileRef *>(file);
  if(ref->isNull() || !ref->file()) {
    return 0;
  }

  String plain, timed, format;
  if(auto *mpeg = dynamic_cast<MPEG::File *>(ref->file())) {
    if(mpeg->hasID3v2Tag()) {
      ID3v2::Tag *id3 = mpeg->ID3v2Tag(false);
      plain = findId3Txxx(id3, "LYRICS");
      if(plain.isEmpty() && id3) {
        if(const auto *uslt = ID3v2::UnsynchronizedLyricsFrame::findByDescription(id3, "PAFplayer")) {
          plain = uslt->text();
        }
      }
      timed = findId3Txxx(id3, "SYNCEDLYRICS");
      format = findId3Txxx(id3, "PAF_TIMED_LYRICS_FORMAT");
    }
  }
  else if(auto *mp4 = dynamic_cast<MP4::File *>(ref->file())) {
    if(auto *tag = mp4->tag()) {
      const auto &items = tag->itemMap();
      plain = mp4ItemFirstString(items, String("\xa9lyr", String::Latin1));
      timed = mp4ItemFirstString(items, String("----:com.apple.iTunes:SYNCEDLYRICS", String::Latin1));
      format = mp4ItemFirstString(items, String("----:com.apple.iTunes:PAF_TIMED_LYRICS_FORMAT", String::Latin1));
    }
  }
  else {
    const PropertyMap map = ref->properties();
    plain = propertyFirstCaseInsensitive(map, "LYRICS");
    timed = propertyFirstCaseInsensitive(map, "SYNCEDLYRICS");
    format = propertyFirstCaseInsensitive(map, "PAF_TIMED_LYRICS_FORMAT");
  }

  if(plain_out) *plain_out = dupUtf8(plain);
  if(timed_out) *timed_out = dupUtf8(timed);
  if(format_out) *format_out = dupUtf8(format);
  return 1;
}

BOOL paf_taglib_write_lyrics(
    TagLib_File *file,
    const char *plain,
    const char *timed,
    const char *timed_format,
    BOOL save_id3v23) {
  if(!file) {
    return FALSE;
  }
  auto *ref = reinterpret_cast<FileRef *>(file);
  if(ref->isNull() || !ref->file()) {
    return FALSE;
  }

  if(auto *mpeg = dynamic_cast<MPEG::File *>(ref->file())) {
    ID3v2::Tag *id3 = mpeg->ID3v2Tag(true);
    if(!id3) {
      return FALSE;
    }
    const String::Type enc = save_id3v23 ? String::UTF16 : String::UTF8;
    removeId3Txxx(id3, "LYRICS");
    removeId3Txxx(id3, "SYNCEDLYRICS");
    removeId3Txxx(id3, "PAF_TIMED_LYRICS_FORMAT");
    removeId3Uslt(id3, "PAFplayer");

    if(plain) {
      const String plainStr(plain, String::UTF8);
      auto *txxx = new ID3v2::UserTextIdentificationFrame(enc);
      txxx->setDescription("LYRICS");
      txxx->setText(plainStr);
      id3->addFrame(txxx);

      auto *uslt = new ID3v2::UnsynchronizedLyricsFrame(enc);
      uslt->setLanguage("eng");
      uslt->setDescription("PAFplayer");
      uslt->setText(plainStr);
      id3->addFrame(uslt);
    }
    if(timed) {
      auto *txxx = new ID3v2::UserTextIdentificationFrame(enc);
      txxx->setDescription("SYNCEDLYRICS");
      txxx->setText(String(timed, String::UTF8));
      id3->addFrame(txxx);
    }
    if(timed_format) {
      auto *txxx = new ID3v2::UserTextIdentificationFrame(enc);
      txxx->setDescription("PAF_TIMED_LYRICS_FORMAT");
      txxx->setText(String(timed_format, String::UTF8));
      id3->addFrame(txxx);
    }
    return mpeg->save(
        MPEG::File::AllTags,
        File::StripNone,
        save_id3v23 ? ID3v2::v3 : ID3v2::v4,
        MPEG::File::Duplicate) ? TRUE : FALSE;
  }

  if(auto *mp4 = dynamic_cast<MP4::File *>(ref->file())) {
    auto *tag = mp4->tag();
    if(!tag) {
      return FALSE;
    }
    if(plain) {
      tag->setItem(String("\xa9lyr", String::Latin1),
                   MP4::Item(StringList(String(plain, String::UTF8))));
    }
    if(timed) {
      tag->setItem(String("----:com.apple.iTunes:SYNCEDLYRICS", String::Latin1),
                   MP4::Item(StringList(String(timed, String::UTF8))));
    }
    if(timed_format) {
      tag->setItem(String("----:com.apple.iTunes:PAF_TIMED_LYRICS_FORMAT", String::Latin1),
                   MP4::Item(StringList(String(timed_format, String::UTF8))));
    }
    return mp4->save() ? TRUE : FALSE;
  }

  PropertyMap map = ref->properties();
  auto setProp = [&map](const char *key, const char *val) {
    if(!val) {
      return;
    }
    const String k(key, String::UTF8);
    map.erase(k);
    map.insert(k, StringList(String(val, String::UTF8)));
  };
  setProp("LYRICS", plain);
  setProp("SYNCEDLYRICS", timed);
  setProp("PAF_TIMED_LYRICS_FORMAT", timed_format);
  ref->setProperties(map);
  return ref->save() ? TRUE : FALSE;
}

char **paf_taglib_replaygain_items(const TagLib_File *file) {
  if(!file) {
    return nullptr;
  }
  const auto *ref = reinterpret_cast<const FileRef *>(file);
  if(ref->isNull() || !ref->file()) {
    return nullptr;
  }

  std::vector<std::string> out;
  const PropertyMap map = ref->properties();
  for(const auto &[k, v] : map) {
    if(v.isEmpty()) {
      continue;
    }
    out.push_back(k.to8Bit(true));
    out.push_back(v.front().to8Bit(true));
  }

  if(auto *mpeg = dynamic_cast<MPEG::File *>(ref->file())) {
    if(mpeg->hasID3v2Tag()) {
      if(ID3v2::Tag *id3 = mpeg->ID3v2Tag(false)) {
        for(auto *frame : id3->frameList("TXXX")) {
          if(const auto *txxx = dynamic_cast<const ID3v2::UserTextIdentificationFrame *>(frame)) {
            const StringList fields = txxx->fieldList();
            if(fields.size() >= 2) {
              out.push_back("TXXX:" + txxx->description().to8Bit(true));
              out.push_back(fields[1].to8Bit(true));
            }
          }
        }
      }
    }
  }
  else if(auto *mp4 = dynamic_cast<MP4::File *>(ref->file())) {
    if(auto *tag = mp4->tag()) {
      for(const auto &[k, item] : tag->itemMap()) {
        const std::string keyStr = k.to8Bit(true);
        if(toLowerAscii(keyStr).find("replaygain") == std::string::npos) {
          continue;
        }
        const StringList strs = item.toStringList();
        if(!strs.isEmpty()) {
          out.push_back(keyStr);
          out.push_back(strs.front().to8Bit(true));
        }
      }
    }
  }

  return toCStringArray(out);
}

}  // extern "C"
