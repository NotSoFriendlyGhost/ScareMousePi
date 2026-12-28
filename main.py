"""Start the ScareMouse interface."""

import argparse

from scaremouse.app import App
from scaremouse.arduino import Arduino, SimulatedArduino


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", help="serial port of the Arduino, if it is not found by itself")
    parser.add_argument(
        "--demo", action="store_true", help="use made-up readings instead of an Arduino"
    )
    args = parser.parse_args()

    App(SimulatedArduino() if args.demo else Arduino(args.port), demo=args.demo).mainloop()


if __name__ == "__main__":
    main()
