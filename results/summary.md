# Measured timing summary

Values are medians of the raw runs. Speedup and efficiency use analysis time.

| Dataset | Version | Configuration | Read (s) | Analysis (s) | Communication (s) | Total (s) | Speedup | Efficiency |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| small.csv | sequential | 1 | 0.040354 | 0.005603 | 0.000000 | 0.045430 | 1.000 | 100.00% |
| small.csv | openmp | 8 threads | 0.033358 | 0.002495 | 0.000000 | 0.035853 | 2.246 | 28.07% |
| small.csv | mpi | 8 processes | 0.058504 | 0.007522 | 0.006443 | 0.066167 | 0.745 | 9.31% |
| small.csv | hybrid | 1 x 8 | 0.033186 | 0.006568 | 0.003395 | 0.039962 | 0.853 | 10.66% |
| medium.csv | sequential | 1 | 0.336589 | 0.048072 | 0.000000 | 0.384662 | 1.000 | 100.00% |
| medium.csv | openmp | 8 threads | 0.339241 | 0.013710 | 0.000000 | 0.355253 | 3.506 | 43.83% |
| medium.csv | mpi | 2 processes | 0.373123 | 0.063459 | 0.038058 | 0.446108 | 0.758 | 37.88% |
| medium.csv | hybrid | 1 x 8 | 0.358727 | 0.051017 | 0.036491 | 0.410829 | 0.942 | 11.78% |
| large.csv | sequential | 1 | 3.696589 | 0.509416 | 0.000000 | 4.183427 | 1.000 | 100.00% |
| large.csv | openmp | 8 threads | 3.685236 | 0.124454 | 0.000000 | 3.844322 | 4.093 | 51.17% |
| large.csv | mpi | 4 processes | 5.269546 | 0.631462 | 0.477538 | 5.921742 | 0.807 | 20.17% |
| large.csv | hybrid | 1 x 8 | 3.777632 | 0.486651 | 0.364610 | 4.243290 | 1.047 | 13.08% |
