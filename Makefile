CC = gcc
MPICC = mpicc

CFLAGS = -std=c11 -O2 -Wall -Wextra -Wpedantic
OPENMP = -fopenmp
SOURCE = src/common.c src/stats.c src/output.c

PROGRAMS = bin/sequential bin/openmp bin/mpi bin/hybrid bin/gen_students

.PHONY: all clean

all: $(PROGRAMS)

bin:
	mkdir -p bin

bin/sequential: src/sequential.c $(SOURCE) src/common.h src/stats.h src/output.h | bin
	$(CC) $(CFLAGS) $(OPENMP) -Isrc src/sequential.c $(SOURCE) -o $@

bin/openmp: src/openmp.c $(SOURCE) src/common.h src/stats.h src/output.h | bin
	$(CC) $(CFLAGS) $(OPENMP) -Isrc src/openmp.c $(SOURCE) -o $@

bin/mpi: src/mpi.c src/mpi_common.c $(SOURCE) src/mpi_common.h src/common.h src/stats.h src/output.h | bin
	$(MPICC) $(CFLAGS) $(OPENMP) -Isrc src/mpi.c src/mpi_common.c $(SOURCE) -o $@

bin/hybrid: src/hybrid.c src/mpi_common.c $(SOURCE) src/mpi_common.h src/common.h src/stats.h src/output.h | bin
	$(MPICC) $(CFLAGS) $(OPENMP) -Isrc src/hybrid.c src/mpi_common.c $(SOURCE) -o $@

bin/gen_students: src/gen_students.c | bin
	$(CC) $(CFLAGS) src/gen_students.c -o $@

clean:
	rm -rf bin
