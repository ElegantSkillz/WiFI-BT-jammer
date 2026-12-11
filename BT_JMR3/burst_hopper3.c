#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#define FREQ_PATH    "/sys/bus/iio/devices/iio:device1/out_altvoltage1_TX_LO_frequency"
#define TX_GAIN_PATH "/sys/bus/iio/devices/iio:device1/out_voltage0_hardwaregain"
#define ACTIVE_GAIN  "0.00"
#define MUTED_GAIN   "-89.00"

static int write_sysfs(int fd, const char *val) {
    if (lseek(fd, 0, SEEK_SET) < 0) return -1;
    ssize_t len = (ssize_t)strlen(val);
    return (write(fd, val, (size_t)len) == len) ? 0 : -1;
}

int main(void) {
    int fd_freq = open(FREQ_PATH, O_WRONLY);
    int fd_gain = open(TX_GAIN_PATH, O_WRONLY);
    if (fd_freq < 0 || fd_gain < 0) {
        perror("Failed to open IIO sysfs attributes (check iio:device index)");
        if (fd_freq >= 0) close(fd_freq);
        if (fd_gain >= 0) close(fd_gain);
        return 1;
    }

    const char *freqs[4] = {"2412000000", "2432000000", "2452000000", "2472000000"};
    srand((unsigned int)time(NULL));
    printf("Starting burst hopper with VCO calibration (active: %s dB, muted: %s dB)...\n",
           ACTIVE_GAIN, MUTED_GAIN);

    int last_idx = -1;
    while (1) {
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

            if (write_sysfs(fd_freq, freqs[idx]) < 0) {
                perror("Failed to write TX LO frequency");
                goto cleanup;
            }

            int dwell_us = 1000 + (rand() % 2001);
            usleep(dwell_us);
        }

        if (write_sysfs(fd_gain, MUTED_GAIN) < 0) {
            perror("Failed to set MUTED_GAIN");
            break;
        }

        int quiet_us = 1000 + (rand() % 5001);
        usleep(quiet_us);
    }

cleanup:
    close(fd_freq);
    close(fd_gain);
    return 0;
}