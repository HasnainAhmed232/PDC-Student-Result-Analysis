#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
make all

temporary_directory=$(mktemp -d)
trap 'rm -rf "$temporary_directory"' EXIT

check_output() {
    local name=$1
    local expected=$2
    shift 2
    "$@" > "$temporary_directory/output.txt"
    sed '/^Time (/d' "$temporary_directory/output.txt" > "$temporary_directory/results.txt"
    if ! diff -u "$expected" "$temporary_directory/results.txt"; then
        echo "FAILED: $name" >&2
        exit 1
    fi
    echo "PASS: $name"
}

check_output sequential tests/tiny.expected ./bin/sequential tests/tiny.csv
check_output "teacher example" tests/teacher_example.expected ./bin/sequential tests/teacher_example.csv
for thread_count in 1 2 4 8; do
    check_output "OpenMP, ${thread_count} thread(s)" tests/tiny.expected \
        env OMP_NUM_THREADS="$thread_count" ./bin/openmp tests/tiny.csv
done

for process_count in 1 2 3 5 8; do
    check_output "MPI, ${process_count} process(es)" tests/tiny.expected \
        mpirun --oversubscribe -np "$process_count" ./bin/mpi tests/tiny.csv
done

for combination in "1 2" "2 2" "3 2" "4 1"; do
    read -r process_count thread_count <<< "$combination"
    check_output "Hybrid, ${process_count} process(es) x ${thread_count} thread(s)" tests/tiny.expected \
        env OMP_NUM_THREADS="$thread_count" mpirun --oversubscribe -np "$process_count" \
            ./bin/hybrid tests/tiny.csv
done

echo "All correctness checks passed."
