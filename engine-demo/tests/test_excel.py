from openpyxl import load_workbook

from classeur.cli import main
from classeur.excel import read_cohort, write_cohort
from classeur.generate import synthetic_cohort


def test_cohort_round_trip(tmp_path):
    students = synthetic_cohort(30, seed=3)
    path = tmp_path / "cohort.xlsx"
    write_cohort(students, path)
    assert read_cohort(path) == students


def test_cli_generate_then_allocate(tmp_path, capsys):
    cohort, out = tmp_path / "cohort.xlsx", tmp_path / "out.xlsx"
    assert main(["generate", str(cohort), "--students", "40", "--classes", "2"]) == 0
    assert main(["allocate", str(cohort), "--classes", "2", "--attempts", "2", "-o", str(out)]) == 0
    sheets = load_workbook(out).sheetnames
    assert sheets == ["Summary", "Classes", "CE2 1", "CE2 2"]
    assert "overall" in capsys.readouterr().out


def test_cli_reports_bad_input(tmp_path, capsys):
    bad = tmp_path / "bad.xlsx"
    from openpyxl import Workbook

    wb = Workbook()
    wb.active.append(["Name only"])
    wb.save(bad)
    assert main(["allocate", str(bad)]) == 1
    assert "Missing column" in capsys.readouterr().err
