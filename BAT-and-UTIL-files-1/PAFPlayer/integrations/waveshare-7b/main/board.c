#include "board.h"
#include "swarm.h"

#include <string.h>
#include <stdatomic.h>
#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "esp_check.h"
#include "esp_heap_caps.h"
#include "esp_lcd_panel_ops.h"
#include "esp_lcd_panel_rgb.h"
#include "esp_lcd_touch_gt911.h"
#include "esp_lv_adapter.h"
#include "esp_system.h"
#include "esp_attr.h"
#include <stdio.h>
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/idf_additions.h"
#include "freertos/task.h"
#include "lvgl.h"

// Pin assignments and 7B timing are documented in THIRD-PARTY-NOTICES.md.
static const char *TAG = "waveshare_7b";
static RTC_NOINIT_ATTR struct {
    uint32_t magic, count;
    char reason[160];
} boot_record;
enum { BOOT_RECORD_MAGIC = 0x50414652 };

static const char *reset_name(esp_reset_reason_t reason)
{
    switch (reason) {
    case ESP_RST_POWERON: return "Power on";
    case ESP_RST_EXT: return "External reset button";
    case ESP_RST_SW: return "Software restart";
    case ESP_RST_PANIC: return "Firmware panic";
    case ESP_RST_INT_WDT: return "Interrupt watchdog timeout";
    case ESP_RST_TASK_WDT: return "Task watchdog timeout";
    case ESP_RST_WDT: return "Watchdog reset";
    case ESP_RST_BROWNOUT: return "Power supply brownout";
    default: return "Hardware reset";
    }
}

void display_board_boot_log(void)
{
    const esp_reset_reason_t reset = esp_reset_reason();
    const bool valid = boot_record.magic == BOOT_RECORD_MAGIC;
    if (!valid || reset == ESP_RST_POWERON) boot_record.count = 0;
    if (!valid || reset != ESP_RST_SW)
        snprintf(boot_record.reason, sizeof(boot_record.reason), "%s", reset_name(reset));
    boot_record.magic = BOOT_RECORD_MAGIC;
    ++boot_record.count;
    ESP_LOGW(TAG, "Device boot %u; reason: %s", (unsigned)boot_record.count, boot_record.reason);
}

const char *display_board_boot_reason(void) { return boot_record.reason; }
unsigned display_board_boot_count(void) { return boot_record.count; }

void display_board_reboot(const char *reason)
{
    boot_record.magic = BOOT_RECORD_MAGIC;
    snprintf(boot_record.reason, sizeof(boot_record.reason), "%s", reason);
    ESP_LOGW(TAG, "Rebooting: %s", boot_record.reason);
    vTaskDelay(pdMS_TO_TICKS(80));
    esp_restart();
}

static const gpio_num_t touch_interrupt = GPIO_NUM_4;
static i2c_master_dev_handle_t control_chip;
static const lv_draw_buf_t *last_scanout;
static lv_display_t *display_handle;
static esp_lcd_panel_handle_t panel_handle;
static atomic_uint flush_count;
static atomic_bool resync_requested;
static atomic_uint rgb_frames, rgb_underruns, rgb_max_frame_us, rgb_last_frame_us;
static atomic_uint first_underrun_ms, last_eof, expected_eof;

// Optional driver probe, called in IRAM at VSYNC before underrun recovery.
void IRAM_ATTR paf_rgb_frame_probe(unsigned completed, unsigned expected)
{
    const uint32_t now = (uint32_t)esp_timer_get_time();
    const uint32_t previous = atomic_exchange_explicit(&rgb_last_frame_us, now, memory_order_relaxed);
    atomic_fetch_add_explicit(&rgb_frames, 1, memory_order_relaxed);
    if (completed < expected) {
        atomic_fetch_add_explicit(&rgb_underruns, 1, memory_order_relaxed);
        if (!atomic_load_explicit(&first_underrun_ms, memory_order_relaxed))
            atomic_store_explicit(&first_underrun_ms, now / 1000, memory_order_relaxed);
        atomic_store_explicit(&last_eof, completed, memory_order_relaxed);
        atomic_store_explicit(&expected_eof, expected, memory_order_relaxed);
    }
    const unsigned period = now - previous;
    if (previous && period > atomic_load_explicit(&rgb_max_frame_us, memory_order_relaxed))
        atomic_store_explicit(&rgb_max_frame_us, period, memory_order_relaxed);
}

