#include "stats.h"

#include <limits.h>
#include <omp.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void consider_mark(Results *results, int mark, int roll_no, int subject)
{
    int location = roll_no * 10 + subject;

    if (mark > results->highest_mark ||
        (mark == results->highest_mark && location < results->highest_location)) {
        results->highest_mark = mark;
        results->highest_location = location;
    }
    if (mark < results->lowest_mark ||
        (mark == results->lowest_mark && location < results->lowest_location)) {
        results->lowest_mark = mark;
        results->lowest_location = location;
    }
}

static Results empty_results(void)
{
    Results results;
    memset(&results, 0, sizeof(results));
    results.highest_mark = INT_MIN;
    results.highest_location = INT_MAX;
    results.lowest_mark = INT_MAX;
    results.lowest_location = INT_MAX;
    return results;
}

Results analyze_sequential(const Student *students, size_t count)
{
    Results results = empty_results();

    for (size_t index = 0; index < count; index++) {
        int student_passes = 1;
        int total = 0;
        for (int subject = 0; subject < SUBJECT_COUNT; subject++) {
            int mark = students[index].marks[subject];
            total += mark;
            results.total_marks += mark;
            results.subject_totals[subject] += mark;
            if (mark >= 50)
                results.subject_passes[subject]++;
            else
                student_passes = 0;
            consider_mark(&results, mark, students[index].roll_no, subject + 1);
        }
        if (student_passes)
            results.passed_students++;
        else
            results.failed_students++;
        insert_top_student(results.top, &results.top_size,
                           (TopStudent){students[index].roll_no, total});
    }
    return results;
}

typedef struct {
    int highest_mark;
    int highest_location;
    int lowest_mark;
    int lowest_location;
    TopStudent top[TOP_COUNT];
    int top_size;
} ThreadResults;

Results analyze_openmp(const Student *students, size_t count)
{
    long long total_marks = 0;
    long long subject_totals[SUBJECT_COUNT] = {0};
    long long subject_passes[SUBJECT_COUNT] = {0};
    long long passed_students = 0;
    long long failed_students = 0;
    int highest_mark = INT_MIN;
    int lowest_mark = INT_MAX;
    int thread_count = omp_get_max_threads();
    ThreadResults *thread_results = calloc((size_t)thread_count, sizeof(*thread_results));
    Results results = empty_results();

    if (thread_results == NULL) {
        fprintf(stderr, "Could not allocate per-thread results\n");
        exit(EXIT_FAILURE);
    }
    for (int thread = 0; thread < thread_count; thread++) {
        thread_results[thread].highest_mark = INT_MIN;
        thread_results[thread].highest_location = INT_MAX;
        thread_results[thread].lowest_mark = INT_MAX;
        thread_results[thread].lowest_location = INT_MAX;
    }

    /* Reductions give each thread private counters, combined after the loop.
       Per-thread locations and Top 10 lists are merged below. */
    #pragma omp parallel for default(none) shared(students, count, thread_results) \
        reduction(+:total_marks, subject_totals[:SUBJECT_COUNT], \
                    subject_passes[:SUBJECT_COUNT], passed_students, failed_students) \
        reduction(max:highest_mark) reduction(min:lowest_mark)
    for (size_t index = 0; index < count; index++) {
        int thread = omp_get_thread_num();
        int student_passes = 1;
        int total = 0;

        for (int subject = 0; subject < SUBJECT_COUNT; subject++) {
            int mark = students[index].marks[subject];
            int location = students[index].roll_no * 10 + subject + 1;
            total += mark;
            total_marks += mark;
            subject_totals[subject] += mark;
            if (mark >= 50)
                subject_passes[subject]++;
            else
                student_passes = 0;

            if (mark > highest_mark)
                highest_mark = mark;
            if (mark < lowest_mark)
                lowest_mark = mark;

            if (mark > thread_results[thread].highest_mark ||
                (mark == thread_results[thread].highest_mark &&
                 location < thread_results[thread].highest_location)) {
                thread_results[thread].highest_mark = mark;
                thread_results[thread].highest_location = location;
            }
            if (mark < thread_results[thread].lowest_mark ||
                (mark == thread_results[thread].lowest_mark &&
                 location < thread_results[thread].lowest_location)) {
                thread_results[thread].lowest_mark = mark;
                thread_results[thread].lowest_location = location;
            }
        }

        if (student_passes)
            passed_students++;
        else
            failed_students++;
        /* Each thread updates only its own short Top 10 list. */
        insert_top_student(thread_results[thread].top,
                           &thread_results[thread].top_size,
                           (TopStudent){students[index].roll_no, total});
    }

    results.total_marks = total_marks;
    memcpy(results.subject_totals, subject_totals, sizeof(subject_totals));
    memcpy(results.subject_passes, subject_passes, sizeof(subject_passes));
    results.passed_students = passed_students;
    results.failed_students = failed_students;
    results.highest_mark = highest_mark;
    results.lowest_mark = lowest_mark;

    for (int thread = 0; thread < thread_count; thread++) {
        if (thread_results[thread].highest_mark == highest_mark &&
            thread_results[thread].highest_location < results.highest_location)
            results.highest_location = thread_results[thread].highest_location;
        if (thread_results[thread].lowest_mark == lowest_mark &&
            thread_results[thread].lowest_location < results.lowest_location)
            results.lowest_location = thread_results[thread].lowest_location;
        for (int item = 0; item < thread_results[thread].top_size; item++)
            insert_top_student(results.top, &results.top_size,
                               thread_results[thread].top[item]);
    }

    free(thread_results);
    return results;
}
