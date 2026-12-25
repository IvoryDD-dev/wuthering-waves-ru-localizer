#!/usr/bin/env bash
# Build our loader DLLs with MinGW-w64 (run inside WSL Ubuntu).
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build

CXX=x86_64-w64-mingw32-g++
CC=x86_64-w64-mingw32-gcc
MH="-O2 -std=c11 -masm=intel -Iminhook/include -Iminhook/src"

for f in buffer hook trampoline hde/hde32 hde/hde64; do
  obj="build/$(basename "$f").o"
  $CC $MH -c "minhook/src/$f.c" -o "$obj"
done

$CXX -O2 -std=c++17 -Iminhook/include -Isrc \
  src/wuwa_ru_sig.cpp \
  build/buffer.o build/hook.o build/trampoline.o build/hde32.o build/hde64.o \
  -lpsapi -static-libgcc -static-libstdc++ \
  -shared -o build/wuwa_ru_sig.dll

$CC -O2 -c gen/winmm_resolve.c -o build/winmm_resolve.o

$CXX -O2 -std=c++17 -shared -o build/winmm.dll \
  src/winmm_proxy.cpp build/winmm_resolve.o gen/winmm_thunks.S gen/winmm.def \
  -lpsapi -static-libgcc -static-libstdc++

ls -la build/wuwa_ru_sig.dll build/winmm.dll