void display_board_scanout_stats(display_scanout_stats_t *stats)
{
    stats->frames = atomic_load(&rgb_frames);
    stats->underruns = atomic_load(&rgb_underruns);
    stats->max_frame_us = atomic_load(&rgb_max_frame_us);
    stats->last_frame_us = atomic_load(&rgb_last_frame_us);
    stats->first_underrun_ms = atomic_load(&first_underrun_ms);
    stats->last_eof = atomic_load(&last_eof);
    stats->expected_eof = atomic_load(&expected_eof);
}

void display_board_full_speed(void)
{
    static bool full_speed;
    if (!full_speed && esp_lcd_rgb_panel_set_pclk(panel_handle, 30000000) == ESP_OK) {
        full_speed = true;
        ESP_LOGI(TAG, "Cold-cache startup complete; scanout 30 MHz");
    }
}

void display_board_resync(void)
{
    atomic_store(&resync_requested, true);
}

static void note_touch(lv_event_t *event)
{
    swarm_touch();
}

static void remember_scanout(lv_event_t *event)
{
    lv_display_t *display = lv_event_get_target(event);
    if (lv_display_flush_is_last(display)) {
        last_scanout = lv_display_get_buf_active(display);
        atomic_fetch_add_explicit(&flush_count, 1, memory_order_relaxed);
    }
}

esp_err_t display_board_read_frame(display_frame_reader_t reader, void *context)
{
    if (esp_lv_adapter_lock(500) != ESP_OK) return ESP_ERR_TIMEOUT;
    const lv_draw_buf_t *frame = last_scanout;
    const size_t row_bytes = SCREEN_WIDTH * sizeof(uint16_t);
    const bool valid = frame && frame->header.w == SCREEN_WIDTH
        && frame->header.h == SCREEN_HEIGHT && frame->header.cf == LV_COLOR_FORMAT_RGB565
        && frame->header.stride >= row_bytes;
    const esp_err_t result = valid ? reader(frame->data, frame->header.stride, context) : ESP_ERR_INVALID_STATE;
    esp_lv_adapter_unlock();
    return result;
}

static esp_err_t copy_frame(const uint8_t *source, size_t stride, void *context)
{
    uint8_t *pixels = context;
    const size_t row_bytes = SCREEN_WIDTH * sizeof(uint16_t);
    for (size_t y = 0; y < SCREEN_HEIGHT; ++y) {
        memcpy(pixels + y * row_bytes, source + y * stride, row_bytes);
    }
    return ESP_OK;
}

bool display_board_copy_frame(uint8_t *pixels)
{
    return display_board_read_frame(copy_frame, pixels) == ESP_OK;
}

enum {
    CONTROL_ADDRESS = 0x24,
    REGISTER_MODE = 0x02,
    REGISTER_OUTPUT = 0x03,
    REGISTER_PWM = 0x05,
    TOUCH_RESET = 1 << 1,
    BACKLIGHT = 1 << 2,
};

static esp_err_t write_control(uint8_t reg, uint8_t value)
{
    uint8_t command[] = {reg, value};
    const esp_err_t result = i2c_master_transmit(control_chip, command, sizeof(command), 100);
    // The 7B's controller can apply a new value to the previous register if writes overlap.
    vTaskDelay(pdMS_TO_TICKS(20) + 1);
    return result;
}

static esp_err_t read_control(uint8_t reg, uint8_t *value)
{
    const esp_err_t result = i2c_master_transmit_receive(control_chip, &reg, 1, value, 1, 100);
    vTaskDelay(pdMS_TO_TICKS(20) + 1);
    return result;
}

