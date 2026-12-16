#include "output.h"

#include <stdio.h>

void print_results(const Results *results, size_t student_count,
                   double read_seconds, double analysis_seconds,
                   double communication_seconds)
{
    printf("Students:          %zu\n", student_count);
    printf("Overall average:   %.4f\n",
           student_count == 0 ? 0.0 :
           (double)results->total_marks / ((double)student_count * SUBJECT_COUNT));
    printf("Highest mark:      %d (roll %d, S%d)\n",
           results->highest_mark, results->highest_location / 10,
           results->highest_location % 10);
    printf("Lowest mark:       %d (roll %d, S%d)\n",
           results->lowest_mark, results->lowest_location / 10,
           results->lowest_location % 10);
    printf("Passed / Failed:   %lld / %lld\n",
           results->passed_students, results->failed_students);
    printf("Subject averages:  ");
    for (int subject = 0; subject < SUBJECT_COUNT; subject++) {
        double average = student_count == 0 ? 0.0 :
            (double)results->subject_totals[subject] / student_count;
        printf("S%d %.4f%s", subject + 1, average,
               subject == SUBJECT_COUNT - 1 ? "\n" : "  ");
    }
    printf("Subject pass rate: ");
    for (int subject = 0; subject < SUBJECT_COUNT; subject++) {
        double rate = student_count == 0 ? 0.0 :
            100.0 * (double)results->subject_passes[subject] / student_count;
        printf("S%d %.2f%%%s", subject + 1, rate,
               subject == SUBJECT_COUNT - 1 ? "\n" : "  ");
    }
    printf("Top 10:            ");
    if (results->top_size == 0)
        printf("(no students)");
    for (int item = 0; item < results->top_size; item++) {
        printf("roll %d (%.2f)%s", results->top[item].roll_no,
               results->top[item].total_marks / (double)SUBJECT_COUNT,
               item == results->top_size - 1 ? "\n" : ", ");
    }
    if (results->top_size == 0)
        putchar('\n');
    printf("Time (read):       %.6f s\n", read_seconds);
    printf("Time (analysis):   %.6f s\n", analysis_seconds);
    printf("Time (total):      %.6f s\n", read_seconds + analysis_seconds);
    if (communication_seconds >= 0.0)
        printf("Time (communication): %.6f s\n", communication_seconds);
}
