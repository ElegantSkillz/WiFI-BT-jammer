import random
import time
import adi
import numpy as np

PLUTO_URI = "ip:192.168.2.1"
FS = int(20e6)
ACTIVE_GAIN_DB = 0.0        # AD9363 range: -89.75 to 0.0 dB (use -20.0 for low-power lab tests)
MUTED_GAIN_DB = -89.0
IQ_SCALE = 32767.0

WIFI_1_13_HZ = [2412000000 + 5_000_000 * i for i in range(13)]      # 2412 .. 2472 MHz
BT_0_78_HZ = [2402000000 + 1_000_000 * i for i in range(79)]        # 2402 .. 2480 MHz (79 channels)
SWEEP_FREQS_HZ = sorted(set(WIFI_1_13_HZ + BT_0_78_HZ))


def make_chirp(duration_s: float, f0: float, f1: float, fs: int, scale: float) -> np.ndarray:
    n = int(fs * duration_s)
    t = np.arange(n) / fs
    k = (f1 - f0) / duration_s
    phase = 2 * np.pi * (f0 * t + 0.5 * k * t**2)
    return (np.exp(1j * phase) * scale).astype(np.complex64)


def build_burst_frame(fs: int, scale: float) -> np.ndarray:
    burst1 = make_chirp(30e-6, -9.5e6, 9.5e6, fs, scale)
    gap1 = np.zeros(int(fs * 45e-6), dtype=np.complex64)
    burst2 = make_chirp(20e-6, 9.5e6, -9.5e6, fs, scale)
    gap2 = np.zeros(int(fs * 105e-6), dtype=np.complex64)
    return np.concatenate([burst1, gap1, burst2, gap2])


def main() -> None:
    sdr = adi.Pluto(PLUTO_URI)
    sdr.sample_rate = FS
    sdr.tx_rf_bandwidth = FS
    sdr.tx_lo = SWEEP_FREQS_HZ[0]
    sdr.tx_hardwaregain_chan0 = ACTIVE_GAIN_DB
    sdr.tx_cyclic_buffer = True

    iq_frame = build_burst_frame(FS, IQ_SCALE)
    sdr.tx(iq_frame)
    print(
        f"Sweeping {len(SWEEP_FREQS_HZ)} frequencies (Wi-Fi 1-13 & BT 0-78) at "
        f"active gain {ACTIVE_GAIN_DB} dB. Press Ctrl+C to stop."
    )

    last_freq = None
    try:
        while True:
            # Active burst phase: random hops across Wi-Fi and Bluetooth frequencies
            hops_in_burst = random.randint(4, 10)
            sdr.tx_hardwaregain_chan0 = ACTIVE_GAIN_DB

            for _ in range(hops_in_burst):
                candidates = [f for f in SWEEP_FREQS_HZ if f != last_freq]
                freq = random.choice(candidates)
                last_freq = freq

                sdr.tx_lo = freq
                time.sleep(random.uniform(0.001, 0.003))

            # Quiet / backoff phase
            sdr.tx_hardwaregain_chan0 = MUTED_GAIN_DB
            time.sleep(random.uniform(0.005, 0.015))

    except KeyboardInterrupt:
        print("\nStopping sweep...")
    finally:
        sdr.tx_hardwaregain_chan0 = -89.75
        sdr.tx_destroy_buffer()


if __name__ == "__main__":
    main()