import pytest
import serial

from scaremouse import arduino
from scaremouse.arduino import Arduino, Event, Reading, SimulatedArduino, parse_line


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("1062,3.47\r", Reading(1.062, 3.47)),
        ("0,-0.25", Reading(0.0, -0.25)),
        ("START\r", Event("START")),
        ("ERROR,Load cell not found", Event("ERROR", "Load cell not found")),
        ("", None),
        ("62", None),
        ("10,", None),
        ("10,nan", None),
        ("10,3.4,7", None),
        ("\ufffd\ufffd,1", None),
    ],
)
def test_parse_line(line, expected):
    assert parse_line(line) == expected


class FakeSerial:
    def __init__(self, *args, **kwargs):
        self.incoming = b""
        self.sent = b""
        self.unplugged = False

    @property
    def in_waiting(self):
        if self.unplugged:
            raise OSError("Device not configured")
        return len(self.incoming)

    def read(self, count):
        data, self.incoming = self.incoming[:count], self.incoming[count:]
        return data

    def write(self, data):
        self.sent += data

    def close(self):
        pass


@pytest.fixture
def board(monkeypatch):
    monkeypatch.setattr(serial, "Serial", FakeSerial)
    board = Arduino("test-port")
    assert board.connect()
    return board


def test_a_line_can_arrive_in_pieces(board):
    board._serial.incoming = b"START\r\n12,1."
    assert board.poll() == [Event("START")]
    board._serial.incoming = b"50\r\n25,2.00\r\n"
    assert board.poll() == [Reading(0.012, 1.5), Reading(0.025, 2.0)]


def test_connecting_twice_keeps_the_port_open(board):
    port = board._serial
    board.connect()
    assert board._serial is port


def test_unplugging_disconnects(board):
    board._serial.unplugged = True
    assert board.poll() == []
    assert not board.connected


def test_commands(board):
    board.start()
    board.stop()
    assert board._serial.sent == b"SR"


def test_no_arduino(monkeypatch):
    monkeypatch.setattr(arduino.list_ports, "comports", lambda: [])
    board = Arduino()
    assert not board.connect()
    assert board.poll() == []


def test_simulation_keeps_its_rate_however_often_it_is_polled():
    now = 0.0
    board = SimulatedArduino(clock=lambda: now)
    board.connect()
    board.start()
    messages = board.poll()
    now = 0.4
    messages += board.poll()
    now = 1.0
    messages += board.poll()
    assert messages[0] == Event("START")
    assert [reading.seconds for reading in messages[1:]] == [round(i * 0.0125, 3) for i in range(80)]
