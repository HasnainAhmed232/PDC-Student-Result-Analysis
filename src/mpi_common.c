#include "common.h"
#include "mpi_common.h"
#include "output.h"
#include "stats.h"

#include <limits.h>
#include <mpi.h>
#include <omp.h>
#include <stdio.h>
#include <stdlib.h>

_Static_assert(sizeof(Student) == 6 * sizeof(int), "Student must contain six packed ints");
_Static_assert(sizeof(TopStudent) == 2 * sizeof(int), "TopStudent must contain two packed ints");

static void check_mpi(int error, const char *operation)
{
    if (error != MPI_SUCCESS) {
        fprintf(stderr, "MPI operation failed: %s\n", operation);
        MPI_Abort(MPI_COMM_WORLD, EXIT_FAILURE);
    }
}

static void merge_partial_results(Results *global, const Results *local,
                                  int rank, int process_count,
                                  MPI_Datatype top_type,
                                  double *communication_seconds)
{
    long long local_counts[2] = {local->passed_students, local->failed_students};
    long long global_counts[2] = {0, 0};
    int local_high[2] = {local->highest_mark, local->highest_location};
    int global_high[2] = {INT_MIN, INT_MAX};
    int local_low[2] = {local->lowest_mark, local->lowest_location};
    int global_low[2] = {INT_MAX, INT_MAX};
    int local_top_count = local->top_size;
    int *all_top_counts = rank == 0 ? malloc((size_t)process_count * sizeof(int)) : NULL;
    TopStudent local_top[TOP_COUNT] = {{0, 0}};
    TopStudent *all_top = rank == 0 ?
        malloc((size_t)process_count * TOP_COUNT * sizeof(TopStudent)) : NULL;

    for (int item = 0; item < local->top_size; item++)
        local_top[item] = local->top[item];
    if (rank == 0 && (all_top_counts == NULL || all_top == NULL)) {
        fprintf(stderr, "Could not allocate gathered Top 10 results\n");
        MPI_Abort(MPI_COMM_WORLD, EXIT_FAILURE);
    }

    double communication_start = MPI_Wtime();
    check_mpi(MPI_Reduce(&local->total_marks, &global->total_marks, 1,
                         MPI_LONG_LONG_INT, MPI_SUM, 0, MPI_COMM_WORLD), "sum total marks");
    check_mpi(MPI_Reduce(local->subject_totals, global->subject_totals, SUBJECT_COUNT,
                         MPI_LONG_LONG_INT, MPI_SUM, 0, MPI_COMM_WORLD), "sum subject marks");
    check_mpi(MPI_Reduce(local->subject_passes, global->subject_passes, SUBJECT_COUNT,
                         MPI_LONG_LONG_INT, MPI_SUM, 0, MPI_COMM_WORLD), "sum subject passes");
    check_mpi(MPI_Reduce(local_counts, global_counts, 2, MPI_LONG_LONG_INT,
                         MPI_SUM, 0, MPI_COMM_WORLD), "sum pass and fail counts");
    check_mpi(MPI_Reduce(local_high, global_high, 1, MPI_2INT,
                         MPI_MAXLOC, 0, MPI_COMM_WORLD), "find highest mark and location");
    check_mpi(MPI_Reduce(local_low, global_low, 1, MPI_2INT,
                         MPI_MINLOC, 0, MPI_COMM_WORLD), "find lowest mark and location");
    check_mpi(MPI_Gather(&local_top_count, 1, MPI_INT, all_top_counts, 1,
                         MPI_INT, 0, MPI_COMM_WORLD), "gather Top 10 counts");
    check_mpi(MPI_Gather(local_top, TOP_COUNT, top_type, all_top,
                         TOP_COUNT, top_type, 0, MPI_COMM_WORLD), "gather Top 10 lists");
    *communication_seconds += MPI_Wtime() - communication_start;

    if (rank == 0) {
        global->passed_students = global_counts[0];
        global->failed_students = global_counts[1];
        global->highest_mark = global_high[0];
        global->highest_location = global_high[1];
        global->lowest_mark = global_low[0];
        global->lowest_location = global_low[1];
        for (int process = 0; process < process_count; process++) {
            for (int item = 0; item < all_top_counts[process]; item++)
                insert_top_student(global->top, &global->top_size,
                    all_top[(size_t)process * TOP_COUNT + item]);
        }
    }

    free(all_top_counts);
    free(all_top);
}

