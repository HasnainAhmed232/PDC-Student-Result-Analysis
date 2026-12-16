#include "output.h"
#include "stats.h"

#include <omp.h>
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char *argv[])
{
    Student *students;
    size_t count;
    double read_start;
    double read_seconds;
    double analysis_start;
    double analysis_seconds;
    Results results;

    if (argc != 2) {
        fprintf(stderr, "Usage: %s input.csv\n", argv[0]);
        return EXIT_FAILURE;
    }

    read_start = omp_get_wtime();
    if (!read_students(argv[1], &students, &count))
        return EXIT_FAILURE;
    read_seconds = omp_get_wtime() - read_start;

    analysis_start = omp_get_wtime();
    results = analyze_sequential(students, count);
    analysis_seconds = omp_get_wtime() - analysis_start;

    print_results(&results, count, read_seconds, analysis_seconds, -1.0);
    free(students);
    return EXIT_SUCCESS;
}
