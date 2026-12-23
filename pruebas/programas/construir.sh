#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Builds the programs of the performance tests for LUCIUS (Linux) and for Windows: from the same
# source, with the same Clang and the same options, on the same computer.
#
# Our own ones use only instructions of x86-64-v2, so they run the same in both. 7-Zip, FFmpeg and
# x264 choose theirs when they start, as they always do; they are built without assembler of
# another compiler. Everything is linked to the libraries that each system already has.
#
# Runs on Ubuntu 24.04 with: clang lld nasm make pkgconf glslang-tools g++-mingw-w64-x86-64-posix
# libvulkan-dev libwayland-dev libwayland-bin wayland-protocols zlib1g-dev python3-pil
# fonts-jetbrains-mono.
# Usage: construir.sh OUTPUT [PART...]     PART: medir ver 7zip fio ffmpeg clip; without any, all
#   OUTPUT/linux/ and OUTPUT/windows/ get the programs, OUTPUT/licencias/ their licences,
#   OUTPUT/programas.json how they were made, and OUTPUT/clip-4k.mp4 is what test 9 reads: ten
#   seconds that FFmpeg draws, made only once.
# Optional environment: WORK_DIR, where the sources and the objects stay (by default, OUTPUT/obra).
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "${1:?usage: construir.sh OUTPUT [PART...]}"
out="$(cd "$1" && pwd)"
shift
parts=("$@")
(( ${#parts[@]} )) || parts=(medir ver 7zip fio ffmpeg clip)
work="${WORK_DIR:-$out/obra}"
mkdir -p "$out/linux" "$out/windows" "$work/sources"
jobs="$(nproc)"
prefix=x86_64-w64-mingw32
windows_clang="clang --target=$prefix"
own=(-std=gnu11 -O2 -march=x86-64-v2 -mtune=generic -Wall -Wextra -Wshadow -Werror -fuse-ld=lld)

# source NAME: its files, checked, in $work/NAME-SYSTEM for each of the two systems.
ubuntu=http://archive.ubuntu.com/ubuntu/pool/universe
source_of() {
    local name=$1 path hash file system
    read -r _ path hash < <(grep "^$name " "$here/fuentes.txt")
    file="$work/sources/$(basename "$path")"
    [[ -f "$file" ]] || curl --fail --silent --show-error --retry 4 --location --output "$file" "$ubuntu/$path"
    sha256sum --check --quiet <<< "$hash  $file"
    for system in linux windows; do
        rm -rf "${work:?}/$name-$system"
        mkdir "$work/$name-$system"
        # 7-Zip has no folder of its own around its files.
        tar --extract --file "$file" --directory "$work/$name-$system" \
            --strip-components="$([[ $name == 7zip ]] && echo 0 || echo 1)"
    done
    mkdir -p "$out/licencias"
    find "$work/$name-linux" -maxdepth 2 \( -name 'COPYING*' -o -path '*/DOC/License.txt' -o -path '*/DOC/copying.txt' \) \
        -exec sh -c 'install -m 0644 "$2" "$1/$3-$(basename "$2" .txt).txt"' sh "$out/licencias" {} "$name" \;
}

# both FUNCTION: runs it for the two systems at the same time, and says where the log is if it fails.
both() {
    local system failed=0 pids=()
    for system in linux windows; do
        ( "$1" "$system" ) > "$work/$1-$system.log" 2>&1 &
        pids+=($!)
    done
    for system in linux windows; do
        wait "${pids[0]}" || { failed=1; echo "ERROR: $1 for $system:" >&2; tail -n 12 "$work/$1-$system.log" | cut -c 1-300 >&2; }
        pids=("${pids[@]:1}")
    done
    return "$failed"
}

# ------------------------------------------------------------------ our own programs
resources() { "$prefix-windres" --include-dir "$here" "$here/windows.rc" -o "$1"; }

build_medir() {
    if [[ $1 == linux ]]; then
        clang "${own[@]}" "$here"/medir/{medir,platform_linux}.c -o "$out/linux/medir" -lpthread -lm
    else
        resources "$work/medir.res.o"
        $windows_clang "${own[@]}" "$here"/medir/{medir,platform_windows}.c "$work/medir.res.o" \
            -o "$out/windows/medir.exe" -static -lws2_32 -lpsapi
    fi
}

# What both systems share: the shaders, the letters and the conversation with the Wayland desktop.
generate_ver() {
    local made="$work/ver" shader protocol
    mkdir -p "$made"
    for shader in shadow.vert scene.vert scene.frag text.vert text.frag; do
        glslangValidator --quiet -V --target-env vulkan1.0 -I"$here/ver/shaders" --variable-name "${shader/./_}" \
            -o "$made/$shader.h" "$here/ver/shaders/$shader"
    done
    python3 "$here/ver/atlas.py" /usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf "$made/atlas.h"
    for protocol in stable/xdg-shell/xdg-shell stable/viewporter/viewporter \
        staging/fractional-scale/fractional-scale-v1 unstable/xdg-decoration/xdg-decoration-unstable-v1; do
        wayland-scanner client-header "/usr/share/wayland-protocols/$protocol.xml" "$made/${protocol##*/}.h"
        wayland-scanner private-code "/usr/share/wayland-protocols/$protocol.xml" "$made/${protocol##*/}.c"
    done
}

build_ver() {
    local made="$work/ver" files=("$here"/ver/{ver,draw}.c)
    if [[ $1 == linux ]]; then
        clang "${own[@]}" -I"$made" "${files[@]}" "$here"/{ver/window_wayland,medir/platform_linux}.c \
            "$made"/{xdg-shell,viewporter,fractional-scale-v1,xdg-decoration-unstable-v1}.c \
            -o "$out/linux/ver" -lwayland-client -lpthread -lm -ldl
    else
        # Only the headers of Vulkan: those of the rest of the folder are of Linux.
        mkdir -p "$made/headers"
        ln -sfn /usr/include/vulkan "$made/headers/vulkan"
        ln -sfn /usr/include/vk_video "$made/headers/vk_video"
        resources "$work/ver.res.o"
        $windows_clang "${own[@]}" -I"$made" -isystem "$made/headers" "${files[@]}" \
            "$here"/{ver/window_win32,medir/platform_windows}.c "$work/ver.res.o" \
            -o "$out/windows/ver.exe" -static -lws2_32 -lpsapi -ldwmapi -lgdi32
    fi
}

# --------------------------------------------------------------------------- 7-Zip
build_7zip() {
    cd "$work/7zip-$1/CPP/7zip/Bundles/Alone2"
    # Without RAR, that is not free and not in the source of Ubuntu; and without the warnings.
    local options=(-j "$jobs" -f ../../cmpl_clang.mak DISABLE_RAR=1 CFLAGS_WARN_WALL= CFLAGS_WARN=)
    if [[ $1 == linux ]]; then
        make "${options[@]}" CC=clang CXX=clang++
        install -m 0755 b/c/7zz "$out/linux/7zz"
    else
        # Clang makes COFF resources of Windows with the tool of mingw-w64.
        # Windows takes the names of the headers and libraries in any case, and Linux does not.
        local header names="$work/7zip-$1/names"
        mkdir "$names"
        while read -r header; do
            [[ -e "/usr/$prefix/include/$header" || ! -e "/usr/$prefix/include/${header,,}" ]] \
                || ln -s "/usr/$prefix/include/${header,,}" "$names/$header"
        done < <(grep --recursive --no-filename --only-matching --perl-regexp '(?<=#include <)\w+\.h(?=>)' \
            "$work/7zip-$1/C" "$work/7zip-$1/CPP" | sort --unique)
        make "${options[@]}" CC="$windows_clang -I$names" CXX="clang++ --target=$prefix -I$names" IS_MINGW=1 MSYSTEM=1 \
            RC="$prefix-windres" LDFLAGS="-static -fuse-ld=lld -s" \
            LIB2="-loleaut32 -luuid -ladvapi32 -luser32 -lole32 -lgdi32 -lcomctl32 -lcomdlg32 -lshell32 -lhtmlhelp -lpthread"
        install -m 0755 b/c/7zz.exe "$out/windows/7zz.exe"
    fi
}

# ----------------------------------------------------------------------------- fio
build_fio() {
    cd "$work/fio-$1"
    local options=(--disable-native --disable-numa --disable-rdma --disable-rados --disable-rbd --disable-http
        --disable-gfapi --disable-libnfs --disable-lex --disable-pmem --disable-xnvme --disable-libblkio
        --disable-libzbc --disable-tcmalloc --disable-dfs)
    if [[ $1 == linux ]]; then
        ./configure --cc=clang "${options[@]}"
        make -j "$jobs" fio
        install -m 0755 fio "$out/linux/fio"
    else
        cross_prefix="$prefix-" ./configure --cc="$windows_clang" --cpu=x86_64 "${options[@]}"
        make -j "$jobs" fio
        install -m 0755 fio.exe "$out/windows/fio.exe"
    fi
}

# ----------------------------------------------------------------- FFmpeg with x264
build_x264() {
    cd "$work/x264-$1"
    local options=(--enable-static --disable-cli --disable-opencl --enable-pic --prefix="$work/x264-$1/installed")
    if [[ $1 == linux ]]; then
        CC=clang ./configure "${options[@]}"
    else
        CC="$windows_clang" ./configure --host="$prefix" --cross-prefix="$prefix-" "${options[@]}"
    fi
    make -j "$jobs"
    make install
}

build_ffmpeg() {
    cd "$work/ffmpeg-$1"
    # Only what test 9 uses: it decodes H.264 and encodes it with libx264.
    local options=(--enable-gpl --enable-libx264 --disable-autodetect --disable-doc --disable-ffplay --disable-ffprobe
        --disable-network --disable-debug --disable-everything --enable-indev=lavfi
        --enable-decoder=h264,rawvideo,wrapped_avframe --enable-parser=h264
        --enable-encoder=libx264,rawvideo,wrapped_avframe --enable-demuxer=mov --enable-muxer=mov,mp4,null
        --enable-protocol=file --enable-filter=testsrc2,scale,format,null,aresample --enable-bsf=h264_mp4toannexb
        --pkg-config=pkg-config --pkg-config-flags=--static)
    export PKG_CONFIG_LIBDIR="$work/x264-$1/installed/lib/pkgconfig"
    if [[ $1 == linux ]]; then
        ./configure --cc=clang "${options[@]}"
        make -j "$jobs" ffmpeg
        install -m 0755 ffmpeg "$out/linux/ffmpeg"
    else
        ./configure --cc="$windows_clang" --cross-prefix="$prefix-" --enable-cross-compile --arch=x86_64 \
            --target-os=mingw32 --extra-ldflags="-static -fuse-ld=lld" "${options[@]}"
        make -j "$jobs" ffmpeg.exe
        install -m 0755 ffmpeg.exe "$out/windows/ffmpeg.exe"
    fi
}

make_clip() {
    "$out/linux/ffmpeg" -hide_banner -loglevel error -y -f lavfi -i testsrc2=size=3840x2160:rate=30 -frames:v 300 \
        -pix_fmt yuv420p -c:v libx264 -preset medium -crf 23 "$out/clip-4k.mp4"
}

for part in "${parts[@]}"; do
    start=$SECONDS
    case "$part" in
        medir) both build_medir ;;
        ver) generate_ver; both build_ver ;;
        7zip | fio) source_of "$part"; both "build_$part" ;;
        ffmpeg) source_of x264; both build_x264; source_of ffmpeg; both build_ffmpeg ;;
        clip) make_clip ;;
        *) echo "ERROR: there is no part called $part" >&2; exit 2 ;;
    esac
    echo "$part: $(( SECONDS - start )) s"
done

# It goes with the conditions of each system: both have to say the same.
python3 - "$out/programas.json" "$(clang --version | head -n 1)" "${own[*]:1:3}" "$here/fuentes.txt" <<'EOF'
import json
import re
import sys

target, compiler, options, sources = sys.argv[1:]
versions = {}
with open(sources, encoding="utf-8") as file:
    for line in file:
        if not line.startswith("#"):
            name, path, _ = line.split()
            versions[name] = re.search(r"_(\d+(?:\.\d+)*)", path)[1]
with open(target, "w", encoding="utf-8") as file:
    json.dump({"compilador": compiler, "opciones de los propios": options, **versions}, file, ensure_ascii=False, indent=2)
    file.write("\n")
EOF
