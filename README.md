# Parallel Student Result Analysis

**Course:** CS-401 Parallel and Distributed Computing  
**Language/tools:** C11, GCC, OpenMP, Open MPI  
**Team:** Muhammad Nouman Rana and Hasnain Ahmed  
**Group number:** not assigned

This project reads a student-results CSV and calculates the same statistics in four ways: sequential C, OpenMP threads, MPI processes, and hybrid MPI plus OpenMP. The sequential program is the reference. Each parallel program must produce identical non-timing results.

## What the program reports

- Student count and overall average
- Highest and lowest subject marks, with roll number and subject
- Number of students who passed all five subjects and number who failed
- Average and pass rate for each subject
- Top 10 students, ordered by total marks and then lower roll number

A subject is passed with a mark of 50 or more. A student passes overall only when all five subjects are passed. The program uses integer totals for ranking, so equal averages are ordered consistently.

## Project layout

```text
Project/
├── src/                         C sources and headers
│   ├── sequential.c             sequential program
│   ├── openmp.c                 OpenMP program
│   ├── mpi.c                    MPI program
│   ├── hybrid.c                 MPI + OpenMP program
│   ├── common.c/.h              CSV reader and shared data types
│   ├── stats.c/.h               sequential and OpenMP calculations
│   ├── mpi_common.c/.h          MPI distribution and result merging
│   ├── output.c/.h              shared result printing
│   └── gen_students.c           teacher-provided dataset generator
├── tests/                       small fixtures and expected outputs
├── scripts/                     build checks, generation, benchmarks, reports
├── data/                        generated CSVs (local only; excluded from ZIP)
├── results/
│   ├── timings.csv              raw measured runs
│   ├── summary.csv/.md          median results
│   └── graphs/                  four generated PNG charts
├── report/                      generated PDF report
├── bin/                         compiled programs (created by make)
├── .vscode/settings.json        optional editor settings
├── .gitignore                   files Git should ignore
├── Makefile                     build rules
├── requirements-report.txt      Python packages for report generation
├── CONTRIBUTION_STATEMENT.md    member contribution prompts
├── README.md                    build, run, and project guide
└── GroupNN_ResultAnalysis.zip   submission archive (replace NN when assigned)
```

The submission ZIP contains `src/`, `tests/`, `scripts/`, `results/`, `report/`,
and the project documents. It excludes generated `data/` CSVs and compiled `bin/`
programs, as required by the teacher. `bin/` and `data/` are recreated by the
build and generator commands below. The ZIP itself is an output file, not a
source folder.

The code is easiest to follow in this order:

1. `src/sequential.c` — the basic read, analyze, print workflow.
2. `src/common.c` and `src/common.h` — CSV validation and shared student data types.
3. `src/stats.c` — sequential calculation first, then the OpenMP loop and merge.
4. `src/mpi_common.c` — rank 0 reads and distributes rows, each rank analyzes its rows, then partial answers are combined.
5. `src/hybrid.c` — uses the same MPI workflow and calls the OpenMP analysis on each rank.
6. `src/output.c` — common result formatting for every version.

## Build and create the datasets

Run in Ubuntu on WSL from this `Project/` directory:

```sh
make
bash scripts/generate_data.sh
```

The teacher-provided generator creates `data/small.csv` (100,000 records), `data/medium.csv` (1,000,000), and `data/large.csv` (10,000,000). Keep these generated files unchanged. They are local test inputs and **must not be included in the submission ZIP**.

## Run each version

```sh
./bin/sequential data/small.csv
OMP_NUM_THREADS=4 ./bin/openmp data/small.csv
mpirun --oversubscribe -np 4 ./bin/mpi data/small.csv
OMP_NUM_THREADS=2 mpirun --oversubscribe -np 2 ./bin/hybrid data/small.csv
```

Only MPI rank 0 prints the final answer. The output reports reading, analysis, and total times. MPI and hybrid also report communication time; distribution and result-combining communication are included in analysis time.

## Check correctness before benchmarking

```sh
bash scripts/check.sh
bash scripts/verify.sh
```

`check.sh` tests the tiny fixtures, the teacher's example, several thread/process counts, and uneven MPI partitions. `verify.sh` compares the non-timing results from all required modes against sequential output on the three generated datasets. Both scripts stop with an error if outputs differ.

After correctness passes, collect measurements:

```sh
bash scripts/benchmark.sh
python scripts/analyze_results.py
python scripts/make_report.py
```

The benchmark script checks correctness first and records five runs per configuration in `results/timings.csv`. The analysis script computes medians and creates four PNG graphs under `results/graphs/`. The report script creates `report/ResultAnalysis_Report.pdf`. Matplotlib and ReportLab are needed only for the Python reporting scripts; install them with `python -m pip install -r requirements-report.txt` if needed.

## Implementation notes

- **Sequential:** analyzes the loaded records once and provides the correctness baseline.
- **OpenMP:** shares the same statistic rules; threads process separate loop iterations and combine partial counters and totals after the loop.
- **MPI:** rank 0 reads the CSV and uses `MPI_Scatterv` to distribute records. Each rank computes partial results; MPI reductions and gathered Top 10 lists form the final answer on rank 0.
- **Hybrid:** uses the same row distribution as MPI and analyzes each rank's rows with OpenMP. MPI is initialized with `MPI_THREAD_FUNNELED`; MPI calls remain on the main thread.

## Verified environment and results

Measurements were collected in WSL 1 / Ubuntu 22.04 using GCC 11.4.0 and Open MPI 4.1.2, on an Intel Core i7-8650U (4 physical cores, 8 logical processors) with 15 GiB RAM. Correctness checks passed for the generated datasets and tested process/thread configurations. The existing benchmark CSV contains 195 measured rows (five runs for each of 39 configurations).

For the 10-million-row dataset, measured median analysis times were 0.509416 s sequential, 0.124454 s for OpenMP with 8 threads, 0.631462 s for MPI with 4 processes, and 0.486651 s for hybrid with 1 process and 8 threads. These figures describe this machine and run setup; see the report and raw CSV for the full comparison. Open MPI printed a CMA/ptrace warning in WSL and used a fallback shared-memory transport.

## Before submission

1. Replace `NN` in the archive filename with the assigned group number.
2. Complete the two contribution paragraphs truthfully in `CONTRIBUTION_STATEMENT.md`.
3. Rebuild the ZIP from source, scripts, fixtures, results/graphs, report, and documentation. Exclude `data/` and compiled programs as required by the teacher.
