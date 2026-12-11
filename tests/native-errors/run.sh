#!/bin/sh
set -eu
cd "$(dirname "$0")"
# Use the same override and default compiler as ap.
if [ -n "${AT:-}" ]; then
    compiler=$AT
elif command -v atc >/dev/null 2>&1; then
    compiler=atc
else
    compiler=at
fi
mkdir -p bin
${CC:-cc} -std=c11 $(pkg-config --cflags flecs) -c inject.c -o bin/inject.o
set -- --cc-arg -I../../include --package test src --package binding ../../src --dep test flecs binding
for flag in $(pkg-config --cflags flecs); do set -- "$@" --cc-arg "$flag"; done
for flag in $(pkg-config --libs flecs); do set -- "$@" --link-arg "$flag"; done
for call in component_init init new entity_init query_init fini; do
    set -- "$@" --cc-arg "-Decs_$call=test_$call"
done
for profile in --debug --release; do
    "$compiler" src/main.at "$profile" "$@" --link-object bin/inject.o -o bin/main
    ./bin/main
done
