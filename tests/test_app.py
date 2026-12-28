"""Run whole trials through the interface, with a fake Arduino and a silent sound."""

import tkinter as tk

import pytest

from scaremouse import app as app_module
from scaremouse.arduino import Event, Reading


class FakeArduino:
    def __init__(self):
        self.connected = True
        self.messages = []
        self.commands = []

    def connect(self):
        return self.connected

    def start(self):
        self.commands.append("start")

    def stop(self):
        self.commands.append("stop")

    def poll(self):
        messages, self.messages = self.messages, []
        return messages

    def close(self):
        self.connected = False


class FakeSound:
    path = "burst.wav"
    seconds = 1
    playing = False

    def play(self):
        self.playing = True

    def stop(self):
        self.playing = False


@pytest.fixture
def app():
    try:
        app = app_module.App(FakeArduino())
    except tk.TclError:
        pytest.skip("needs a display")
    app.withdraw()
    app.after = lambda *args: None  # The tests call _tick themselves
    app.sound = FakeSound()
    app._refresh()
    yield app
    app.destroy()


def receive(app, *messages):
    app.arduino.messages.extend(messages)
    app._tick()


def test_the_sound_waits_for_the_arduino(app):
    app.toggle_trial()
    app._tick()
    assert not app.sound.playing
    receive(app, Event("START"), Reading(0.0, 1), Reading(0.1, 2))
    assert app.sound.playing
    assert app.recording.values == [1, 2]


def test_the_trial_ends_with_the_sound(app):
    app.toggle_trial()
    receive(app, Event("START"), Reading(0.0, 1), Reading(0.1, 2))
    app.sound.playing = False
    app._tick()
    assert app.state_name == "idle"
    assert app.arduino.commands == ["start", "stop"]
    assert not app.saved
    assert not app.save_button.instate(["disabled"])


def test_an_arduino_that_is_still_starting_is_asked_again(app):
    app.toggle_trial()
    receive(app, Event("READY"))
    assert app.arduino.commands == ["start", "start"]


def test_a_silent_arduino_times_out(app):
    app.toggle_trial()
    app.requested_at -= 60
    app._tick()
    assert app.state_name == "idle"
    assert not app.sound.playing


@pytest.mark.parametrize("problem", ["unplugged", "restarted"])
def test_losing_the_arduino_keeps_the_readings(app, problem):
    app.toggle_trial()
    receive(app, Event("START"), Reading(0.0, 1))
    if problem == "unplugged":
        app.arduino.connected = False
        app._tick()
    else:
        receive(app, Event("READY"))
    assert app.state_name == "idle"
    assert not app.sound.playing
    assert app.recording.values == [1]


def test_a_missing_load_cell_is_reported(app):
    app.toggle_trial()
    receive(app, Event("ERROR", "Load cell not found"))
    assert app.state_name == "idle"
    assert app.status_label["text"] == "Load cell not found"


def test_start_needs_a_sound_and_an_arduino(app):
    assert not app.trial_button.instate(["disabled"])
    app.sound = None
    app._refresh()
    assert app.trial_button.instate(["disabled"])
