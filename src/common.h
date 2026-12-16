#ifndef COMMON_H
#define COMMON_H

#include <stddef.h>

#define SUBJECT_COUNT 5
#define TOP_COUNT 10

typedef struct {
    int roll_no;
    int marks[SUBJECT_COUNT];
} Student;

typedef struct {
    int roll_no;
    int total_marks;
} TopStudent;

int read_students(const char *path, Student **students, size_t *count);

/* Keep one simple Top 10 ordering rule for every version. */
static inline int top_student_is_better(TopStudent left, TopStudent right)
{
    if (left.total_marks != right.total_marks)
        return left.total_marks > right.total_marks;
    return left.roll_no < right.roll_no;
}

static inline void insert_top_student(TopStudent top[TOP_COUNT], int *top_size,
                                      TopStudent student)
{
    int position = *top_size;

    if (position == TOP_COUNT && !top_student_is_better(student, top[position - 1]))
        return;
    if (position < TOP_COUNT)
        (*top_size)++;
    else
        position--;
    while (position > 0 && top_student_is_better(student, top[position - 1])) {
        top[position] = top[position - 1];
        position--;
    }
    top[position] = student;
}

#endif