static esp_err_t verify_control(uint8_t reg, uint8_t expected)
{
    uint8_t value;
    ESP_RETURN_ON_ERROR(read_control(reg, &value), TAG, "read panel control");
    if (value == expected) return ESP_OK;

    ESP_LOGW(TAG, "Panel register 0x%02x changed from 0x%02x to 0x%02x. Restoring.",
             reg, expected, value);
    ESP_RETURN_ON_ERROR(write_control(reg, expected), TAG, "restore panel control");
    ESP_RETURN_ON_ERROR(read_control(reg, &value), TAG, "verify panel control");
    return value == expected ? ESP_OK : ESP_ERR_INVALID_RESPONSE;
}

static esp_err_t verify_backlight(void)
{
    ESP_RETURN_ON_ERROR(verify_control(REGISTER_MODE, 0xff), TAG, "panel direction");
    ESP_RETURN_ON_ERROR(verify_control(REGISTER_PWM, 0), TAG, "backlight duty");
    return verify_control(REGISTER_OUTPUT, 0xff);
}

static esp_err_t prepare_touch(i2c_master_bus_handle_t bus, esp_lcd_touch_handle_t *touch, bool upside_down)
{
    // The GT911 samples INT during reset. A low level selects I2C address 0x5d.
    ESP_RETURN_ON_ERROR(gpio_set_direction(touch_interrupt, GPIO_MODE_OUTPUT), TAG, "GT911 INT");
    ESP_RETURN_ON_ERROR(write_control(REGISTER_OUTPUT, 0xff & ~(BACKLIGHT | TOUCH_RESET)), TAG, "touch reset");
    vTaskDelay(pdMS_TO_TICKS(20));
    ESP_RETURN_ON_ERROR(gpio_set_level(touch_interrupt, 0), TAG, "GT911 address select");
    vTaskDelay(pdMS_TO_TICKS(20));
    ESP_RETURN_ON_ERROR(write_control(REGISTER_OUTPUT, 0xff & ~BACKLIGHT), TAG, "release touch reset");
    vTaskDelay(pdMS_TO_TICKS(80));
    ESP_RETURN_ON_ERROR(gpio_set_direction(touch_interrupt, GPIO_MODE_INPUT), TAG, "GT911 INT input");

    esp_lcd_panel_io_handle_t io;
    esp_lcd_panel_io_i2c_config_t bus_config = ESP_LCD_TOUCH_IO_I2C_GT911_CONFIG();
    bus_config.scl_speed_hz = 400000;
    ESP_RETURN_ON_ERROR(esp_lcd_new_panel_io_i2c(bus, &bus_config, &io), TAG, "touch I2C");
    esp_lcd_touch_config_t config = {
        .x_max = SCREEN_WIDTH,
        .y_max = SCREEN_HEIGHT,
        .rst_gpio_num = GPIO_NUM_NC,
        .int_gpio_num = touch_interrupt,
        .flags = {.mirror_x = upside_down, .mirror_y = upside_down},
    };
    return esp_lcd_touch_new_i2c_gt911(io, &config, touch);
}

