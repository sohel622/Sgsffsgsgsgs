#!/usr/bin/env bash
# Cross-compile the C++ core for Android with the NDK.
#
#   ANDROID_NDK_HOME=/path/to/ndk ./tools/build_native.sh arm64-v8a armeabi-v7a
#
# Output: libs/<abi>/libglobecore.so
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
NDK="${ANDROID_NDK_HOME:-${ANDROID_NDK_ROOT:-}}"

if [ -z "$NDK" ]; then
  echo "ANDROID_NDK_HOME is not set" >&2
  exit 1
fi

HOST_TAG="linux-x86_64"
TOOLCHAIN="$NDK/toolchains/llvm/prebuilt/$HOST_TAG"
if [ ! -d "$TOOLCHAIN" ]; then
  echo "NDK toolchain not found at $TOOLCHAIN" >&2
  exit 1
fi

SOURCES="$ROOT/cpp/globecore.cpp"
mkdir -p "$ROOT/libs"

for abi in "${@:-arm64-v8a}"; do
  case "$abi" in
    arm64-v8a)   triple="aarch64-linux-android"; api=24 ;;
    armeabi-v7a) triple="armv7a-linux-androideabi"; api=24 ;;
    x86_64)      triple="x86_64-linux-android"; api=24 ;;
    *) echo "unsupported abi: $abi" >&2; exit 1 ;;
  esac

  compiler="$TOOLCHAIN/bin/${triple}${api}-clang++"
  out="$ROOT/libs/$abi"
  mkdir -p "$out"

  echo "building $abi -> libs/$abi/libglobecore.so"
  "$compiler" -std=c++17 -O2 -fPIC -shared -fvisibility=hidden \
    -o "$out/libglobecore.so" "$SOURCES"
done

echo "done"
