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


def make_chirp(duration_s, f0, f1, scale=IQ_SCALE):
    n = int(FS * duration_s)
    t = np.arange(n) / FS
    k = (f1 - f0) / duration_s
    phase = 2 * np.pi * (f0 * t + 0.5 * k * t**2)
    return (np.exp(1j * phase) * scale).astype(np.complex64)


burst1 = make_chirp(30e-6, -9.5e6, 9.5e6)
gap1 = np.zeros(int(FS * 45e-6), dtype=np.complex64)
burst2 = make_chirp(20e-6, 9.5e6, -9.5e6)
gap2 = np.zeros(int(FS * 105e-6), dtype=np.complex64)

iq_frame = np.concatenate([burst1, gap1, burst2, gap2])
sdr.tx(iq_frame)
print(f"Cyclic bursty chirp uploaded ({len(iq_frame)} samples) at {sdr.tx_hardwaregain_chan0} dB gain.")