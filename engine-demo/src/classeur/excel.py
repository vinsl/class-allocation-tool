"""Excel in, Excel out: the format school staff already work with.

Input: one row per student (see COLUMNS). Several WITH / WITHOUT columns are
allowed; header matching ignores case, accents and spacing.

Output: a "Summary" sheet with the checks, a "Classes" sheet with class
statistics, and one sheet per class listing its students.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from .model import Problem, Student, normalise
from .report import Report

COLUMNS = [
    "Full name",
    "Gender",
    "Previous class",
    "English /5",
    "French /5",
    "Maths /5",
    "Behaviour /5",
    "Individual plan",
    "WITH",
    "WITH",
    "WITH",
    "WITH",
    "WITHOUT",
    "WITHOUT",
    "WITHOUT",
    "WITHOUT",
    "Not in class",
]
REQUIRED = ["full name", "gender", "previous class", "english /5", "french /5", "maths /5", "behaviour /5"]

HEADER_FILL = PatternFill("solid", fgColor="E8E4DA")
FAIL_FILL = PatternFill("solid", fgColor="F6D8CC")
BOLD = Font(bold=True)


class InputError(ValueError):
    """The workbook cannot be read as a cohort. The message is meant for staff."""


# --- input -------------------------------------------------------------------


def write_cohort(students: Iterable[Student], path: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Cohort"
    ws.append(COLUMNS)
    for s in students:
        withs = list(s.with_requests) + [None] * (4 - len(s.with_requests))
        withouts = list(s.without_requests) + [None] * (4 - len(s.without_requests))
        ws.append(
            [
                s.name,
                s.gender,
                s.previous_class,
                s.english,
                s.french,
                s.maths,
                s.behaviour,
                "Yes" if s.individual_plan else "No",
                *withs[:4],
                *withouts[:4],
                s.forbidden_class,
            ]
        )
    _style_header(ws)
    wb.save(path)


def read_cohort(path: Path) -> list[Student]:
    ws = load_workbook(path, read_only=True, data_only=True).active
    rows = ws.iter_rows(values_only=True)
    try:
        header = [normalise(str(h or "")) for h in next(rows)]
    except StopIteration:
        raise InputError("The workbook is empty") from None
    missing = [c for c in REQUIRED if c not in header]
    if missing:
        raise InputError(f"Missing column(s): {', '.join(missing)}")

    def col(name: str) -> int:
        return header.index(name)

    with_cols = [i for i, h in enumerate(header) if h == "with"]
    without_cols = [i for i, h in enumerate(header) if h == "without"]
    plan_col = header.index("individual plan") if "individual plan" in header else None
    forbidden_col = header.index("not in class") if "not in class" in header else None

    students = []
    for line, row in enumerate(rows, start=2):
        if not row or not row[col("full name")]:
            continue
        try:
            students.append(
                Student(
                    name=str(row[col("full name")]).strip(),
                    gender=str(row[col("gender")]).strip().upper()[:1],
                    previous_class=str(row[col("previous class")]).strip(),
                    english=int(row[col("english /5")]),
                    french=int(row[col("french /5")]),
                    maths=int(row[col("maths /5")]),
                    behaviour=int(row[col("behaviour /5")]),
                    individual_plan=plan_col is not None and _truthy(row[plan_col]),
                    with_requests=tuple(str(row[c]).strip() for c in with_cols if row[c]),
                    without_requests=tuple(str(row[c]).strip() for c in without_cols if row[c]),
                    forbidden_class=(
                        str(row[forbidden_col]).strip()
                        if forbidden_col is not None and row[forbidden_col]
                        else None
                    ),
                )
            )
        except (TypeError, ValueError) as exc:
            raise InputError(f"Row {line}: {exc}") from exc
    if not students:
        raise InputError("No students found")
    return students


def _truthy(value: object) -> bool:
    return normalise(str(value or "")) in {"yes", "oui", "y", "o", "1", "true", "x"}


# --- output ------------------------------------------------------------------


def write_allocation(problem: Problem, classes: list[list[int]], report: Report, path: Path) -> None:
    wb = Workbook()
    summary = wb.active
    summary.title = "Summary"
    summary.append(["Check", "Passed", "Total", "Rate"])
    for category, (ok, total) in report.by_category().items():
        summary.append([category, ok, total, ok / total])
    summary.append([])
    summary.append(["Overall satisfaction", None, None, report.satisfaction])
    summary.cell(summary.max_row, 1).font = BOLD
    for row in summary.iter_rows(min_row=2, min_col=4, max_col=4):
        row[0].number_format = "0.0%"
    if report.failures():
        summary.append([])
        summary.append(["To review"])
        summary.cell(summary.max_row, 1).font = BOLD
        for f in report.failures():
            summary.append([f.category, f.subject])
            summary.cell(summary.max_row, 2).fill = FAIL_FILL
    _style_header(summary)

    stats = wb.create_sheet("Classes")
    stats.append(
        [
            "Class",
            "Students",
            "% boys",
            "Behaviour",
            "English",
            "French",
            "Maths",
            "Individual plans",
            "Behaviour 5",
            "Largest former class",
            "Share",
        ]
    )
    for c in report.classes:
        stats.append(
            [
                c.name,
                c.size,
                c.boys_share,
                *(round(c.means[a], 2) for a in ("behaviour", "english", "french", "maths")),
                c.individual_plans,
                c.behaviour_5,
                c.top_previous_class,
                c.top_previous_share,
            ]
        )
    for row in stats.iter_rows(min_row=2):
        row[2].number_format = row[10].number_format = "0%"
    _style_header(stats)

    st = problem.students
    for k, members in enumerate(classes):
        ws = wb.create_sheet(problem.class_names[k][:31])
        ws.append(
            [
                "Full name",
                "Gender",
                "Previous class",
                "English",
                "French",
                "Maths",
                "Behaviour",
                "Individual plan",
                "Friends in class",
            ]
        )
        in_class = set(members)
        for i in sorted(members, key=lambda i: st[i].name):
            s = st[i]
            friends = [st[j].name for j in problem.with_of[i] if j in in_class]
            ws.append(
                [
                    s.name,
                    s.gender,
                    s.previous_class,
                    s.english,
                    s.french,
                    s.maths,
                    s.behaviour,
                    "Yes" if s.individual_plan else "",
                    ", ".join(friends),
                ]
            )
            if problem.with_of[i] and not friends:
                ws.cell(ws.max_row, 9).fill = FAIL_FILL
        _style_header(ws)
    wb.save(path)


def _style_header(ws: Worksheet) -> None:
    for cell in ws[1]:
        cell.font = BOLD
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center")
    ws.freeze_panes = "A2"
    for idx, column in enumerate(ws.columns, start=1):
        width = max(len(str(c.value)) if c.value is not None else 0 for c in column)
        ws.column_dimensions[get_column_letter(idx)].width = min(max(10, width + 2), 45)
