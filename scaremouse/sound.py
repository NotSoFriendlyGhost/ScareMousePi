"""Play the sound for a trial."""

import sounddevice
import soundfile


class Sound:
    """A sound file, read into memory first so that playing it starts quickly."""

    def __init__(self, path):
        self.path = path
        self._samples, self._rate = soundfile.read(path, dtype="float32", always_2d=True)
        self.seconds = len(self._samples) / self._rate

    def play(self):
        sounddevice.play(self._samples, self._rate)

    def stop(self):
        sounddevice.stop()

    @property
    def playing(self):
        try:
            return sounddevice.get_stream().active
        except RuntimeError:  # Nothing has been played yet
            return False
