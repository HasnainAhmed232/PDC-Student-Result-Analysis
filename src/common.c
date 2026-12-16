#include "common.h"

#include <errno.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>


int read_students(const char *path, Student **students, size_t *count)
{
    FILE *file = fopen(path, "r");
    char line[128];
    size_t capacity = 1024;
    Student *data;

    *students = NULL;
    *count = 0;
    if (file == NULL) {
        perror(path);
        return 0;
    }

    if (fgets(line, sizeof(line), file) == NULL ||
        strcmp(line, "roll_no,S1,S2,S3,S4,S5\n") != 0) {
        fprintf(stderr, "Invalid or missing CSV header in %s\n", path);
        fclose(file);
        return 0;
    }

    data = malloc(capacity * sizeof(*data));
    if (data == NULL) {
        perror("malloc");
        fclose(file);
        return 0;
    }

    while (fgets(line, sizeof(line), file) != NULL) {
        char *cursor = line;
        char *end;
        long values[SUBJECT_COUNT + 1];
        int valid = 1;

        for (int field = 0; field <= SUBJECT_COUNT; field++) {
            errno = 0;
            values[field] = strtol(cursor, &end, 10);
            if (cursor == end || errno != 0 ||
                values[field] < 0 || values[field] > INT_MAX) {
                valid = 0;
                break;
            }
            cursor = end;
            if (field < SUBJECT_COUNT) {
                if (*cursor != ',') {
                    valid = 0;
                    break;
                }
                cursor++;
            }
        }
        if (!valid || (*cursor != '\n' && *cursor != '\r' && *cursor != '\0')) {
            fprintf(stderr, "Invalid CSV row %zu in %s\n", *count + 2, path);
            free(data);
            fclose(file);
            return 0;
        }
        if (values[0] == 0) {
            fprintf(stderr, "Roll numbers must be positive (row %zu)\n", *count + 2);
            free(data);
            fclose(file);
            return 0;
        }
        for (int subject = 0; subject < SUBJECT_COUNT; subject++) {
            if (values[subject + 1] > 100) {
                fprintf(stderr, "Mark out of range (row %zu)\n", *count + 2);
                free(data);
                fclose(file);
                return 0;
            }
        }

        if (*count == capacity) {
            size_t new_capacity = capacity * 2;
            Student *larger;
            if (new_capacity < capacity || new_capacity > SIZE_MAX / sizeof(*data)) {
                fprintf(stderr, "Dataset is too large for this system\n");
                free(data);
                fclose(file);
                return 0;
            }
            larger = realloc(data, new_capacity * sizeof(*data));
            if (larger == NULL) {
                perror("realloc");
                free(data);
                fclose(file);
                return 0;
            }
            data = larger;
            capacity = new_capacity;
        }

        data[*count].roll_no = (int)values[0];
        for (int subject = 0; subject < SUBJECT_COUNT; subject++)
            data[*count].marks[subject] = (int)values[subject + 1];
        (*count)++;
    }

    if (ferror(file)) {
        perror("reading CSV");
        free(data);
        fclose(file);
        return 0;
    }
    fclose(file);
    *students = data;
    return 1;
}
