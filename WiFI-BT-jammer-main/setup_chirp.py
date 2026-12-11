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

chirp_duration = 25e-6
num_samples = int(FS * chirp_duration)
t = np.arange(num_samples) / FS

f_start = -9.5e6
f_end = 9.5e6
k = (f_end - f_start) / chirp_duration

phase = 2 * np.pi * (f_start * t + 0.5 * k * t**2)
iq = (np.exp(1j * phase) * IQ_SCALE).astype(np.complex64)

sdr.tx(iq)
print(f"Cyclic 20 MHz chirp running in FPGA at {sdr.tx_hardwaregain_chan0} dB gain.")

phy = sdr.ctx.find_device("ad9361-phy")
tx_lo = phy.find_channel("altvoltage1", is_output=True)

for profile_id, freq in enumerate(HOP_FREQS):
    tx_lo.attrs["frequency"].value = str(freq)
    time.sleep(0.05)
    tx_lo.attrs["fastlock_store"].value = str(profile_id)
    print(f"Stored Fastlock Profile {profile_id} at {freq / 1e6:.1f} MHz")

print("Setup complete. You can now run the C hopper onboard the PlutoSDR.")