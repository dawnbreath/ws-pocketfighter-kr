/* Read-only Beetle WonderSwan host for the T100 input paths. */
#include <libretro.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
static unsigned buttons;
static unsigned char rom[4194304];
uint16_t frame[144][224];
static bool environment(unsigned cmd, void *p) {
    return cmd == RETRO_ENVIRONMENT_SET_PIXEL_FORMAT &&
           *(enum retro_pixel_format *)p == RETRO_PIXEL_FORMAT_RGB565;
}
static void video(const void *data, unsigned w, unsigned h, size_t pitch) {
    if (!data) return;
    if (w != 224 || h != 144 || pitch < 448) abort();
    for (unsigned i = 0; i < h; ++i)
        memcpy(frame[i], (const char *)data + i * pitch, sizeof frame[i]);
}
static size_t batch(const int16_t *d, size_t n) { return n; }
static void sample(int16_t l, int16_t r) {}
static void poll(void) {}
static int16_t input(unsigned port, unsigned dev, unsigned index, unsigned id) {
    return !port && id < 16 && (buttons & (1u << id));
}
int boot(const char *path) {
    FILE *f = fopen(path, "rb");
    if (!f) return 0;
    bool ok = fread(rom, 1, sizeof rom, f) == sizeof rom && fgetc(f) == EOF;
    fclose(f);
    if (!ok) return 0;
    retro_set_environment(environment);
    retro_set_video_refresh(video);
    retro_set_input_poll(poll);
    retro_set_input_state(input);
    retro_set_audio_sample(sample);
    retro_set_audio_sample_batch(batch);
    retro_init();
    struct retro_game_info info = {path, rom, sizeof rom, NULL};
    return retro_load_game(&info);
}
void step(unsigned n, unsigned b) {
    buttons = b;
    while (n--) retro_run();
}
