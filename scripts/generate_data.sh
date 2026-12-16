#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
make bin/gen_students
mkdir -p data
./bin/gen_students 100000 data/small.csv
./bin/gen_students 1000000 data/medium.csv
./bin/gen_students 10000000 data/large.csv
wc -l data/small.csv data/medium.csv data/large.csv
