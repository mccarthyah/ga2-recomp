/* Minimal headless libretro frontend for the pinned MAME 2003-Plus core.
 * Input validation, fresh NVRAM, and provenance are handled by mame_reference.py.
 * A MAME save is not compatible with the native runtime's checkpoint format. */
#include <libretro.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const char *directory;
static unsigned pads[4], pixel_format, frame, capture_every, capture_from;
/* Optional raw audio capture for finite reference diagnostics. */
static FILE *audio_out, *audio_index;
static unsigned audio_first, audio_last;
static size_t audio_frame_samples;
static bool audio_error;
static struct { char *key, *value; } variables[512];
static unsigned variable_count;

static void logger(enum retro_log_level level, const char *fmt, ...) {
    if (level < RETRO_LOG_WARN) return;
    va_list args;
    va_start(args, fmt);
    vfprintf(stderr, fmt, args);
    va_end(args);
}

static bool environment(unsigned command, void *data) {
    switch (command) {
    case RETRO_ENVIRONMENT_GET_LOG_INTERFACE:
        ((struct retro_log_callback *)data)->log = logger;
        return true;
    case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY:
    case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY:
        *(const char **)data = directory;
        return true;
    case RETRO_ENVIRONMENT_SET_PIXEL_FORMAT:
        pixel_format = *(unsigned *)data;
        return pixel_format <= RETRO_PIXEL_FORMAT_RGB565;
    case RETRO_ENVIRONMENT_GET_CORE_OPTIONS_VERSION:
        *(unsigned *)data = 0; /* Receive legacy option defaults. */
        return true;
    case RETRO_ENVIRONMENT_SET_VARIABLES: {
        const struct retro_variable *v = data;
        for (; v->key; ++v) {
            if (variable_count == 512) return false;
            variables[variable_count].key = strdup(v->key);
            const char *value = strstr(v->value, "; ");
            variables[variable_count].value = strdup(value ? value + 2 : v->value);
            if (!variables[variable_count].key || !variables[variable_count].value) exit(1);
            char *end = strchr(variables[variable_count].value, '|');
            if (end) *end = 0;
            ++variable_count;
        }
        return true;
    }
    case RETRO_ENVIRONMENT_GET_VARIABLE: {
        struct retro_variable *v = data;
        for (unsigned i = 0; i < variable_count; ++i) {
            if (!strcmp(v->key, variables[i].key)) {
                v->value = variables[i].value;
                return true;
            }
        }
        return false;
    }
    case RETRO_ENVIRONMENT_GET_VARIABLE_UPDATE:
        *(bool *)data = false;
        return true;
    case RETRO_ENVIRONMENT_SET_INPUT_DESCRIPTORS:
    case RETRO_ENVIRONMENT_SET_CONTROLLER_INFO:
    case RETRO_ENVIRONMENT_SET_PERFORMANCE_LEVEL:
    case RETRO_ENVIRONMENT_SET_GEOMETRY:
    case RETRO_ENVIRONMENT_SET_ROTATION:
    case RETRO_ENVIRONMENT_SET_MESSAGE:
        return true;
    default:
        return false;
    }
}

static void video(const void *data, unsigned width, unsigned height, size_t pitch) {
    if (!data || frame < capture_from || frame % capture_every) return;
    char path[4096];
    if (snprintf(path, sizeof path, "%s/frame-%06u.ppm", directory, frame) >= (int)sizeof path) {
        fprintf(stderr, "capture path too long\n");
        exit(1);
    }
    FILE *out = fopen(path, "wb");
    if (!out) { perror(path); exit(1); }
    fprintf(out, "P6\n%u %u\n255\n", width, height);
    for (unsigned y = 0; y < height; ++y) {
        for (unsigned x = 0; x < width; ++x) {
            const char *row = (const char *)data + y * pitch;
            unsigned pixel = pixel_format == RETRO_PIXEL_FORMAT_XRGB8888
                           ? ((const uint32_t *)row)[x] : ((const uint16_t *)row)[x];
            unsigned char rgb[3];
            if (pixel_format == RETRO_PIXEL_FORMAT_XRGB8888) {
                rgb[0] = pixel >> 16; rgb[1] = pixel >> 8; rgb[2] = pixel;
            } else if (pixel_format == RETRO_PIXEL_FORMAT_RGB565) {
                rgb[0] = ((pixel >> 11) & 31) * 255 / 31;
                rgb[1] = ((pixel >> 5) & 63) * 255 / 63;
                rgb[2] = (pixel & 31) * 255 / 31;
            } else {
                rgb[0] = ((pixel >> 10) & 31) * 255 / 31;
                rgb[1] = ((pixel >> 5) & 31) * 255 / 31;
                rgb[2] = (pixel & 31) * 255 / 31;
            }
            if (fwrite(rgb, 1, 3, out) != 3) { perror("capture write"); exit(1); }
        }
    }
    if (fclose(out)) { perror("capture close"); exit(1); }
}