static esp_err_t start_board_on_render_core(bool upside_down)
{
    i2c_master_bus_handle_t bus;
    i2c_master_bus_config_t bus_config = {
        .i2c_port = I2C_NUM_0,
        .sda_io_num = GPIO_NUM_8,
        .scl_io_num = GPIO_NUM_9,
        .clk_source = I2C_CLK_SRC_DEFAULT,
        .glitch_ignore_cnt = 7,
        .flags.enable_internal_pullup = true,
    };
    ESP_RETURN_ON_ERROR(i2c_new_master_bus(&bus_config, &bus), TAG, "I2C bus");
    const i2c_device_config_t control_config = {
        .device_address = CONTROL_ADDRESS,
        .scl_speed_hz = 400000,
    };
    ESP_RETURN_ON_ERROR(i2c_master_bus_add_device(bus, &control_config, &control_chip), TAG, "panel control");
    ESP_RETURN_ON_ERROR(write_control(REGISTER_MODE, 0xff), TAG, "panel control mode");
    ESP_RETURN_ON_ERROR(write_control(REGISTER_OUTPUT, 0xff & ~BACKLIGHT), TAG, "backlight off");

    const esp_lv_adapter_tear_avoid_mode_t tear_mode = ESP_LV_ADAPTER_TEAR_AVOID_MODE_DOUBLE_DIRECT;
    const esp_lv_adapter_rotation_t rotation =
        upside_down ? ESP_LV_ADAPTER_ROTATE_180 : ESP_LV_ADAPTER_ROTATE_0;
    const esp_lcd_rgb_panel_config_t panel_config = {
        .clk_src = LCD_CLK_SRC_DEFAULT,
        .timings = {
            // Vendor timing: the 45-line sync gives DMA recovery its VBlank window.
            .pclk_hz = 12000000, // Cold caches get refill margin until first content is ready.
            .h_res = SCREEN_WIDTH,
            .v_res = SCREEN_HEIGHT,
            .hsync_pulse_width = 162,
            .hsync_back_porch = 152,
            .hsync_front_porch = 48,
            .vsync_pulse_width = 45,
            .vsync_back_porch = 13,
            .vsync_front_porch = 3,
            .flags.pclk_active_neg = true,
        },
        .data_width = 16,
        .bits_per_pixel = 16,
        .num_fbs = esp_lv_adapter_get_required_frame_buffer_count(tear_mode, rotation),
        .bounce_buffer_size_px = SCREEN_WIDTH * 20,
        .dma_burst_size = 64,
        .hsync_gpio_num = GPIO_NUM_46,
        .vsync_gpio_num = GPIO_NUM_3,
        .de_gpio_num = GPIO_NUM_5,
        .pclk_gpio_num = GPIO_NUM_7,
        .disp_gpio_num = GPIO_NUM_NC,
        .data_gpio_nums = {14, 38, 18, 17, 10, 39, 0, 45, 48, 47, 21, 1, 2, 42, 41, 40},
        .flags.fb_in_psram = true,
    };
    esp_lcd_panel_handle_t panel;
    ESP_RETURN_ON_ERROR(esp_lcd_new_rgb_panel(&panel_config, &panel), TAG, "RGB panel");
    ESP_RETURN_ON_ERROR(esp_lcd_panel_init(panel), TAG, "initialize RGB panel");

    esp_lcd_touch_handle_t touch;
    ESP_RETURN_ON_ERROR(prepare_touch(bus, &touch, upside_down), TAG, "initialize touch");
    esp_lv_adapter_config_t adapter = ESP_LV_ADAPTER_DEFAULT_CONFIG();
    adapter.task_stack_size = 12 * 1024;
    adapter.task_core_id = 1;
    adapter.task_max_delay_ms = 1;
    ESP_RETURN_ON_ERROR(esp_lv_adapter_init(&adapter), TAG, "display task");
    esp_lv_adapter_display_config_t display_config = ESP_LV_ADAPTER_DISPLAY_RGB_DEFAULT_CONFIG(
        panel, NULL, SCREEN_WIDTH, SCREEN_HEIGHT, rotation);
    display_config.tear_avoid_mode = tear_mode;
    display_config.profile.use_psram = true;
    lv_display_t *display = esp_lv_adapter_register_display(&display_config);
    ESP_RETURN_ON_FALSE(display, ESP_FAIL, TAG, "register RGB display");
    display_handle = display;
    panel_handle = panel;
    lv_display_add_event_cb(display, remember_scanout, LV_EVENT_FLUSH_FINISH, NULL);
    esp_lv_adapter_touch_config_t touch_config = ESP_LV_ADAPTER_TOUCH_DEFAULT_CONFIG(display, touch);
    lv_indev_t *input = esp_lv_adapter_register_touch(&touch_config);
    ESP_RETURN_ON_FALSE(input, ESP_FAIL, TAG, "register touch");
    lv_indev_add_event_cb(input, note_touch, LV_EVENT_PRESSED, NULL);
    return esp_lv_adapter_start();
}

typedef struct {
    bool upside_down;
    TaskHandle_t caller;
    esp_err_t result;
} board_start_t;

static void board_start_worker(void *argument)
{
    board_start_t *start = argument;
    start->result = start_board_on_render_core(start->upside_down);
    xTaskNotifyGive(start->caller);
    vTaskDeleteWithCaps(NULL);
}

