#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#define FASTLOCK_PATH "/sys/bus/iio/devices/iio:device1/out_altvoltage1_TX_LO_fastlock_recall"
#define TX_GAIN_PATH  "/sys/bus/iio/devices/iio:device1/out_voltage0_hardwaregain"
#define TX_GAIN_DB    "0.00"   // 0.00 dB = max AD9363 TX gain; use "-20.00" for low-power lab tests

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

    if (write_sysfs(fd_gain, TX_GAIN_DB) < 0) {
        perror("Failed to set TX hardwaregain");
        close(fd_lock);
        close(fd_gain);
        return 1;
    }

    const char *profiles[4] = {"0", "1", "2", "3"};
    srand((unsigned int)time(NULL));

    printf("Starting pseudo-random 2.4 GHz ISM hopping at %s dB gain (Ctrl+C to stop)...\n", TX_GAIN_DB);

    int last_idx = -1;
    while (1) {
        int idx = rand() % 4;
        if (idx == last_idx) {
            idx = (idx + 1) % 4;
        }
        last_idx = idx;

        if (write_sysfs(fd_lock, profiles[idx]) < 0) {
            perror("Failed to write fastlock recall");
            break;
        }

        usleep(300);
    }

    close(fd_lock);
    close(fd_gain);
    return 0;
}