static void write_audio(const int16_t *data, size_t samples) {
    if (!audio_out || frame < audio_first || frame > audio_last || !samples) return;
    if (!data || samples > SIZE_MAX - audio_frame_samples ||
        fwrite(data, sizeof(int16_t) * 2, samples, audio_out) != samples) {
        audio_error = true;
        return;
    }
    audio_frame_samples += samples;
}
static void audio(int16_t left, int16_t right) {
    const int16_t stereo[2] = {left, right};
    write_audio(stereo, 1);
}
static size_t audio_batch(const int16_t *data, size_t frames) { write_audio(data, frames); return frames; }
static void input_poll(void) {}

/* Classic RetroPad mapping in this core: B/A/Y -> arcade buttons 1/2/3. */
static int16_t input_state(unsigned port, unsigned device, unsigned index, unsigned id) {
    (void)index;
    if (device != RETRO_DEVICE_JOYPAD || port >= 4) return 0;
    unsigned bit = 0;
    switch (id) {
    case RETRO_DEVICE_ID_JOYPAD_B:      bit = 1; break;
    case RETRO_DEVICE_ID_JOYPAD_A:      bit = 2; break;
    case RETRO_DEVICE_ID_JOYPAD_Y:      bit = 4; break;
    case RETRO_DEVICE_ID_JOYPAD_DOWN:   bit = 16; break;
    case RETRO_DEVICE_ID_JOYPAD_UP:     bit = 32; break;
    case RETRO_DEVICE_ID_JOYPAD_RIGHT:  bit = 64; break;
    case RETRO_DEVICE_ID_JOYPAD_LEFT:  bit = 128; break;
    case RETRO_DEVICE_ID_JOYPAD_START: bit = 256; break;
    case RETRO_DEVICE_ID_JOYPAD_SELECT:bit = 512; break;
    }
    return !!(pads[port] & bit);
}

