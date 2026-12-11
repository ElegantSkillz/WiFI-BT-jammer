import adi
import numpy as np

PLUTO_URI = "ip:192.168.2.1"
FS = int(20e6)
TX_GAIN_DB = 0.0        # -89.75 to 0.0 dB (use -20.0 for low-power lab tests)
IQ_SCALE = 32767.0
START_FREQ_HZ = 2412000000

sdr = adi.Pluto(PLUTO_URI)
sdr.sample_rate = FS
sdr.tx_rf_bandwidth = FS
sdr.tx_lo = START_FREQ_HZ
sdr.tx_hardwaregain_chan0 = TX_GAIN_DB
sdr.tx_cyclic_buffer = True

chirp_duration = 25e-6
num_samples = int(FS * chirp_duration)
t = np.arange(num_samples) / FS
f_start, f_end = -9.5e6, 9.5e6
k = (f_end - f_start) / chirp_duration
phase = 2 * np.pi * (f_start * t + 0.5 * k * t**2)
iq = (np.exp(1j * phase) * IQ_SCALE).astype(np.complex64)

sdr.tx(iq)
print(f"Cyclic 20 MHz chirp running at {sdr.tx_hardwaregain_chan0} dB gain, LO {sdr.tx_lo / 1e6:.1f} MHz.")