#portion have no use
import numpy as np
from scipy import signal

# === Triangle wave parameters ===
sampling_rate = 48000  # Hz
frequency = 1000       # Hz
duration = 1.0         # seconds
amplitude = 32767      # max for int16

# === Time axis ===
t = np.linspace(0, duration, int(sampling_rate * duration), endpoint=False)

# === Generate triangle wave ===
triangle_wave = amplitude * signal.sawtooth(2 * np.pi * frequency * t, width=0.5)

# === Convert to int16 ===
triangle_wave_int16 = triangle_wave.astype(np.int16)

# === Write to binary file ===
with open("triangle_wave.bin", "wb") as f:
    f.write(triangle_wave_int16.tobytes())

print("Done: 'triangle_wave.bin' written.")
#portion have no use
