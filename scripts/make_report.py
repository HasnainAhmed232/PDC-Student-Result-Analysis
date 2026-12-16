"""Create the course report PDF from measured results and generated graphs."""
import csv
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    Flowable, Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)


ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
GRAPHS = RESULTS / "graphs"
REPORT = ROOT / "report"
SUMMARY = RESULTS / "summary.csv"
OUTPUT = REPORT / "ResultAnalysis_Report.pdf"
DATASETS = [("small.csv", "100,000"), ("medium.csv", "1,000,000"), ("large.csv", "10,000,000")]


def load_summary():
    with SUMMARY.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def make_table(rows, widths, font_size=8):
    table = Table(rows, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#24476B")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("LEADING", (0, 0), (-1, -1), font_size + 2),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#B8C2CC")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F8")]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return table


def footer(canvas, document):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#B8C2CC"))
    canvas.line(0.65 * inch, 0.52 * inch, 7.65 * inch, 0.52 * inch)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#4B5563"))
    canvas.drawString(0.68 * inch, 0.34 * inch, "CS-401 Parallel and Distributed Computing")
    canvas.drawRightString(7.62 * inch, 0.34 * inch, f"Page {document.page}")
    canvas.restoreState()


def main():
    required_graphs = [
        "speedup_large.png", "efficiency_large.png",
        "analysis_time_by_size.png", "read_analysis_stacked.png",
    ]
    if not SUMMARY.exists() or any(not (GRAPHS / name).exists() for name in required_graphs):
        raise SystemExit("Run python analyze_results.py after completing benchmark.sh first.")
    rows = load_summary()
    if any(row["runs_in_median"] != "5" for row in rows):
        raise SystemExit("The report requires five measured runs for each configuration.")

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="ReportTitle", parent=styles["Title"],
                              fontName="Helvetica-Bold", fontSize=22, leading=27,
                              textColor=colors.HexColor("#183B5B"), alignment=TA_CENTER,
                              spaceAfter=14))
    styles.add(ParagraphStyle(name="Subtitle", parent=styles["Normal"],
                              fontSize=11, leading=15, alignment=TA_CENTER,
                              textColor=colors.HexColor("#425466"), spaceAfter=12))
    styles.add(ParagraphStyle(name="Body", parent=styles["BodyText"],
                              fontSize=9.2, leading=13, spaceAfter=7, alignment=TA_LEFT))
    styles.add(ParagraphStyle(name="Section", parent=styles["Heading1"],
                              fontSize=16, leading=20, textColor=colors.HexColor("#183B5B"),
                              spaceBefore=2, spaceAfter=9))
    styles.add(ParagraphStyle(name="Subsection", parent=styles["Heading2"],
                              fontSize=11, leading=14, textColor=colors.HexColor("#24476B"),
                              spaceBefore=7, spaceAfter=4))
    styles.add(ParagraphStyle(name="Small", parent=styles["BodyText"],
                              fontSize=8, leading=10, spaceAfter=4))

    REPORT.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(OUTPUT), pagesize=A4,
                            rightMargin=0.68 * inch, leftMargin=0.68 * inch,
                            topMargin=0.62 * inch, bottomMargin=0.72 * inch,
                            title="Parallel and Distributed Student Result Analysis")
    story = []

    # Page 1: title and executive summary.
    story += [Spacer(1, 0.7 * inch),
              Paragraph("Parallel and Distributed<br/>Student Result Analysis", styles["ReportTitle"]),
              Paragraph("Sequential, OpenMP, MPI, and hybrid MPI plus OpenMP", styles["Subtitle"]),
              Spacer(1, 0.15 * inch),
              Paragraph("CS-401 Parallel and Distributed Computing", styles["Subtitle"]),
              Paragraph("Group number: not assigned yet<br/>"
                        "Members: Muhammad Nouman Rana and Hasnain Ahmed<br/>"
                        "Report date: 16 December 2026", styles["Subtitle"]),
              Spacer(1, 0.2 * inch), Paragraph("Summary", styles["Section"]),
              Paragraph("This project analyzes the same student CSV data in four ways. All four "
                        "versions produced matching statistics on the three required datasets. "
                        "The measured results show that OpenMP gives the shortest analysis time "
                        "on this single shared-memory machine for the medium and large datasets. "
                        "MPI distribution and collective communication reduce its benefit on this "
                        "one-node workload. The hybrid version was measured as required and is "
                        "compared using the same correctness and timing rules.", styles["Body"]),
              Paragraph("Machine", styles["Subsection"]),
              make_table([
                  ["Item", "Recorded environment"],
                  ["CPU", "Intel Core i7-8650U, 4 physical cores, 8 logical processors"],
                  ["Memory", "15 GiB RAM"],
                  ["Operating system", "Windows 11 host, WSL 1, Ubuntu 22.04"],
                  ["Compiler and MPI", "GCC 11.4.0, Open MPI 4.1.2"],
                  ["Build flags", "C11, -O2, OpenMP enabled"],
              ], [1.55 * inch, 5.15 * inch], 8),
              Spacer(1, 0.15 * inch),
              Paragraph("These results describe one WSL environment. Open MPI reported that "
                        "kernel CMA support is unavailable under the environment's ptrace "
                        "restrictions and used its fallback shared-memory mechanism.", styles["Small"]),
              PageBreak()]

    # Page 2: problem and requirements.
    story += [Paragraph("1. Problem and required results", styles["Section"]),
              Paragraph("The program reads one row per student. Each row has a unique roll number "
                        "and five integer marks from 0 to 100. It calculates totals, averages, "
                        "subject pass rates, overall pass/fail counts, highest and lowest marks, "
                        "and the ten highest student averages. A student passes only when every "
                        "mark is at least 50.", styles["Body"]),
              Paragraph("The Top 10 is ranked using the integer sum of the five marks. This gives "
                        "the same ordering as average because every student has exactly five "
                        "subjects. Ties go to the smaller roll number. For equal extreme marks, "
                        "the smaller roll number wins, then the lower subject number.", styles["Body"]),
              make_table([
                  ["Dataset", "Rows", "Purpose"],
                  ["small.csv", "100,000", "Check scaling at the smallest required size"],
                  ["medium.csv", "1,000,000", "Required live demonstration dataset"],
                  ["large.csv", "10,000,000", "Main performance comparison"],
              ], [1.4 * inch, 1.1 * inch, 4.2 * inch]),
              Spacer(1, 0.12 * inch),
              Paragraph("The teacher-provided generator uses its fixed seed and exact CSV header. "
                        "Generated datasets are kept outside the source submission archive.", styles["Body"]),
              Paragraph("Numeric handling", styles["Subsection"]),
              Paragraph("All accumulated marks and counts use `long long`. The largest total is "
                        "well above a 32-bit signed integer. Averages are computed only after "
                        "integer sums are complete, then printed to the required precision.", styles["Body"]),
              PageBreak()]

    # Page 3: shared/sequential/OpenMP design.
    story += [Paragraph("2. Shared design, sequential baseline, and OpenMP", styles["Section"]),
              Paragraph("The `Student` structure stores one roll number and five marks. The shared "
                        "CSV reader checks the header, parses each integer, validates mark ranges, "
                        "and grows a heap array as rows are read. The four executables reuse the "
                        "same reader, result structure, Top 10 helper, and output function.", styles["Body"]),
              Paragraph("Sequential mode", styles["Subsection"]),
              Paragraph("After loading the CSV, the sequential version scans each student once. "
                        "During the scan it updates the integer sums, pass counts, extremes, and a "
                        "bounded list of ten best students. It is the timing baseline for speedup.", styles["Body"]),
              Paragraph("OpenMP mode", styles["Subsection"]),
              Paragraph("The OpenMP version uses a parallel-for loop over students. OpenMP "
                        "reductions create private sums and counts for each thread and combine "
                        "them after the loop. Each thread separately keeps its local high/low "
                        "locations and short Top 10 list; the main thread merges those lists after "
                        "the parallel region. No critical section or atomic counter is used in the "
                        "student loop.", styles["Body"]),
              Paragraph("Top 10 merging", styles["Subsection"]),
              Paragraph("The program does not sort millions of students. It keeps at most ten "
                        "students per worker and merges those small lists. A global Top 10 student "
                        "must be in the Top 10 of the worker that owns that row, so this merge is "
                        "sufficient.", styles["Body"]),
              PageBreak()]

    # Page 4: MPI and hybrid, with a simple distribution diagram.
    story += [Paragraph("3. MPI and hybrid design", styles["Section"]),
              Paragraph("For MPI and hybrid modes, rank 0 reads the CSV. MPI_Scatterv divides the "
                        "records into contiguous blocks. The first remainder ranks receive one "
                        "extra student, so the partition works when the row count is not evenly "
                        "divisible by the process count.", styles["Body"])]

    class DistributionDiagram(Flowable):
        def __init__(self):
            super().__init__()

        def wrap(self, width, height):
            return width, 1.42 * inch

        def drawOn(self, canvas, x, y, _sW=0):
            canvas.saveState()
            box_y = y + 0.48 * inch
            boxes = [
                (x + 0.08 * inch, "Rank 0\nreads CSV"),
                (x + 1.70 * inch, "MPI_Scatterv\ncontiguous blocks"),
                (x + 3.32 * inch, "Ranks analyze\nlocal rows"),
                (x + 4.94 * inch, "Reduce + gather\nrank 0 prints"),
            ]
            box_w, box_h = 1.28 * inch, 0.70 * inch
            for box_x, label in boxes:
                canvas.setFillColor(colors.HexColor("#EDF4F8"))
                canvas.setStrokeColor(colors.HexColor("#24476B"))
                canvas.roundRect(box_x, box_y, box_w, box_h, 5, fill=1, stroke=1)
                canvas.setFillColor(colors.HexColor("#183B5B"))
                canvas.setFont("Helvetica", 8)
                canvas.drawCentredString(box_x + box_w / 2, box_y + 0.43 * inch, label.split("\n")[0])
                canvas.drawCentredString(box_x + box_w / 2, box_y + 0.23 * inch, label.split("\n")[1])
            for start_x, end_x in [(1.36, 1.70), (2.98, 3.32), (4.60, 4.94)]:
                canvas.setStrokeColor(colors.HexColor("#24476B"))
                canvas.line(x + start_x * inch, box_y + box_h / 2,
                            x + (end_x - 0.08) * inch, box_y + box_h / 2)
                canvas.line(x + (end_x - 0.17) * inch, box_y + box_h / 2 + 0.07 * inch,
                            x + (end_x - 0.08) * inch, box_y + box_h / 2)
                canvas.line(x + (end_x - 0.17) * inch, box_y + box_h / 2 - 0.07 * inch,
                            x + (end_x - 0.08) * inch, box_y + box_h / 2)
            canvas.setFont("Helvetica-Oblique", 8)
            canvas.drawString(x + 2.35 * inch, y + 0.16 * inch,
                              "Hybrid: each MPI rank uses OpenMP threads for its local analysis.")
            canvas.restoreState()

    story += [DistributionDiagram(),
              Paragraph("Each rank computes its partial sums and pass counts. MPI_Reduce combines "
                        "these with SUM. MPI_MINLOC and MPI_MAXLOC combine a mark and its location "
                        "using MPI_2INT, preserving the deterministic tie rule. Each rank sends its "
                        "local Top 10 to rank 0, which merges the candidates.", styles["Body"]),
              Paragraph("In hybrid mode, MPI_Init_thread requests MPI_THREAD_FUNNELED. OpenMP "
                        "threads analyze the rank's local block, while all MPI calls remain on the "
                        "initializing thread. The program checks that MPI provided the requested "
                        "thread support.", styles["Body"]),
              Paragraph("The MPI analysis timer starts after a barrier. It includes count broadcast, "
                        "row distribution, local analysis, and result communication. The printed "
                        "analysis time is the slowest rank's elapsed time.", styles["Body"]),
              PageBreak()]

    # Page 5: correctness and measurement methodology.
    story += [Paragraph("4. Correctness and measurement method", styles["Section"]),
              Paragraph("Correctness was checked before the final timing pass. A 12-row fixture "
                        "covers ties, 49/50 pass boundaries, and uneven partitions; its expected "
                        "statistics were calculated by hand. A second fixture contains the exact "
                        "three rows printed in the teacher handout.", styles["Body"]),
              Paragraph("The project context file lists 67.4667 as the handout example's overall "
                        "average. Recalculating the handout rows gives a total mark sum of 1,037 "
                        "and 15 marks per student group, so the arithmetic average is 69.1333. "
                        "The implementation and expected fixture use the handout rows and the "
                        "calculated value.", styles["Body"]),
              Paragraph("`scripts/verify.sh` runs the sequential baseline and compares all non-timing "
                        "output lines from every OpenMP, MPI, and hybrid configuration on all "
                        "three datasets. The final run reported a match for every comparison.", styles["Body"]),
              Paragraph("Timing rules", styles["Subsection"]),
              make_table([
                  ["Measurement", "Method"],
                  ["Read", "Time to load the CSV into memory"],
                  ["Analysis", "Statistics work; MPI distribution and result communication included"],
                  ["Communication", "MPI collective calls timed separately; maximum rank reported"],
                  ["Total", "Read time plus analysis time"],
                  ["Summary", "Five raw runs per configuration; medians used in tables and graphs"],
              ], [1.35 * inch, 5.35 * inch]),
              Spacer(1, 0.12 * inch),
              Paragraph("The raw CSV contains 195 timing rows (13 configurations x 3 datasets x "
                        "5 repetitions). Sequential and OpenMP use omp_get_wtime; MPI and hybrid "
                        "use MPI_Wtime. All programs are built with -O2.", styles["Body"]),
              PageBreak()]

    # Page 6: best configuration table for each dataset.
    story += [Paragraph("5. Measured performance", styles["Section"]),
              Paragraph("The table shows the fastest measured configuration for each version and "
                        "dataset. Speedup is sequential analysis median divided by the selected "
                        "analysis median. Efficiency is speedup divided by worker count.", styles["Body"])]
    for dataset, size in DATASETS:
        dataset_rows = [row for row in rows if row["dataset"] == dataset]
        story += [Spacer(1, 0.06 * inch),
                  Paragraph(f"{dataset} ({size} students)", styles["Subsection"])]
        table_rows = [["Version", "Config", "Read", "Analysis", "Comm.", "Speedup", "Eff."]]
        for version in ("sequential", "openmp", "mpi", "hybrid"):
            row = next(item for item in dataset_rows if item["version"] == version)
            table_rows.append([
                version, row["threads"] + " thread(s)" if version == "openmp" else
                (row["processes"] + " process(es)" if version == "mpi" else
                 (row["processes"] + "x" + row["threads"] if version == "hybrid" else "1")),
                row["median_read_seconds"], row["median_analysis_seconds"],
                row["median_communication_seconds"], row["speedup"],
                row["efficiency_percent"] + "%",
            ])
        story += [Spacer(1, 0.08 * inch),
                  make_table(table_rows,
                             [1.05 * inch, 1.16 * inch, 0.88 * inch, 0.95 * inch,
                              0.82 * inch, 0.78 * inch, 0.62 * inch], 7.2)]
    story += [Spacer(1, 0.14 * inch),
              Paragraph("These values are observations from this machine, not universal rankings. "
                        "MPI data distribution and collective calls were included in its analysis "
                        "time. The single-node setup makes communication overhead important.", styles["Small"]),
              PageBreak()]

    # Pages 7 and 8: required graphs.
    for heading, graph in [
        ("6. Speedup and efficiency on the large dataset", "speedup_large.png"),
        ("7. Scaling and read-time share", "analysis_time_by_size.png"),
    ]:
        story += [Paragraph(heading, styles["Section"]),
                  Image(str(GRAPHS / graph), width=6.9 * inch, height=4.2 * inch),
                  Spacer(1, 0.12 * inch)]
        if graph == "speedup_large.png":
            story += [Image(str(GRAPHS / "efficiency_large.png"), width=6.9 * inch, height=4.2 * inch),
                      Paragraph("Hybrid points share p = 8 because all four required hybrid "
                                "configurations use eight total workers. MPI efficiencies include "
                                "the cost of data and result communication.", styles["Small"])]
        else:
            story += [Image(str(GRAPHS / "read_analysis_stacked.png"), width=6.9 * inch, height=3.2 * inch),
                      Paragraph("The bottom segment is CSV reading; the upper segment is analysis. "
                                "The chart uses each version's fastest measured analysis "
                                "configuration for each dataset.", styles["Small"])]
        story.append(PageBreak())

    # Page 9: interpretation and student completion items.
    large_openmp = next(row for row in rows
                        if row["dataset"] == "large.csv" and row["version"] == "openmp"
                        and row["threads"] == "8")
    large_mpi = next(row for row in rows
                     if row["dataset"] == "large.csv" and row["version"] == "mpi"
                     and row["processes"] == "4")
    large_hybrid = next(row for row in rows
                        if row["dataset"] == "large.csv" and row["version"] == "hybrid"
                        and row["processes"] == "1" and row["threads"] == "8")
    omp_serial = float(large_openmp["estimated_serial_fraction"]) * 100
    mpi_comm_share = 100.0 * float(large_mpi["median_communication_seconds"]) / float(large_mpi["median_analysis_seconds"])
    hybrid_comm_share = 100.0 * float(large_hybrid["median_communication_seconds"]) / float(large_hybrid["median_analysis_seconds"])
    story += [Paragraph("8. Discussion and conclusion", styles["Section"]),
              Paragraph("OpenMP gave the shortest large-dataset analysis time because threads "
                        "share the already-loaded array and do not need to distribute it between "
                        "processes. MPI can be slower than sequential on one machine when "
                        "distribution and collective communication cost more than the saved "
                        "analysis work. For the large dataset, MPI's best configuration spent "
                        f"{mpi_comm_share:.1f}% of its analysis interval in collectives; the best "
                        f"hybrid configuration spent {hybrid_comm_share:.1f}%. These intervals "
                        "include time waiting inside MPI calls.", styles["Body"]),
              Paragraph("Speedup remains below the ideal line because not all work can be divided "
                        "perfectly, each worker must maintain local Top 10 and extreme results, "
                        "and memory traffic grows with worker count. The large dataset uses "
                        "substantial memory bandwidth; the timing data alone does not prove a "
                        "specific cache or false-sharing effect. For the 8-thread OpenMP "
                        f"large-dataset run, Amdahl's law gives an effective serial fraction of "
                        f"about {omp_serial:.1f}% from the measured speedup. This estimate includes "
                        "implementation and measurement effects, so it is an approximation rather "
                        "than a direct count of serial instructions. Full estimates are in "
                        "results/summary.csv.", styles["Body"]),
              Paragraph("The hybrid combinations all use eight total workers in the required "
                        "matrix. Their observed differences therefore show the effect of changing "
                        "the balance between processes and threads at the same worker count. They "
                        "do not establish how hybrid speedup scales across different total worker "
                        "counts.", styles["Body"]),
              Paragraph("Conclusion", styles["Subsection"]),
              Paragraph("For this single shared-memory machine and these tests, OpenMP is the "
                        "best choice for the largest dataset. MPI and hybrid code are included to "
                        "demonstrate distributed work and correct result merging, but their "
                        "communication cost should be weighed against computation before choosing "
                        "them for a one-node run.", styles["Body"]),
              Paragraph("Contribution statements (complete before submission)", styles["Subsection"]),
              Paragraph("Muhammad Nouman Rana: [write a paragraph describing his actual work.]<br/>"
                        "Hasnain Ahmed: [write a paragraph describing his actual work.]", styles["Body"]),
              Paragraph("Source: CS-401 Semester Project handout, Parallel and Distributed Student "
                        "Result Analysis System. The report values were generated from the raw "
                        "timing CSV included with this project.", styles["Small"])]

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(f"Created {OUTPUT}")


if __name__ == "__main__":
    main()
