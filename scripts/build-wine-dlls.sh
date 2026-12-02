#!/usr/bin/env bash
# Reproducibly build the 5 patched Wine 11.0 x86_64 PE DLLs + wand_launch.exe
# inside a clean Fedora 41 Podman/Docker container from official WineHQ source.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WINE_TAG="${WINE_TAG:-wine-11.0}"
OUT_DIR="${OUT_DIR:-$REPO_ROOT/dist}"
WORK_DIR="${WORK_DIR:-$REPO_ROOT/.build-wine}"
CONTAINER_ENGINE="${CONTAINER_ENGINE:-$(command -v podman || command -v docker)}"

if [ -z "$CONTAINER_ENGINE" ]; then
  echo "Error: podman or docker is required to build Wine DLLs." >&2
  exit 1
fi

mkdir -p "$WORK_DIR" "$OUT_DIR/wine11/x86_64-windows" "$OUT_DIR/bin"

if [ ! -d "$WORK_DIR/wine/.git" ]; then
  echo "Cloning WineHQ ($WINE_TAG)..."
  git clone --depth 1 --branch "$WINE_TAG" https://gitlab.winehq.org/wine/wine.git "$WORK_DIR/wine"
fi

echo "Applying patches..."
cd "$WORK_DIR/wine"
git checkout -- .
for p in "$REPO_ROOT"/patches/*.patch; do
  echo "  -> $(basename "$p")"
  git apply "$p"
done

mkdir -p "$WORK_DIR/build64"
echo "Compiling DLLs inside Fedora 41 container ($CONTAINER_ENGINE)..."
"$CONTAINER_ENGINE" run --rm \
  -v "$WORK_DIR:/work:Z" \
  -v "$REPO_ROOT/src:/src:Z" \
  -v "$OUT_DIR:/out:Z" \
  registry.fedoraproject.org/fedora:41 \
  bash -ec '
    dnf install -y --setopt=install_weak_deps=False \
      gcc make flex bison mingw64-gcc mingw64-headers mingw64-crt gnutls-devel >/dev/null
    cd /work/build64
    if [ ! -f Makefile ]; then
      ../wine/configure --enable-win64 \
        --without-x --without-freetype --without-wayland --without-vulkan --without-opengl \
        --without-alsa --without-pulse --without-dbus --without-udev --without-cups \
        --without-sane --without-gphoto --without-v4l2 --without-pcsclite --without-krb5 \
        --without-gssapi --without-pcap --without-usb --without-ffmpeg --without-gstreamer \
        --without-opencl --without-sdl --without-capi --without-netapi --without-fontconfig >/dev/null
    fi
    make -j"$(nproc)" \
      dlls/crypt32/x86_64-windows/crypt32.dll \
      dlls/dwrite/x86_64-windows/dwrite.dll \
      dlls/directmanipulation/x86_64-windows/directmanipulation.dll \
      dlls/dwmapi/x86_64-windows/dwmapi.dll \
      dlls/uiautomationcore/x86_64-windows/uiautomationcore.dll
    for dll in crypt32 dwrite directmanipulation dwmapi uiautomationcore; do
      cp "dlls/$dll/x86_64-windows/$dll.dll" "/out/wine11/x86_64-windows/$dll.dll"
      x86_64-w64-mingw32-strip --strip-unneeded "/out/wine11/x86_64-windows/$dll.dll"
    done
    x86_64-w64-mingw32-gcc -O2 -mwindows -municode /src/wand_launch.c -o /out/bin/wand_launch.exe
    ls -lh /out/wine11/x86_64-windows/ /out/bin/wand_launch.exe
  '

echo "Done! Built open-source DLLs and helper are in: $OUT_DIR"
