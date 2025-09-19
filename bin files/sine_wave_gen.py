import numpy as np

# === Sine wave parameters ===
sampling_rate = 48000  # in Hz
frequency = 1000       # Hz
duration = 1.0         # seconds
amplitude = 1.0        # normalized amplitude for float32

# === Time axis ===
t = np.linspace(0, duration, int(sampling_rate * duration), endpoint=False)

# === Generate sine wave ===
sine_wave = amplitude * np.sin(2 * np.pi * frequency * t)

# === Convert to float32 (32-bit floating point) ===
sine_wave_float32 = sine_wave.astype(np.float32)

# === Write to binary file (32-bit little endian floating point) ===
with open("sine_wave.bin", "wb") as f:
    # Write each float32 value in little endian format
    f.write(sine_wave_float32.tobytes())

print("Done: 'sine_wave.bin' written.")
print(f"Generated {len(sine_wave_float32)} samples")
print(f"Sample rate: {sampling_rate} Hz")
print(f"Frequency: {frequency} Hz")
print(f"Duration: {duration} seconds")
print(f"Amplitude: {amplitude}")
print(f"Bit depth: 32-bit floating point (little endian)")
print(f"File size: {len(sine_wave_float32) * 4} bytes")