int main(int argc, char **argv) {
    if (argc != 6) {
        fprintf(stderr, "usage: host game.zip output-dir input.txt frames screenshot-every\n");
        return 2;
    }
    directory = argv[2];
    capture_every = strtoul(argv[5], NULL, 10);
    unsigned count = strtoul(argv[4], NULL, 10);
    capture_from = getenv("SHOT_FROM") ? strtoul(getenv("SHOT_FROM"), NULL, 10) : 1;
    if (!capture_every || !count) return 2;
    FILE *inputs = fopen(argv[3], "r");
    if (!inputs) { perror("inputs"); return 1; }
    retro_set_environment(environment);
    retro_set_video_refresh(video);
    retro_set_audio_sample(audio);
    retro_set_audio_sample_batch(audio_batch);
    retro_set_input_poll(input_poll);
    retro_set_input_state(input_state);
    retro_init();
    struct retro_game_info game = {0};
    game.path = argv[1];
    if (!retro_load_game(&game)) { fprintf(stderr, "game load failed\n"); return 1; }
    for (unsigned i = 0; i < 4; ++i) retro_set_controller_port_device(i, RETRO_DEVICE_JOYPAD);
    unsigned load_frame = getenv("LOAD_FRAME") ? strtoul(getenv("LOAD_FRAME"), NULL, 10) : 0;
    unsigned save_frame = getenv("SAVE_FRAME") ? strtoul(getenv("SAVE_FRAME"), NULL, 10) : 0;
    const char *load_path = getenv("LOAD_STATE"), *save_path = getenv("SAVE_STATE");
    /* Opt-in exploratory telemetry; requires the separate GA2 RAM patch.
     * Read only: never use this pointer to change the reference simulation. */
    const char *ram_path = getenv("GA2_MAME_RAM_DUMP");
    const char *ram_first_arg = getenv("GA2_MAME_RAM_FIRST"), *ram_last_arg = getenv("GA2_MAME_RAM_LAST");
    unsigned ram_first = ram_first_arg ? strtoul(ram_first_arg, NULL, 10) : 0;
    unsigned ram_last = ram_last_arg ? strtoul(ram_last_arg, NULL, 10) : 0;
    FILE *ram_out = NULL;
    if (ram_path || ram_first_arg || ram_last_arg) {
        const uint16_t endian = 1;
        if (!ram_path || !ram_first_arg || !ram_last_arg || !ram_first || ram_first > ram_last ||
            ram_last > count || ram_first <= load_frame || *(const uint8_t *)&endian != 1 ||
            !retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM) ||
            retro_get_memory_size(RETRO_MEMORY_SYSTEM_RAM) != 0x10000) {
            fprintf(stderr, "RAM trace needs a little-endian host, patched GA2 core and valid frame range\n"); return 1;
        }
        ram_out = fopen(ram_path, "wb");
        if (!ram_out) { perror("RAM trace"); return 1; }
    }
    const char *audio_path = getenv("GA2_MAME_AUDIO_DUMP"), *audio_index_path = getenv("GA2_MAME_AUDIO_INDEX");
    const char *audio_first_arg = getenv("GA2_MAME_AUDIO_FIRST"), *audio_last_arg = getenv("GA2_MAME_AUDIO_LAST");
    audio_first = audio_first_arg ? strtoul(audio_first_arg, NULL, 10) : 0;
    audio_last = audio_last_arg ? strtoul(audio_last_arg, NULL, 10) : 0;
    if (audio_path || audio_index_path || audio_first_arg || audio_last_arg) {
        const uint16_t endian = 1;
        if (!audio_path || !audio_index_path || !audio_first_arg || !audio_last_arg ||
            !strcmp(audio_path, audio_index_path) || (ram_path && (!strcmp(audio_path, ram_path) || !strcmp(audio_index_path, ram_path))) ||
            !audio_first || audio_first > audio_last || audio_last > count || audio_first <= load_frame ||
            *(const uint8_t *)&endian != 1) {
            fprintf(stderr, "audio trace needs a little-endian host, distinct output paths and valid frame range\n"); return 1;
        }
        audio_out = fopen(audio_path, "wb");
        audio_index = fopen(audio_index_path, "w");
        if (!audio_out || !audio_index) { perror("audio trace"); return 1; }
    }
    if ((load_frame && !load_path) || (load_path && (!load_frame || load_frame >= count)) ||
        (save_frame && (!save_path || save_frame <= load_frame || save_frame > count))) {
        fprintf(stderr, "invalid MAME state frame/path\n"); return 1;
    }
    if (load_path) {
        /* This core refuses unserialize until one frame has run. Never capture it. */
        frame = 0;
        retro_run();
        size_t size = retro_serialize_size();
        unsigned char *state = malloc(size);
        FILE *in = fopen(load_path, "rb");
        if (!size || !state || !in || fread(state, 1, size, in) != size || fgetc(in) != EOF ||
            !retro_unserialize(state, size)) {
            fprintf(stderr, "cannot load MAME state\n"); return 1;
        }
        fclose(in);
        free(state);
    }
    for (frame = 1; frame <= count; ++frame) {
        char line[256];
        if (!fgets(line, sizeof line, inputs) ||
            sscanf(line, "%u,%u,%u,%u", &pads[0], &pads[1], &pads[2], &pads[3]) != 4) {
            fprintf(stderr, "bad input frame %u\n", frame);
            return 1;
        }
        for (unsigned i = 0; i < 4; ++i) {
            if (pads[i] & ~0x3f7u) { fprintf(stderr, "unsupported flags at frame %u\n", frame); return 1; }
        }
        if (frame <= load_frame) continue; /* Consume the original full timeline without running it. */
        audio_frame_samples = 0;
        retro_run();
        if (audio_out && frame >= audio_first && frame <= audio_last &&
            (audio_error || fprintf(audio_index, "%u %zu\n", frame, audio_frame_samples) < 0)) {
            fprintf(stderr, "cannot write reference audio trace\n"); return 1;
        }
        if (ram_out && frame >= ram_first && frame <= ram_last) {
            const void *ram = retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM);
            if (!ram || fwrite(ram, 1, 0x10000, ram_out) != 0x10000) {
                fprintf(stderr, "cannot write reference RAM trace\n"); return 1;
            }
        }
        if (frame == save_frame) {
            size_t size = retro_serialize_size();
            unsigned char *state = malloc(size);
            FILE *out = fopen(save_path, "wb");
            if (!size || !state || !out || !retro_serialize(state, size) || fwrite(state, 1, size, out) != size || fclose(out)) {
                fprintf(stderr, "cannot save MAME state\n"); return 1;
            }
            free(state);
        }
        if (frame % 1000 == 0) fprintf(stderr, "frame %u\n", frame);
    }
    if (ram_out && fclose(ram_out)) { perror("RAM trace close"); return 1; }
    if (audio_out && fclose(audio_out)) { perror("audio trace close"); return 1; }
    audio_out = NULL;
    if (audio_index && fclose(audio_index)) { perror("audio index close"); return 1; }
    audio_index = NULL;
    fclose(inputs);
    retro_unload_game();
    retro_deinit();
    for (unsigned i = 0; i < variable_count; ++i) {
        free(variables[i].key);
        free(variables[i].value);
    }
    return 0;
}
