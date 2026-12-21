/* Headless Beetle WonderSwan probe. stdin is a map probe or a 4 MiB cold boot.
 * stdout contains native 224x144 RGB565 frames. No file access or persistent saves. */
#include <libretro.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static uint8_t rom[4 * 1024 * 1024];
static uint16_t lcd[144][224], expected[144][224];
static bool valid, rgb565;

static bool environment(unsigned cmd, void *data) {
    if (cmd != RETRO_ENVIRONMENT_SET_PIXEL_FORMAT) return false;
    rgb565 = *(enum retro_pixel_format *)data == RETRO_PIXEL_FORMAT_RGB565;
    return rgb565;
}
static void video(const void *data, unsigned width, unsigned height, size_t pitch) {
    if (!data) return;
    if (width != 224 || height != 144 || !rgb565 || pitch < sizeof lcd[0]) exit(2);
    for (unsigned i = 0; i < height; ++i)
        memcpy(lcd[i], (const uint8_t *)data + i * pitch, sizeof lcd[i]);
    valid = true;
}
static size_t batch(const int16_t *samples, size_t frames) { return frames; }
static void sample(int16_t l, int16_t r) {}
static void poll(void) {}
static int16_t input(unsigned port, unsigned dev, unsigned index, unsigned id) { return 0; }

int main(int argc, char **argv) {
    bool checkpoint = argc == 2 && !strcmp(argv[1], "--checkpoint");
    bool resume = argc == 2 && !strcmp(argv[1], "--resume");
    bool cold = checkpoint || resume || (argc == 2 && !strcmp(argv[1], "--cold"));
    if (argc != 1 && !cold) return 2;
    size_t size = cold ? sizeof rom : 65536;
    if (fread(rom, 1, size, stdin) != size) return 3;
    retro_set_environment(environment);
    retro_set_video_refresh(video);
    retro_set_audio_sample(sample);
    retro_set_audio_sample_batch(batch);
    retro_set_input_poll(poll);
    retro_set_input_state(input);
    retro_init();
    struct retro_game_info info = {"probe.wsc", rom, size, NULL};
    if (!retro_load_game(&info)) return 4;
    if (cold) {
        size_t len = (checkpoint || resume) ? retro_serialize_size() : 0;
        void *state = len ? malloc(len) : NULL;
        if ((checkpoint || resume) && !state) return 6;
        if (resume && (fread(state, 1, len, stdin) != len || fgetc(stdin) != EOF)) return 13;
        for (unsigned i = 0; i < (resume ? 240 : 180); ++i) {
            /* Continue from the other cartridge's frame 120 after a full cold run. */
            if (i == 180 && !retro_unserialize(state, len)) return 9;
            valid = false;
            retro_run();
            if (!valid || fwrite(lcd, 1, sizeof lcd, stdout) != sizeof lcd) return 12;
            if (checkpoint && i == 119 && !retro_serialize(state, len)) return 6;
        }
        if (checkpoint && fwrite(state, 1, len, stdout) != len) return 14;
        free(state);
        retro_unload_game();
        retro_deinit();
        return 0;
    }
    for (unsigned i = 0; i < 12; ++i) retro_run();
    if (!valid) return 5;
    memcpy(expected, lcd, sizeof lcd);
    size_t len = retro_serialize_size();
    void *state = malloc(len);
    if (!len || !state || !retro_serialize(state, len)) return 6;
    uint8_t *ram = retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM);
    if (!ram || retro_get_memory_size(RETRO_MEMORY_SYSTEM_RAM) < 0x1800) return 7;
    /* A blank BG map must visibly change the frame before testing restore. */
    memset(ram + 0x1000, 0, 2048);
    retro_run();
    retro_run();
    if (!memcmp(expected, lcd, sizeof lcd)) return 8;
    if (!retro_unserialize(state, len)) return 9;
    free(state);
    valid = false;
    retro_run();
    retro_run();
    if (!valid || memcmp(expected, lcd, sizeof lcd)) return 10;
    retro_unload_game();
    retro_deinit();
    return fwrite(lcd, 1, sizeof lcd, stdout) == sizeof lcd ? 0 : 11;
}
