#portion have no use
import numpy as np

# Parameters
sample_rate = 1000  # samples per second
duration = 1.0      # seconds
step_point = 0.5    # time (in seconds) where step occurs

# Number of samples
total_samples = int(sample_rate * duration)
step_sample = int(sample_rate * step_point)

# Create step wave: 0s before step, 1s after step
wave = np.zeros(total_samples, dtype=np.uint8)
wave[step_sample:] = 255  # 255 to make it full-scale 8-bit

# Write to binary file
with open("step_wave.bin", "wb") as f:
    f.write(wave.tobytes())

print("✅ step_wave.bin generated successfully!")
#portion have no use