int run_mpi_program(int argc, char *argv[], int use_openmp)
{
    int rank;
    int process_count;
    int provided_thread_level = MPI_THREAD_SINGLE;
    Student *all_students = NULL;
    Student *local_students;
    size_t student_count = 0;
    unsigned long long total_students = 0;
    int *send_counts = NULL;
    int *displacements = NULL;
    int local_count;
    double read_seconds = 0.0;
    double analysis_start;
    double local_analysis_seconds;
    double analysis_seconds = 0.0;
    double local_communication_seconds = 0.0;
    double communication_seconds = 0.0;
    Results local_results;
    Results global_results = {0};
    MPI_Datatype student_type;
    MPI_Datatype top_type;
    int init_result;

    if (use_openmp)
        init_result = MPI_Init_thread(&argc, &argv, MPI_THREAD_FUNNELED,
                                      &provided_thread_level);
    else
        init_result = MPI_Init(&argc, &argv);
    if (init_result != MPI_SUCCESS)
        return EXIT_FAILURE;

    check_mpi(MPI_Comm_rank(MPI_COMM_WORLD, &rank), "get rank");
    check_mpi(MPI_Comm_size(MPI_COMM_WORLD, &process_count), "get process count");
    if (use_openmp && provided_thread_level < MPI_THREAD_FUNNELED) {
        if (rank == 0)
            fprintf(stderr, "MPI does not provide the required FUNNELED thread level\n");
        MPI_Abort(MPI_COMM_WORLD, EXIT_FAILURE);
    }
    if (argc != 2) {
        if (rank == 0)
            fprintf(stderr, "Usage: %s input.csv\n", argv[0]);
        MPI_Finalize();
        return EXIT_FAILURE;
    }

    if (rank == 0) {
        double read_start = MPI_Wtime();
        if (!read_students(argv[1], &all_students, &student_count))
            MPI_Abort(MPI_COMM_WORLD, EXIT_FAILURE);
        read_seconds = MPI_Wtime() - read_start;
        if (student_count > INT_MAX) {
            fprintf(stderr, "Dataset is too large for MPI_Scatterv counts\n");
            MPI_Abort(MPI_COMM_WORLD, EXIT_FAILURE);
        }
        total_students = (unsigned long long)student_count;
    }

    /* Start analysis after loading. Distribution and result communication
       are inside the timed analysis interval. */
    check_mpi(MPI_Barrier(MPI_COMM_WORLD), "start timing barrier");
    analysis_start = MPI_Wtime();
    double communication_start = MPI_Wtime();
    check_mpi(MPI_Bcast(&total_students, 1, MPI_UNSIGNED_LONG_LONG,
                        0, MPI_COMM_WORLD), "broadcast student count");
    local_communication_seconds += MPI_Wtime() - communication_start;

    if (rank == 0) {
        send_counts = malloc((size_t)process_count * sizeof(int));
        displacements = malloc((size_t)process_count * sizeof(int));
        if (send_counts == NULL || displacements == NULL) {
            fprintf(stderr, "Could not allocate MPI partition information\n");
            MPI_Abort(MPI_COMM_WORLD, EXIT_FAILURE);
        }
        int base_count = (int)total_students / process_count;
        int remainder = (int)total_students % process_count;
        int offset = 0;
        for (int process = 0; process < process_count; process++) {
            send_counts[process] = base_count + (process < remainder ? 1 : 0);
            displacements[process] = offset;
            offset += send_counts[process];
        }
    }
    local_count = (int)(total_students / (unsigned long long)process_count) +
                  (rank < (int)(total_students % (unsigned long long)process_count) ? 1 : 0);
    local_students = malloc((size_t)(local_count == 0 ? 1 : local_count) * sizeof(Student));
    if (local_students == NULL) {
        fprintf(stderr, "Rank %d could not allocate its student rows\n", rank);
        MPI_Abort(MPI_COMM_WORLD, EXIT_FAILURE);
    }

    check_mpi(MPI_Type_contiguous(6, MPI_INT, &student_type), "create student datatype");
    check_mpi(MPI_Type_commit(&student_type), "commit student datatype");
    check_mpi(MPI_Type_contiguous(2, MPI_INT, &top_type), "create Top 10 datatype");
    check_mpi(MPI_Type_commit(&top_type), "commit Top 10 datatype");
    communication_start = MPI_Wtime();
    check_mpi(MPI_Scatterv(all_students, send_counts, displacements, student_type,
                           local_students, local_count, student_type,
                           0, MPI_COMM_WORLD), "scatter student rows");
    local_communication_seconds += MPI_Wtime() - communication_start;

    local_results = use_openmp ? analyze_openmp(local_students, (size_t)local_count) :
                                 analyze_sequential(local_students, (size_t)local_count);
    merge_partial_results(&global_results, &local_results, rank, process_count, top_type,
                          &local_communication_seconds);
    local_analysis_seconds = MPI_Wtime() - analysis_start;
    check_mpi(MPI_Reduce(&local_analysis_seconds, &analysis_seconds, 1, MPI_DOUBLE,
                         MPI_MAX, 0, MPI_COMM_WORLD), "find slowest analysis time");
    check_mpi(MPI_Reduce(&local_communication_seconds, &communication_seconds, 1,
                         MPI_DOUBLE, MPI_MAX, 0, MPI_COMM_WORLD),
              "find slowest communication time");

    if (rank == 0)
        print_results(&global_results, (size_t)total_students,
                      read_seconds, analysis_seconds, communication_seconds);

    MPI_Type_free(&student_type);
    MPI_Type_free(&top_type);
    free(local_students);
    free(all_students);
    free(send_counts);
    free(displacements);
    MPI_Finalize();
    return EXIT_SUCCESS;
}
