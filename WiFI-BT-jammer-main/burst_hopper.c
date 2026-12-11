#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#define FASTLOCK_PATH "/sys/bus/iio/devices/iio:device1/out_altvoltage1_TX_LO_fastlock_recall"
#define TX_GAIN_PATH  "/sys/bus/iio/devices/iio:device1/out_voltage0_hardwaregain"

// Active transmit gain vs. muted attenuation (in dB; 0.00 = max AD9363 gain)
#define ACTIVE_GAIN "0.00"
#define MUTED_GAIN  "-89.00"

static int write_sysfs(int fd, const char *val) {
    if (lseek(fd, 0, SEEK_SET) < 0) return -1;
    ssize_t len = (ssize_t)strlen(val);
    return (write(fd, val, (size_t)len) == len) ? 0 : -1;
}

int main(void) {
    int fd_lock = open(FASTLOCK_PATH, O_WRONLY);
    int fd_gain = open(TX_GAIN_PATH, O_WRONLY);

    if (fd_lock < 0 || fd_gain < 0) {
        perror("Failed to open IIO sysfs attributes (check iio:device index)");
        if (fd_lock >= 0) close(fd_lock);
        if (fd_gain >= 0) close(fd_gain);
        return 1;
    }

    const char *profiles[4] = {"0", "1", "2", "3"};
    srand((unsigned int)time(NULL));

    printf("Starting bursty pseudo-random 2.4 GHz interference generator (active: %s dB, muted: %s dB)...\n",
           ACTIVE_GAIN, MUTED_GAIN);

    int last_idx = -1;
    while (1) {
        // 1. ACTIVE BURST PHASE: Perform 2 to 5 rapid hops
        int hops_in_burst = 2 + (rand() % 4);
        if (write_sysfs(fd_gain, ACTIVE_GAIN) < 0) {
            perror("Failed to set ACTIVE_GAIN");
            break;
        }

        for (int h = 0; h < hops_in_burst; h++) {
            int idx = rand() % 4;
            if (idx == last_idx) {
                idx = (idx + 1) % 4;
            }
            last_idx = idx;

            if (write_sysfs(fd_lock, profiles[idx]) < 0) {
                perror("Failed to recall Fastlock profile");
                goto cleanup;
            }

            int dwell_us = 200 + (rand() % 401);
            usleep(dwell_us);
        }

        // 2. QUIET / BACKOFF PHASE: Mute TX so Wi-Fi/BLE devices initiate packets
        if (write_sysfs(fd_gain, MUTED_GAIN) < 0) {
            perror("Failed to set MUTED_GAIN");
            break;
        }

        int quiet_us = 1000 + (rand() % 5001);
        usleep(quiet_us);
    }

cleanup:
    close(fd_lock);
    close(fd_gain);
    return 0;
}