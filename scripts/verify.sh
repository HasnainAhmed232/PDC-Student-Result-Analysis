#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
make all

temporary_directory=$(mktemp -d)
trap 'rm -rf "$temporary_directory"' EXIT

compare_with_sequential() {
    local label=$1
    shift
    "$@" > "$temporary_directory/parallel.txt"
    sed '/^Time (/d' "$temporary_directory/parallel.txt" > "$temporary_directory/parallel-results.txt"
    if ! diff -u "$temporary_directory/sequential-results.txt" \
        "$temporary_directory/parallel-results.txt"; then
        echo "FAILED: $label" >&2
        exit 1
    fi
    echo "PASS: $label"
}

for dataset in data/small.csv data/medium.csv data/large.csv; do
    if [[ ! -f $dataset ]]; then
        echo "Missing $dataset; run bash generate_data.sh first" >&2
        exit 1
    fi
    ./bin/sequential "$dataset" > "$temporary_directory/sequential.txt"
    sed '/^Time (/d' "$temporary_directory/sequential.txt" \
        > "$temporary_directory/sequential-results.txt"

    for threads in 1 2 4 8; do
        compare_with_sequential "OpenMP $threads thread(s), $dataset" \
            env OMP_NUM_THREADS="$threads" ./bin/openmp "$dataset"
    done
    for processes in 1 2 4 8; do
        compare_with_sequential "MPI $processes process(es), $dataset" \
            mpirun --oversubscribe -np "$processes" ./bin/mpi "$dataset"
    done
    for combination in "1 8" "2 4" "4 2" "8 1"; do
        read -r processes threads <<< "$combination"
        compare_with_sequential "Hybrid ${processes}x${threads}, $dataset" \
            env OMP_NUM_THREADS="$threads" mpirun --oversubscribe -np "$processes" \
            ./bin/hybrid "$dataset"
    done
done

echo "All full-dataset outputs match the sequential baseline."
