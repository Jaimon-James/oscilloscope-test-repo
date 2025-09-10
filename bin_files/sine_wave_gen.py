#portion have no use
import numpy as np

# === Sine wave parameters ===
#portion have no use
sampling_rate = 48000  # Hz
frequency = 1000       # Hz
duration = 1.0         # seconds
amplitude = 32767      # max for int16

# === Time axis ===
t = np.linspace(0, duration, int(sampling_rate * duration), endpoint=False)

# === Generate sine wave ===
sine_wave = amplitude * np.sin(2 * np.pi * frequency * t)

# === Convert to int16 ===
sine_wave_int16 = sine_wave.astype(np.int16)

# === Write to binary file ===
with open("sine_wave.bin", "wb") as f:
    f.write(sine_wave_int16.tobytes())

print("Done: 'sine_wave.bin' written.")
#portion have no use
