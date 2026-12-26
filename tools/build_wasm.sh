#!/bin/bash
# Builds the drive module with the compiler from the MSFS 2020 SDK (also loads in MSFS 2024).
set -e; export MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*"
SDK="${MSFS_SDK:-C:/MSFS SDK}"; W="$SDK/WASM"; R="$W/wasi-sysroot"; L="$R/lib/wasm32-wasi"; mkdir -p build/wasm
"$W/llvm/bin/clang-cl.exe" -c src/module.cpp -Fobuild/wasm/module.o --target=wasm32-unknown-wasi /std:c++17 /O2 /GS- /D_MSFS_WASM=1 /D__wasi__ /D_LIBCPP_HAS_NO_THREADS /D_WINDLL /D_MBCS /DNDEBUG \
  "/clang:--sysroot=$R" /clang:-fvisibility=hidden /clang:-ffunction-sections /clang:-fdata-sections /clang:-fno-stack-protector /clang:-fno-exceptions /clang:-fms-extensions /clang:-fwritable-strings /clang:-mthread-model /clang:single \
  -Isrc "-I$W/include" "-I$SDK/SimConnect SDK/include" "/clang:-isystem$R/include/c++/v1" "/clang:-isystem$R/include" -Wno-everything
"$W/llvm/bin/wasm-ld.exe" build/wasm/module.o -o build/wasm/iad_mobile_lounge.wasm --no-entry --allow-undefined --export-dynamic --export malloc --export free --export __wasm_call_ctors --export-table --gc-sections --strip-debug -O3 \
  "-L$L" -lc++ -lc++abi -lc "$L/libclang_rt.builtins-wasm32.a"
ls -la build/wasm
