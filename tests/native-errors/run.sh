#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p bin
${CC:-cc} -std=c11 $(pkg-config --cflags flecs) -c inject.c -o bin/inject.o
set -- --package test src --package binding ../../src --dep test flecs binding
for flag in $(pkg-config --cflags flecs); do set -- "$@" --cc-arg "$flag"; done
for flag in $(pkg-config --libs flecs); do set -- "$@" --link-arg "$flag"; done
for profile in --debug --release; do
    at src/main.at "$profile" "$@" --cc-arg -Decs_component_init=test_component_init --link-object bin/inject.o -o bin/main
    ./bin/main
done
