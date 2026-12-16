#ifndef OUTPUT_H
#define OUTPUT_H

#include "stats.h"

void print_results(const Results *results, size_t student_count,
                   double read_seconds, double analysis_seconds,
                   double communication_seconds);

#endif
