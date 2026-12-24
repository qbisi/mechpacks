#!/bin/sh
# Runs every tracked conformance fixture under tests/<pack_id>/ against
# packs/<pack_id>/ using `mechcore --pack packs/<pack_id> verify`.
#
# Usage:
#   MECHCORE=/path/to/mechcore scripts/verify-conformance.sh [pack_id...]
#   JOBS=4 FIXTURE_REPORT_DIR=work/check/fixtures scripts/verify-conformance.sh
set -eu

cd "$(dirname "$0")/.."

bin=${MECHCORE:-mechcore}
jobs=${JOBS:-$(getconf _NPROCESSORS_ONLN 2>/dev/null || nproc 2>/dev/null || echo 4)}
case "$jobs" in
    ''|*[!0-9]*) echo 'JOBS must be a positive integer' >&2; exit 2 ;;
esac
if [ "$jobs" -le 0 ]; then
    echo 'JOBS must be a positive integer' >&2
    exit 2
fi

if [ "$#" -gt 0 ]; then
    packs="$*"
else
    packs=""
    for dir in tests/*; do
        if [ -d "$dir" ]; then
            packs="$packs $(basename "$dir")"
        fi
    done
fi

if [ -z "${packs# }" ]; then
    echo 'No conformance fixture directories found under tests/' >&2
    exit 2
fi

report_root=${FIXTURE_REPORT_DIR:-work/check/fixtures}
mkdir -p "$report_root"
report_root=$(cd "$report_root" && pwd)
fixture_reports=$(mktemp -d "$report_root/run.XXXXXX")

total_passed=0
total_failed=0
total_incomplete=0
overall_status=0

for pack_id in $packs; do
    pack_dir="packs/$pack_id"
    test_dir="tests/$pack_id"
    if [ ! -f "$pack_dir/pack.json" ]; then
        echo "error: missing $pack_dir/pack.json for $test_dir" >&2
        exit 2
    fi
    if [ ! -d "$test_dir" ]; then
        echo "error: missing fixture directory $test_dir" >&2
        exit 2
    fi

    pack_report_dir="$fixture_reports/$pack_id"
    mkdir -p "$pack_report_dir"
    git ls-files -z "$test_dir/*.yaml" > "$pack_report_dir/fixtures.paths"
    tr '\000' '\n' < "$pack_report_dir/fixtures.paths" > "$pack_report_dir/fixtures.txt"
    if [ ! -s "$pack_report_dir/fixtures.txt" ]; then
        echo "error: no tracked .yaml fixtures found in $test_dir" >&2
        exit 2
    fi

    fixture_bin=$bin
    fixture_pack=$pack_dir
    fixture_out=$pack_report_dir
    export fixture_bin fixture_pack fixture_out

    workers_status=0
    xargs -0 -P "$jobs" -n 1 sh -c '
        set -eu
        fixture=$1
        report="$fixture_out/items/$fixture"
        mkdir -p "$(dirname "$report")"
        status=0
        "$fixture_bin" --pack "$fixture_pack" verify "$fixture" > "$report.json" 2> "$report.stderr" || status=$?
        printf "%s\n" "$status" > "$report.status"
    ' fixture-worker < "$pack_report_dir/fixtures.paths" || workers_status=$?

    passed=0
    failed=0
    incomplete=0
    : > "$pack_report_dir/results.jsonl"
    : > "$pack_report_dir/failures.jsonl"
    : > "$pack_report_dir/stderr.log"
    : > "$pack_report_dir/status.tsv"

    while IFS= read -r fixture; do
        report="$pack_report_dir/items/$fixture"
        status=missing
        if [ -f "$report.status" ]; then
            status=$(cat "$report.status")
        fi
        printf '%s\t%s\n' "$fixture" "$status" >> "$pack_report_dir/status.tsv"
        if [ -f "$report.json" ]; then
            cat "$report.json" >> "$pack_report_dir/results.jsonl"
        fi
        case "$status" in
            0) passed=$((passed + 1)) ;;
            missing) incomplete=$((incomplete + 1)) ;;
            *)
                failed=$((failed + 1))
                if [ -f "$report.json" ]; then
                    cat "$report.json" >> "$pack_report_dir/failures.jsonl"
                fi
                ;;
        esac
        if [ "$status" != 0 ] || [ -s "$report.stderr" ]; then
            printf '\n%s (exit %s)\n' "$fixture" "$status" >> "$pack_report_dir/stderr.log"
            if [ -f "$report.stderr" ]; then
                cat "$report.stderr" >> "$pack_report_dir/stderr.log"
            fi
        fi
    done < "$pack_report_dir/fixtures.txt"

    if [ -s "$pack_report_dir/failures.jsonl" ]; then
        cat "$pack_report_dir/failures.jsonl"
    fi
    if [ -s "$pack_report_dir/stderr.log" ]; then
        cat "$pack_report_dir/stderr.log" >&2
    fi

    printf '[%s] Fixtures: %s passed, %s failed, %s incomplete\n' \
        "$pack_id" "$passed" "$failed" "$incomplete" | tee "$pack_report_dir/summary.txt" >&2

    total_passed=$((total_passed + passed))
    total_failed=$((total_failed + failed))
    total_incomplete=$((total_incomplete + incomplete))

    if [ "$workers_status" -ne 0 ] || [ "$incomplete" -ne 0 ]; then
        overall_status=2
    elif [ "$failed" -ne 0 ] && [ "$overall_status" -eq 0 ]; then
        overall_status=1
    fi
done

printf 'Total fixtures: %s passed, %s failed, %s incomplete\nReports: %s\n' \
    "$total_passed" "$total_failed" "$total_incomplete" "$fixture_reports" > "$fixture_reports/summary.txt"
cat "$fixture_reports/summary.txt" >&2

if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
    printf '### Conformance Verification\n\n- Passed: **%s**\n- Failed: **%s**\n- Incomplete: **%s**\n' \
        "$total_passed" "$total_failed" "$total_incomplete" >> "$GITHUB_STEP_SUMMARY"
fi

exit "$overall_status"
