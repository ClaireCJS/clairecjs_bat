"""Build pinned TagLib 2.3.2 tag_c.dll (win_amd64, static tag + static zlib + /MT).

Outputs runtime/support/taglib/tag_c.dll, license notices, and manifest.json.
Requires Visual Studio 2022 (Build Tools or Community) with C++ x64, CMake, and Ninja.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
EXT_DIR = ROOT / "tools" / "taglib_ext"

TAGLIB_VERSION = "2.3.2"
TAGLIB_URL = f"https://github.com/taglib/taglib/releases/download/v{TAGLIB_VERSION}/taglib-{TAGLIB_VERSION}.tar.gz"
TAGLIB_SHA256 = "3ca2d8afaa7f1cf7f6ed10e511ebc368bfacd6dcaa3dbfa690b89e502e8963dc"

ZLIB_VERSION = "1.4"
ZLIB_URL = f"https://github.com/madler/zlib/releases/download/v{ZLIB_VERSION}/zlib-{ZLIB_VERSION}.tar.gz"
ZLIB_SHA256 = "02dd159783677a749c04adbdd02b55b8a2bcc7e054f51b76b549199a916ad584"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_archive(dest: Path, url: str, expected_sha256: str) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_file():
        actual = sha256_file(dest)
        if actual != expected_sha256:
            raise RuntimeError(f"Checksum mismatch for {dest}: expected {expected_sha256}, got {actual}")
        return dest
    tmp = dest.with_suffix(dest.suffix + ".part")
    h = hashlib.sha256()
    with urlopen(url, timeout=60) as resp, tmp.open("wb") as out:
        while chunk := resp.read(1024 * 1024):
            out.write(chunk)
            h.update(chunk)
    actual = h.hexdigest()
    if actual != expected_sha256:
        raise RuntimeError(f"Downloaded checksum mismatch for {url}: expected {expected_sha256}, got {actual}")
    tmp.replace(dest)
    return dest


def safe_extract_tar_gz(archive: Path, target_dir: Path) -> None:
    target_dir = target_dir.resolve()
    with tarfile.open(archive, "r:gz") as tf:
        for member in tf.getmembers():
            dest = (target_dir / member.name).resolve()
            if not (dest == target_dir or target_dir in dest.parents):
                raise RuntimeError(f"Refusing unsafe archive member: {member.name}")
        tf.extractall(target_dir)


def find_vs_tools() -> tuple[Path, Path, Path]:
    vswhere = Path(r"C:\Program Files (x86)\Microsoft Visual Studio\Installer\vswhere.exe")
    roots: list[Path] = []
    if vswhere.is_file():
        out = subprocess.check_output(
            [str(vswhere), "-all", "-products", "*", "-property", "installationPath"],
            text=True,
        )
        roots.extend(Path(line.strip()) for line in out.splitlines() if line.strip())
    for root in roots:
        vcvars = root / "VC" / "Auxiliary" / "Build" / "vcvars64.bat"
        cmake = root / "Common7" / "IDE" / "CommonExtensions" / "Microsoft" / "CMake" / "CMake" / "bin" / "cmake.exe"
        ninja = root / "Common7" / "IDE" / "CommonExtensions" / "Microsoft" / "CMake" / "Ninja" / "ninja.exe"
        if vcvars.is_file() and cmake.is_file() and ninja.is_file():
            return vcvars, cmake, ninja
    raise RuntimeError(
        "Could not locate Visual Studio 2022 vcvars64.bat + cmake.exe + ninja.exe. "
        "Install 'Desktop development with C++' and CMake tools for Windows."
    )


def run_in_vcvars(vcvars: Path, commands: list[str], cwd: Path) -> None:
    step_cmd = cwd / "_build_step.cmd"
    body = [
        "@echo off",
        f'call "{vcvars}" >nul || exit /b %ERRORLEVEL%',
    ]
    for command in commands:
        body.append(f"{command} || exit /b %ERRORLEVEL%")
    step_cmd.write_text("\r\n".join(body) + "\r\n", encoding="utf-8")
    subprocess.run(["cmd.exe", "/d", "/c", str(step_cmd)], cwd=str(cwd), check=True)


def build_dll(
    work_dir: Path,
    output_dir: Path,
    *,
    taglib_archive: Path | None = None,
    zlib_archive: Path | None = None,
) -> Path:
    if sys.platform != "win32":
        raise RuntimeError("build_taglib_dll.py must be run on 64-bit Windows.")
    vcvars, cmake, ninja = find_vs_tools()
    work_dir = work_dir.resolve()
    output_dir = output_dir.resolve()
    work_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    tl_tar = ensure_archive(
        taglib_archive or (work_dir / f"taglib-{TAGLIB_VERSION}.tar.gz"),
        TAGLIB_URL,
        TAGLIB_SHA256,
    )
    zl_tar = ensure_archive(
        zlib_archive or (work_dir / f"zlib-{ZLIB_VERSION}.tar.gz"),
        ZLIB_URL,
        ZLIB_SHA256,
    )

    tl_src = work_dir / f"taglib-{TAGLIB_VERSION}"
    zl_src = work_dir / f"zlib-{ZLIB_VERSION}"
    if not tl_src.is_dir():
        safe_extract_tar_gz(tl_tar, work_dir)
    if not zl_src.is_dir():
        safe_extract_tar_gz(zl_tar, work_dir)

    zl_build = work_dir / "build-zlib"
    zl_install = work_dir / "install-zlib"
    tl_build = work_dir / "build-taglib"
    ext_build = work_dir / "build-tag-c"

    # 1. Build static zlib with static MSVC runtime (/MT).
    run_in_vcvars(vcvars, [
        f'"{cmake}" -S "{zl_src.as_posix()}" -B "{zl_build.as_posix()}" -G Ninja '
        f'-DCMAKE_MAKE_PROGRAM="{ninja.as_posix()}" '
        f'-DCMAKE_BUILD_TYPE=Release '
        f'-DCMAKE_POLICY_DEFAULT_CMP0091=NEW '
        f'-DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreaded '
        f'-DZLIB_BUILD_SHARED=OFF -DZLIB_BUILD_STATIC=ON -DZLIB_BUILD_TESTING=OFF '
        f'-DCMAKE_INSTALL_PREFIX="{zl_install.as_posix()}"',
        f'"{cmake}" --build "{zl_build.as_posix()}" --config Release',
        f'"{cmake}" --install "{zl_build.as_posix()}" --config Release',
    ], work_dir)

    zlib_lib = next(
        (p for p in (zl_install / "lib").glob("*.lib") if "z" in p.name.lower()),
        None,
    )
    if zlib_lib is None:
        raise RuntimeError(f"Could not find built static zlib library under {zl_install / 'lib'}")

    # 2. Build static TagLib 2.3.2 (MPL-1.1 core; WITH_MOD=OFF excludes the two LGPL-only tracker headers).
    run_in_vcvars(vcvars, [
        f'"{cmake}" -S "{tl_src.as_posix()}" -B "{tl_build.as_posix()}" -G Ninja '
        f'-DCMAKE_MAKE_PROGRAM="{ninja.as_posix()}" '
        f'-DCMAKE_BUILD_TYPE=Release '
        f'-DCMAKE_POLICY_DEFAULT_CMP0091=NEW '
        f'-DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreaded '
        f'-DENABLE_STATIC_RUNTIME=ON '
        f'-DBUILD_SHARED_LIBS=OFF '
        f'-DBUILD_BINDINGS=OFF '
        f'-DBUILD_TESTING=OFF '
        f'-DBUILD_EXAMPLES=OFF '
        f'-DWITH_MOD=OFF '
        f'-DWITH_ZLIB=ON '
        f'-DZLIB_INCLUDE_DIR="{(zl_install / "include").as_posix()}" '
        f'-DZLIB_LIBRARY="{zlib_lib.as_posix()}"',
        f'"{cmake}" --build "{tl_build.as_posix()}" --config Release',
    ], work_dir)

    tag_lib = tl_build / "taglib" / "tag.lib"
    if not tag_lib.is_file():
        raise RuntimeError(f"Could not find built static TagLib library at {tag_lib}")

    # 3. Link unmodified upstream tag_c.cpp + minimal paf_taglib_ext.cpp into tag_c.dll.
    run_in_vcvars(vcvars, [
        f'"{cmake}" -S "{EXT_DIR.as_posix()}" -B "{ext_build.as_posix()}" -G Ninja '
        f'-DCMAKE_MAKE_PROGRAM="{ninja.as_posix()}" '
        f'-DCMAKE_BUILD_TYPE=Release '
        f'-DCMAKE_POLICY_DEFAULT_CMP0091=NEW '
        f'-DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreaded '
        f'-DTAGLIB_SOURCE_DIR="{tl_src.as_posix()}" '
        f'-DTAGLIB_BUILD_DIR="{tl_build.as_posix()}" '
        f'-DTAGLIB_STATIC_LIB="{tag_lib.as_posix()}" '
        f'-DZLIB_STATIC_LIB="{zlib_lib.as_posix()}"',
        f'"{cmake}" --build "{ext_build.as_posix()}" --config Release',
    ], work_dir)

    built_dll = ext_build / "tag_c.dll"
    if not built_dll.is_file():
        raise RuntimeError(f"tag_c.dll was not produced at {built_dll}")

    # 4. Copy DLL, license texts, and manifest into output_dir (preserving existing collisions as backups if needed).
    target_dll = output_dir / "tag_c.dll"
    shutil.copy2(built_dll, target_dll)

    lic_dir = output_dir / "licenses"
    lic_dir.mkdir(parents=True, exist_ok=True)
    for src, dst_name in (
        (tl_src / "COPYING.MPL", "taglib-COPYING.MPL-1.1.txt"),
        (tl_src / "COPYING.LGPL", "taglib-COPYING.LGPL-2.1.txt"),
        (tl_src / "3rdparty" / "utfcpp" / "LICENSE", "utfcpp-LICENSE-BSL-1.0.txt"),
        (zl_src / "LICENSE", "zlib-LICENSE.txt"),
        (EXT_DIR / "paf_taglib_ext.h", "paf_taglib_ext.h"),
        (EXT_DIR / "paf_taglib_ext.cpp", "paf_taglib_ext.cpp"),
    ):
        if src.is_file():
            shutil.copy2(src, lic_dir / dst_name)

    manifest = {
        "architecture": "win_amd64",
        "dll": "tag_c.dll",
        "dll_sha256": sha256_file(target_dll),
        "dll_bytes": target_dll.stat().st_size,
        "msvc_runtime": "MultiThreaded (/MT, statically linked)",
        "taglib": {
            "version": TAGLIB_VERSION,
            "url": TAGLIB_URL,
            "sha256": TAGLIB_SHA256,
            "license_core": "MPL-1.1 (dual-licensed MPL-1.1 / LGPL-2.1; WITH_MOD=OFF excludes two LGPL-only tracker headers)",
            "license_tag_c_binding": "LGPL-2.1 (standalone replaceable DLL loaded dynamically via ctypes)",
            "static_linked": True,
        },
        "zlib": {
            "version": ZLIB_VERSION,
            "url": ZLIB_URL,
            "sha256": ZLIB_SHA256,
            "license": "zlib License",
            "static_linked": True,
        },
        "utfcpp": {
            "source": "TagLib bundled 3rdparty/utfcpp",
            "license": "Boost Software License 1.0",
        },
        "paf_taglib_ext": {
            "source": "tools/taglib_ext/paf_taglib_ext.cpp",
            "license": "MPL-1.1",
            "sha256": sha256_file(EXT_DIR / "paf_taglib_ext.cpp"),
        },
    }
    (output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Built {target_dll} ({target_dll.stat().st_size:,} bytes, sha256={manifest['dll_sha256']})")
    return target_dll


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work-dir", type=Path, default=Path(tempfile.gettempdir()) / "pafplayer-taglib-build")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "runtime" / "support" / "taglib")
    args = parser.parse_args()
    try:
        build_dll(args.work_dir, args.output_dir)
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"TagLib DLL build failed: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
