import csv

import pytest

import config
import main


SLEEP_SETTINGS = config.DOMAINS["수면기록"]


def make_row(value):
    return {"날짜": "2026-03-03", "구분": "낮잠", "시간": value}


def test_sleep_intervals_include_overnight_duration():
    rows = [make_row("23:30~05:30"), make_row("22:30~01:30")]

    cleaned, dropped = main.정제(rows, SLEEP_SETTINGS)

    assert [row[2] for row in cleaned] == [6, 3]
    assert dropped == {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}


def test_equal_sleep_interval_means_24_hours():
    cleaned, dropped = main.정제([make_row("08:00~08:00")], SLEEP_SETTINGS)

    assert cleaned == [("2026-03-03", "낮잠", 24)]
    assert dropped == {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}


def test_maximum_value_is_included():
    cleaned, dropped = main.정제([make_row("24")], SLEEP_SETTINGS)

    assert cleaned == [("2026-03-03", "낮잠", 24)]
    assert dropped["범위 밖"] == 0


def test_empty_malformed_and_out_of_range_values_are_counted():
    rows = [make_row(""), make_row("24:61~01:00"), make_row("25"), make_row("-1")]

    cleaned, dropped = main.정제(rows, SLEEP_SETTINGS)

    assert cleaned == []
    assert dropped == {"수치가 비어 있음": 1, "숫자가 아님": 1, "범위 밖": 2}


def test_sleep_dataset_row_counts_are_preserved():
    rows = main.읽기(SLEEP_SETTINGS["파일"])
    cleaned, dropped = main.정제(rows, SLEEP_SETTINGS)

    assert len(rows) == 96
    assert len(cleaned) == 92
    assert dropped == {"수치가 비어 있음": 4, "숫자가 아님": 0, "범위 밖": 0}
    assert len(rows) == len(cleaned) + sum(dropped.values())


def test_missing_file_error_is_not_hidden(tmp_path):
    missing_path = tmp_path / "missing.csv"

    with pytest.raises(FileNotFoundError):
        main.읽기(missing_path)


def test_results_can_be_exported_to_csv(tmp_path):
    output_path = tmp_path / "sleep-summary.csv"
    rows = [make_row("23:30~05:30"), make_row("4")]
    cleaned, _ = main.정제(rows, SLEEP_SETTINGS)

    main.결과내보내기(cleaned, SLEEP_SETTINGS, output_path)

    with output_path.open(encoding="utf-8-sig", newline="") as stream:
        exported = list(csv.DictReader(stream))
    assert exported == [{
        "분류": "낮잠",
        "합계": "10",
        "건수": "2",
        "최댓값": "6",
        "단위": "시간",
    }]
