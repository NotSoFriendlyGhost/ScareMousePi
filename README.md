# ScareMouse Pi

Touchscreen interface for ScareMouse, a system that plays a sound for a mouse and measures how strongly it startles. I built it for tinnitus research with Professor Wei-Ming Yu at Loyola University Chicago.

![The interface after a trial in demo mode, with a graph of simulated readings](docs/interface.png)

A researcher chooses a sound and presses Start. The program plays the sound, graphs the force on the load cell as it arrives, and saves the readings to a spreadsheet.

## Why measure startles

A mouse flinches at a sudden loud sound, but less so when a short silence in the background noise warns it first. A mouse with tinnitus often misses that silence, because the ringing fills it in, so it startles just as strongly. Comparing the two gives researchers a way to test whether a treatment helps.

We presented the project at IEEE EMBC 2024: Caspar Y. Chen, Alice C. Yen and Wei-Ming Yu, "Designing Open-Source Systems for Assessing Tinnitus Relief in Mouse Models."

## What you need

- A Raspberry Pi with a touchscreen, or any computer with Python 3.11 or newer
- An Arduino running [ScareMouseArduino](https://github.com/NotSoFriendlyGhost/ScareMouseArduino), connected by USB
- A speaker

## Run it

With [uv](https://docs.astral.sh/uv/):

```sh
git clone https://github.com/NotSoFriendlyGhost/ScareMousePi.git
cd ScareMousePi
uv run main.py --demo   # simulated readings, no Arduino needed
uv run main.py          # with an Arduino
```

On a Raspberry Pi, install the audio library first with `sudo apt install libportaudio2`.

The Arduino is found by itself. If it isn't, pass its port, such as `uv run main.py --port /dev/ttyACM0`.

## How a trial works

1. Start asks the Arduino to set the load cell to zero.
2. The Arduino answers `START` and sets its clock to zero. The sound begins playing at that moment.
3. Each reading arrives with its time on the Arduino's clock, so a slow screen cannot change the timing.
4. The trial ends when the sound does, or when someone presses Stop.

The computer's audio system adds a short delay before the sound leaves the speaker. The program does not measure it, so measure it on your own setup before relying on exact reaction times.

The spreadsheet has the readings on one sheet, and the sound, start time and sampling rate on another. Readings are in the unit the load cell was calibrated with.

## Code

| File | What it does |
|---|---|
| `main.py` | Starts the program |
| `scaremouse/app.py` | The interface and the steps of a trial |
| `scaremouse/arduino.py` | Messages to and from the Arduino, and the simulated one |
| `scaremouse/sound.py` | Plays the sound |
| `scaremouse/recording.py` | Holds the readings and saves the spreadsheet |

Run the tests with `uv run pytest`.

## Status

This is a research prototype. The program was reorganized in December 2026 and has been tested with simulated readings, but not yet on a Raspberry Pi or with the Arduino. It needs the matching version of the firmware. The earlier version is at commit [`138c426`](https://github.com/NotSoFriendlyGhost/ScareMousePi/tree/138c426).
