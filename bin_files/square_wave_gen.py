#portion have no use
import numpy as np
from scipy import signal

# === Square wave parameters ===
sampling_rate = 48000  # in Hz
frequency = 1000       # Hz
duration = 1.0         # seconds
amplitude = 32767      # max for int16

# === Time axis ===
t = np.linspace(0, duration, int(sampling_rate * duration), endpoint=False)

# === Generate square wave ===
square_wave = amplitude * signal.square(2 * np.pi * frequency * t)

# === Convert to int16 ===
square_wave_int16 = square_wave.astype(np.int16)

# === Write to binary file ===
with open("square_wave.bin", "wb") as f:
    f.write(square_wave_int16.tobytes())

print("Done: 'square_wave.bin' written.")
#portion have no use
