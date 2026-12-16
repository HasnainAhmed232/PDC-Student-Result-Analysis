#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
make all
bash scripts/verify.sh
mkdir -p results
output_file=results/timings.csv
if [[ ! -f $output_file ]]; then
    printf 'dataset,version,processes,threads,run,read_seconds,analysis_seconds,communication_seconds,total_seconds\n' > "$output_file"
fi

already_recorded() {
    awk -F, -v dataset="$1" -v version="$2" -v processes="$3" \
        -v threads="$4" -v run="$5" \
        'NR > 1 && $1 == dataset && $2 == version && $3 == processes &&
         $4 == threads && $5 == run { found = 1 } END { exit !found }' "$output_file"
}

run_one() {
    local dataset=$1 version=$2 processes=$3 threads=$4 run=$5
    local output read_time analysis_time communication_time total_time
    if [[ $version == sequential ]]; then
        output=$(./bin/sequential "$dataset")
    elif [[ $version == openmp ]]; then
        output=$(env OMP_NUM_THREADS="$threads" ./bin/openmp "$dataset")
    elif [[ $version == mpi ]]; then
        output=$(mpirun --oversubscribe -np "$processes" ./bin/mpi "$dataset")
    else
        output=$(env OMP_NUM_THREADS="$threads" mpirun --oversubscribe \
            -np "$processes" ./bin/hybrid "$dataset")
    fi
    read_time=$(awk '/^Time \(read\):/ {print $3}' <<< "$output")
    analysis_time=$(awk '/^Time \(analysis\):/ {print $3}' <<< "$output")
    communication_time=$(awk '/^Time \(communication\):/ {print $3}' <<< "$output")
    communication_time=${communication_time:-0.000000}
    total_time=$(awk '/^Time \(total\):/ {print $3}' <<< "$output")
    printf '%s,%s,%s,%s,%s,%s,%s,%s,%s\n' \
        "$(basename "$dataset")" "$version" "$processes" "$threads" "$run" \
        "$read_time" "$analysis_time" "$communication_time" "$total_time" >> "$output_file"
    echo "$version run $run on $(basename "$dataset") recorded"
}

for dataset in data/small.csv data/medium.csv data/large.csv; do
    for run in 1 2 3 4 5; do
        if ! already_recorded "$(basename "$dataset")" sequential 1 1 "$run"; then
            run_one "$dataset" sequential 1 1 "$run"
        fi
        for threads in 1 2 4 8; do
            if ! already_recorded "$(basename "$dataset")" openmp 1 "$threads" "$run"; then
                run_one "$dataset" openmp 1 "$threads" "$run"
            fi
        done
        for processes in 1 2 4 8; do
            if ! already_recorded "$(basename "$dataset")" mpi "$processes" 1 "$run"; then
                run_one "$dataset" mpi "$processes" 1 "$run"
            fi
        done
        for combination in "1 8" "2 4" "4 2" "8 1"; do
            read -r processes threads <<< "$combination"
            if ! already_recorded "$(basename "$dataset")" hybrid "$processes" "$threads" "$run"; then
                run_one "$dataset" hybrid "$processes" "$threads" "$run"
            fi
        done
    done
done

echo "Raw timing runs saved to $output_file"
