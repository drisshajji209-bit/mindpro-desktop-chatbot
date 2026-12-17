import io
import collections
import numpy as np
import sounddevice as sd
import soundfile as sf


class AudioRecorder:

    def __init__(self):

        self.stream = None
        self.audio_chunks = []
        self.sample_rate = None
        self.last_audio = None

        # Live waveform history (smoothed levels, 0.0 - 1.0)
        self.levels = collections.deque(maxlen=160)
        self._smooth_level = 0.0

    # ---------------- START RECORDING ----------------

    def start_recording(self):

        if self.stream is not None:
            raise RuntimeError("Recording is already active.")

        self.audio_chunks = []
        self.levels.clear()
        self._smooth_level = 0.0

        # Get the microphone's default sample rate
        device = sd.query_devices(kind="input")
        self.sample_rate = int(device["default_samplerate"])

        # Small blocks -> callback fires ~90x/second -> smooth waveform
        stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype="int16",
            blocksize=512,
            callback=self.audio_callback
        )

        self.stream = stream
        try:
            stream.start()
        except Exception:
            self.stream = None
            stream.close()
            raise

    # ---------------- AUDIO CALLBACK ----------------

    def audio_callback(self, indata, _frames, _time_info, status):

        del _frames, _time_info
        if status:
            print("Audio status:", status)

        self.audio_chunks.append(indata.copy())

        # --- Level for the live waveform ---
        rms = float(np.sqrt(np.mean(indata.astype(np.float32) ** 2)))

        # Normalize int16 -> 0..1 and boost so speech is clearly visible
        level = min(1.0, (rms / 32768.0) * 3.0)
        level = max(level, 0.02)  # small visible floor for silence

        # Fast attack, slow release -> fluid motion
        if level > self._smooth_level:
            self._smooth_level = (
                0.55 * self._smooth_level + 0.45 * level
            )
        else:
            self._smooth_level = (
                0.88 * self._smooth_level + 0.12 * level
            )

        self.levels.append(self._smooth_level)

    def get_audio_levels(self):
        """Return the recent smoothed levels for the waveform."""
        return list(self.levels)

    # ---------------- STOP RECORDING ----------------

    def stop_recording(self):

        if self.stream is None:
            raise RuntimeError("No recording is active.")

        stream = self.stream
        self.stream = None

        try:
            stream.stop()
        finally:
            stream.close()

        if not self.audio_chunks:
            raise RuntimeError("No audio was recorded.")

        # Combine recorded audio
        audio = np.concatenate(self.audio_chunks, axis=0)
        self.audio_chunks = []

        # Keep for in-app playback
        self.last_audio = audio

        # Convert to WAV format
        buffer = io.BytesIO()
        sf.write(buffer, audio, self.sample_rate,
                 format="WAV", subtype="PCM_16")
        audio_bytes = buffer.getvalue()

        return audio_bytes

    # ---------------- CLEANUP ----------------

    def close(self):

        if self.stream is not None:
            stream = self.stream
            self.stream = None
            try:
                stream.stop()
            finally:
                stream.close()

        self.audio_chunks = []