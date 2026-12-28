from openpyxl import load_workbook

from scaremouse.arduino import Reading
from scaremouse.recording import Recording


def test_save(tmp_path):
    recording = Recording("/sounds/burst.wav", simulated=True)
    for i in range(5):
        recording.add(Reading(i / 10, i * 1.5))
    recording.save(tmp_path / "trial.xlsx")

    workbook = load_workbook(tmp_path / "trial.xlsx")
    rows = list(workbook["Readings"].values)
    assert rows[0] == ("Time (s)", "Load cell reading")
    assert rows[1:] == [(0, 0), (0.1, 1.5), (0.2, 3), (0.3, 4.5), (0.4, 6)]
    trial = dict(workbook["Trial"].values)
    assert trial["Sound"] == "burst.wav"
    assert trial["Readings per second"] == 10
    assert trial["Source"] == "Simulated"
    assert trial["Started"] == recording.started


def test_rate_needs_two_readings():
    recording = Recording("burst.wav")
    assert recording.rate == 0
    recording.add(Reading(0, 1))
    assert recording.rate == 0
