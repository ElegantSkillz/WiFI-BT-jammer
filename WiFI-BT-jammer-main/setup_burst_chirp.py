import time
import adi
import numpy as np

PLUTO_URI = "ip:192.168.2.1"
FS = int(20e6)          # 20 MSPS sample rate
TX_GAIN_DB = 0.0        # AD9363 range: -89.75 dB to 0.0 dB (use -20.0 for low-power lab tests)
IQ_SCALE = 32767.0      # Full-scale 16-bit signed IQ amplitude (use 16384.0 for -6 dB backoff)
HOP_FREQS = [2412000000, 2432000000, 2452000000, 2472000000]

sdr = adi.Pluto(PLUTO_URI)
sdr.sample_rate = FS
sdr.tx_rf_bandwidth = FS
sdr.tx_hardwaregain_chan0 = TX_GAIN_DB
sdr.tx_cyclic_buffer = True


def make_chirp(duration_s, f0, f1, scale=IQ_SCALE):
    n = int(FS * duration_s)
    t = np.arange(n) / FS
    k = (f1 - f0) / duration_s
    phase = 2 * np.pi * (f0 * t + 0.5 * k * t**2)
    return (np.exp(1j * phase) * scale).astype(np.complex64)


# Burst 1: 30 us full-band chirp (-9.5 to +9.5 MHz)
burst1 = make_chirp(30e-6, -9.5e6, 9.5e6)
# Gap 1: 45 us of silence (0 IQ)
gap1 = np.zeros(int(FS * 45e-6), dtype=np.complex64)
# Burst 2: 20 us reverse chirp (+9.5 to -9.5 MHz)
burst2 = make_chirp(20e-6, 9.5e6, -9.5e6)
# Gap 2: 105 us of silence (0 IQ)
gap2 = np.zeros(int(FS * 105e-6), dtype=np.complex64)

iq_frame = np.concatenate([burst1, gap1, burst2, gap2])

sdr.tx(iq_frame)
print(
    f"Cyclic bursty chirp frame uploaded ({len(iq_frame)} samples / "
    f"{len(iq_frame) / FS * 1e6:.0f} us) at {sdr.tx_hardwaregain_chan0} dB gain."
)

phy = sdr.ctx.find_device("ad9361-phy")
tx_lo = phy.find_channel("altvoltage1", is_output=True)

for profile_id, freq in enumerate(HOP_FREQS):
    tx_lo.attrs["frequency"].value = str(freq)
    time.sleep(0.05)
    tx_lo.attrs["fastlock_store"].value = str(profile_id)
    print(f"Stored Fastlock Profile {profile_id} at {freq / 1e6:.1f} MHz")