#!/bin/sh
set -eu
cd "$(dirname "$0")"
pat --check ../src ../examples src native-errors/src each/src
for profile in --debug --release; do
    ap build "$profile" --exception-slots 2
    ./bin/main
    (cd each && ap build "$profile" --exception-slots 2 && ./bin/main)
    for mode in 1 2 3 4; do
        if output=$(FLECS_AT_TEST_UNCAUGHT="$mode" ./bin/main 2>&1); then
            echo "Expected callback failure $mode to escape" >&2
            exit 1
        fi
        case "$mode" in
            1|3) outer='uncaught CallbackFailed'; cause='caused by BodyError' ;;
            2|4) outer='uncaught panic CallbackPanic'; cause='caused by panic BrokenBody' ;;
        esac
        echo "$output" | grep -Eq "delivery.at:[0-9]+: $outer$"
        echo "$output" | grep -Eq "delivery.at:[0-9]+: $cause$"
    done
done