esp_err_t display_board_start(bool upside_down)
{
    // Allocate the RGB ISR on the render core without moving Wi-Fi initialization.
    board_start_t start = {.upside_down = upside_down, .caller = xTaskGetCurrentTaskHandle()};
    if (xTaskCreatePinnedToCoreWithCaps(board_start_worker, "panel_init", 12288, &start,
            3, NULL, 1, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT) != pdPASS) return ESP_ERR_NO_MEM;
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    return start.result;
}

esp_err_t display_board_enable_backlight(void)
{
    // The 7B controller's backlight duty is inverted. 0 means full brightness.
    ESP_RETURN_ON_ERROR(write_control(REGISTER_PWM, 0), TAG, "backlight duty");
    return write_control(REGISTER_OUTPUT, 0xff);
}

static void recover_display(void *context)
{
    enum { CHECK_MS = 5000, RESTART_AFTER = 2, RESET_AFTER = 5 };
    unsigned previous = atomic_load_explicit(&flush_count, memory_order_relaxed);
    unsigned missed_checks = 0;
    unsigned control_errors = 0;
    unsigned reported_underruns = 0;
    bool backlight_verified = false;
    bool rendered_since_boot = previous != 0;
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(CHECK_MS));
        display_scanout_stats_t stats;
        display_board_scanout_stats(&stats);
        if (stats.underruns != reported_underruns) {
            ESP_LOGW(TAG, "RGB refill missed: count=%u first_ms=%u EOF=%u/%u",
                (unsigned)stats.underruns, (unsigned)stats.first_underrun_ms,
                (unsigned)stats.last_eof, (unsigned)stats.expected_eof);
            reported_underruns = stats.underruns;
        }
        if (atomic_exchange(&resync_requested, false)) {
            const esp_err_t result = esp_lcd_rgb_panel_restart(panel_handle);
            ESP_LOGW(TAG, "Requested scanout resynchronization: %s", esp_err_to_name(result));
        }
        // Avoid changing the controller while the backlight is already correct.
        const esp_err_t light = verify_backlight();
        if (light != ESP_OK) {
            ++control_errors;
            ESP_LOGW(TAG, "Panel control failed (%u consecutive): %s",
                     control_errors, esp_err_to_name(light));
        } else {
            if (!backlight_verified) ESP_LOGI(TAG, "Backlight registers verified at full brightness");
            backlight_verified = true;
            control_errors = 0;
        }

        const unsigned rendered = atomic_load_explicit(&flush_count, memory_order_relaxed);
        if (rendered != previous) {
            rendered_since_boot = true;
            missed_checks = 0;
        } else {
            ++missed_checks;
        }
        previous = rendered;

        if (missed_checks == RESTART_AFTER) {
            const esp_err_t result = esp_lcd_rgb_panel_restart(panel_handle);
            ESP_LOGW(TAG, "Display probe did not flush. Requested RGB restart: %s",
                     esp_err_to_name(result));
        }
        if (missed_checks || control_errors == 1) {
            const esp_err_t lock = esp_lv_adapter_lock(80);
            if (lock == ESP_OK) {
                lv_obj_t *screen = lv_display_get_screen_active(display_handle);
                if (missed_checks == RESTART_AFTER) {
                    lv_obj_invalidate(screen);
                } else {
                    const lv_area_t probe = {.x1 = 0, .y1 = 0, .x2 = 7, .y2 = 7};
                    lv_obj_invalidate_area(screen, &probe);
                }
                esp_lv_adapter_unlock();
            }
        }
        // RGB restart needs VSYNC to run. Recover automatically if the
        // panel or render task still cannot complete a flush after retries.
        // Allow a minute after boot to limit resets during a persistent fault.
        if (rendered_since_boot && esp_timer_get_time() >= 60000000 &&
                (missed_checks >= RESET_AFTER || control_errors >= RESET_AFTER)) {
            ESP_LOGE(TAG, "Display recovery exhausted: missed flushes=%u, panel control errors=%u. Rebooting.",
                     missed_checks, control_errors);
            display_board_reboot("Display watchdog: no completed screen flush after recovery attempts");
        }
    }
}

void display_board_start_recovery(void)
{
    if (xTaskCreateWithCaps(recover_display, "paf_panel", 3072, NULL, 2, NULL,
            MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT) != pdPASS) {
        ESP_LOGW(TAG, "Could not start display recovery task");
    }
}
