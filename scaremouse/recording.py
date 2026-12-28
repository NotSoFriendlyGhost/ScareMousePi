"""The readings from one trial, and saving them to a spreadsheet."""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook


@dataclass
class Recording:
    sound: str
    simulated: bool = False
    started: datetime = field(default_factory=lambda: datetime.now().replace(microsecond=0))
    times: list[float] = field(default_factory=list)
    values: list[float] = field(default_factory=list)

    def add(self, reading):
        self.times.append(reading.seconds)
        self.values.append(reading.value)

    @property
    def rate(self):
        """Average readings per second, or 0 if there are too few to tell."""
        if len(self.times) < 2 or self.times[-1] == self.times[0]:
            return 0.0
        return (len(self.times) - 1) / (self.times[-1] - self.times[0])

    def save(self, path):
        workbook = Workbook()
        readings = workbook.active
        readings.title = "Readings"
        readings.append(["Time (s)", "Load cell reading"])
        for row in zip(self.times, self.values):
            readings.append(row)

        trial = workbook.create_sheet("Trial")
        trial.append(["Sound", Path(self.sound).name])
        trial.append(["Started", self.started])
        trial.append(["Readings", len(self.times)])
        trial.append(["Readings per second", round(self.rate, 1)])
        trial.append(["Source", "Simulated" if self.simulated else "Arduino"])
        trial.column_dimensions["A"].width = trial.column_dimensions["B"].width = 24
        readings.column_dimensions["B"].width = 18
        workbook.save(path)
