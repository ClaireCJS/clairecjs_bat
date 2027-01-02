cmake_minimum_required(VERSION 3.18)
project(paf_tag_c LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

if(NOT DEFINED TAGLIB_SOURCE_DIR OR NOT DEFINED TAGLIB_STATIC_LIB OR NOT DEFINED TAGLIB_BUILD_DIR)
  message(FATAL_ERROR "Pass TAGLIB_SOURCE_DIR, TAGLIB_BUILD_DIR, TAGLIB_STATIC_LIB, and ZLIB_STATIC_LIB")
endif()

add_library(tag_c SHARED
  "${TAGLIB_SOURCE_DIR}/bindings/c/tag_c.cpp"
  "${CMAKE_CURRENT_SOURCE_DIR}/paf_taglib_ext.cpp"
  "${CMAKE_CURRENT_SOURCE_DIR}/tag_c.def"
)

target_compile_definitions(tag_c PRIVATE
  HAVE_CONFIG_H
  TAGLIB_STATIC
  _CRT_SECURE_NO_WARNINGS
)

target_include_directories(tag_c PRIVATE
  "${TAGLIB_BUILD_DIR}"
  "${TAGLIB_SOURCE_DIR}/bindings/c"
  "${TAGLIB_SOURCE_DIR}/taglib"
  "${TAGLIB_SOURCE_DIR}/taglib/toolkit"
  "${TAGLIB_SOURCE_DIR}/taglib/mpeg"
  "${TAGLIB_SOURCE_DIR}/taglib/mpeg/id3v2"
  "${TAGLIB_SOURCE_DIR}/taglib/mpeg/id3v2/frames"
  "${TAGLIB_SOURCE_DIR}/taglib/ogg"
  "${TAGLIB_SOURCE_DIR}/taglib/ogg/vorbis"
  "${TAGLIB_SOURCE_DIR}/taglib/ogg/flac"
  "${TAGLIB_SOURCE_DIR}/taglib/ogg/speex"
  "${TAGLIB_SOURCE_DIR}/taglib/ogg/opus"
  "${TAGLIB_SOURCE_DIR}/taglib/flac"
  "${TAGLIB_SOURCE_DIR}/taglib/mpc"
  "${TAGLIB_SOURCE_DIR}/taglib/wavpack"
  "${TAGLIB_SOURCE_DIR}/taglib/ape"
  "${TAGLIB_SOURCE_DIR}/taglib/mp4"
  "${TAGLIB_SOURCE_DIR}/taglib/asf"
  "${TAGLIB_SOURCE_DIR}/taglib/trueaudio"
  "${TAGLIB_SOURCE_DIR}/taglib/riff"
  "${TAGLIB_SOURCE_DIR}/taglib/riff/aiff"
  "${TAGLIB_SOURCE_DIR}/taglib/riff/wav"
  "${TAGLIB_SOURCE_DIR}/taglib/dsf"
  "${TAGLIB_SOURCE_DIR}/taglib/dsdiff"
  "${TAGLIB_SOURCE_DIR}/taglib/shorten"
  "${TAGLIB_SOURCE_DIR}/taglib/matroska"
  "${TAGLIB_SOURCE_DIR}/taglib/matroska/ebml"
)

if(MSVC)
  target_compile_options(tag_c PRIVATE /MT /O2 /EHsc /utf-8)
  set_target_properties(tag_c PROPERTIES
    MSVC_RUNTIME_LIBRARY "MultiThreaded"
    LINK_FLAGS "/DEF:\"${CMAKE_CURRENT_SOURCE_DIR}/tag_c.def\""
  )
endif()

target_link_libraries(tag_c PRIVATE "${TAGLIB_STATIC_LIB}" "${ZLIB_STATIC_LIB}")
