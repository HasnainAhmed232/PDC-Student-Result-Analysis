#ifndef STATS_H
#define STATS_H

#include "common.h"

typedef struct {
    long long total_marks;
    long long subject_totals[SUBJECT_COUNT];
    long long subject_passes[SUBJECT_COUNT];
    long long passed_students;
    long long failed_students;
    int highest_mark;
    int highest_location;
    int lowest_mark;
    int lowest_location;
    TopStudent top[TOP_COUNT];
    int top_size;
} Results;

Results analyze_sequential(const Student *students, size_t count);
Results analyze_openmp(const Student *students, size_t count);

#endif
