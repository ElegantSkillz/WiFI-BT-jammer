#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#define FREQ_PATH    "/sys/bus/iio/devices/iio:device1/out_altvoltage1_TX_LO_frequency"
#define TX_GAIN_PATH "/sys/bus/iio/devices/iio:device1/out_voltage0_hardwaregain"
#define TX_GAIN_DB   "0.00"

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

    if (write_sysfs(fd_gain, TX_GAIN_DB) < 0) {
        perror("Failed to set TX hardwaregain");
        close(fd_freq);
        close(fd_gain);
        return 1;
    }

    const char *freqs[4] = {"2412000000", "2432000000", "2452000000", "2472000000"};
    srand((unsigned int)time(NULL));
    printf("Starting hopping with VCO calibration at %s dB gain...\n", TX_GAIN_DB);

    int last_idx = -1;
    while (1) {
        int idx = rand() % 4;
        if (idx == last_idx) {
            idx = (idx + 1) % 4;
        }
        last_idx = idx;

        if (write_sysfs(fd_freq, freqs[idx]) < 0) {
            perror("Failed to write TX LO frequency");
            break;
        }

        // Allow VCO calibration and settle time (adjust upward if needed)
        usleep(2000);
    }

    close(fd_freq);
    close(fd_gain);
    return 0;
}