#!/bin/sh
# Compile consumers against interfaces only. This catches accidental per-object
# copies of the native callback state, including in specialized closures.
set -eu
cd "$(dirname "$0")/.."
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
compiler=${AT:-atc}
profile=${1:---debug}
mkdir "$build/flecs"

compile() {
    src=$1
    obj=$2
    set -- -c "$src" -o "$obj" "$profile" --exception-slots 2 -I "$build" --cc-arg "-I$PWD/include"
    for flag in $(pkg-config --cflags flecs); do set -- "$@" --cc-arg "$flag"; done
    "$compiler" "$@"
}

for src in src/*.at; do
    compile "$src" "$build/flecs/$(basename "$src" .at).o"
done

for suite in tests/src tests/each/src; do
    out="$build/$suite"
    mkdir -p "$out"
    for src in "$suite"/*.at; do
        compile "$src" "$out/$(basename "$src" .at).o"
    done
    set -- "$out"/*.o "$build/flecs"/*.o -o "$out/main"
    for flag in $(pkg-config --libs flecs); do set -- "$@" --link-arg "$flag"; done
    "$compiler" "$@"
    "$out/main"
done
