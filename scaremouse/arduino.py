"""Talk to the Arduino that reads the load cell.

The messages are described in the ScareMouseArduino README. Nothing here blocks:
the interface calls `poll()` many times a second and gets whatever has arrived.
"""

import math
import random
import time
from dataclasses import dataclass

import serial
from serial.tools import list_ports

BAUD_RATE = 115200

# USB makers of Arduino boards, and of the serial chips on common copies.
ARDUINO_VENDORS = {0x2341, 0x2A03, 0x1A86, 0x0403}


@dataclass(frozen=True)
class Reading:
    seconds: float  # since the Arduino started the trial
    value: float  # in the unit the load cell was calibrated with


@dataclass(frozen=True)
class Event:
    name: str  # READY, START, STOP or ERROR
    detail: str = ""


def parse_line(line):
    """Turn one line from the Arduino into a Reading or an Event, or None if it is damaged."""
    first, _, rest = line.strip().partition(",")
    if first in {"READY", "START", "STOP", "ERROR"}:
        return Event(first, rest)
    try:
        value = float(rest)
        return Reading(int(first) / 1000, value) if math.isfinite(value) else None
    except ValueError:
        return None


def find_port():
    """Return the first serial port that looks like an Arduino, or None."""
    for port in list_ports.comports():
        if port.vid in ARDUINO_VENDORS:
            return port.device
    return None


class Arduino:
    """A real Arduino. The port stays open, because opening it restarts an Uno."""

    def __init__(self, port=None):
        self.port = port
        self._serial = None
        self._buffer = b""

    @property
    def connected(self):
        return self._serial is not None

    def connect(self):
        """Try to connect. Return whether it worked."""
        port = self.port or find_port()
        if port and not self.connected:
            try:
                self._serial = serial.Serial(port, BAUD_RATE, timeout=0, write_timeout=1)
                self._buffer = b""
            except (serial.SerialException, OSError):
                self._serial = None
        return self.connected

    def start(self):
        self._send(b"S")

    def stop(self):
        self._send(b"R")

    def poll(self):
        """Return every message that has arrived since the last call."""
        if not self.connected:
            return []
        try:
            self._buffer += self._serial.read(self._serial.in_waiting)
        except (serial.SerialException, OSError):
            self.close()
            return []
        *lines, self._buffer = self._buffer.split(b"\n")
        messages = (parse_line(line.decode("ascii", "replace")) for line in lines)
        return [message for message in messages if message]

    def close(self):
        if self._serial:
            self._serial.close()
        self._serial = None

    def _send(self, command):
        if not self.connected:
            return
        try:
            self._serial.write(command)
        except (serial.SerialException, OSError):
            self.close()


class SimulatedArduino:
    """Made-up readings, for trying the interface without any hardware."""

    INTERVAL = 0.0125  # 80 readings per second

    def __init__(self, clock=time.perf_counter):
        self.connected = False
        self._clock = clock
        self._started = None
        self._count = 0
        self._pending = []

    def connect(self):
        self.connected = True
        return True

    def start(self):
        self._started = self._clock()
        self._count = 0
        self._pending.append(Event("START"))

    def stop(self):
        if self._started is not None:
            self._started = None
            self._pending.append(Event("STOP"))

    def poll(self):
        messages, self._pending = self._pending, []
        if self._started is not None:
            due = int((self._clock() - self._started) / self.INTERVAL)
            for i in range(self._count, due):
                messages.append(Reading(round(i * self.INTERVAL, 3), self._value(i * self.INTERVAL)))
            self._count = max(self._count, due)
        return messages

    def close(self):
        self.connected = False

    @staticmethod
    def _value(seconds):
        """Sensor noise, with a jump that dies away every three seconds."""
        since_jump = (seconds + 1) % 3
        jump = 40 * math.exp(-since_jump * 9) * math.cos(since_jump * 40) if seconds >= 2 else 0
        return round(jump + random.gauss(0, 0.6), 2)
