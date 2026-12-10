#include "board.h"

#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "esp_check.h"
#include "esp_lcd_panel_ops.h"
#include "esp_lcd_panel_rgb.h"
#include "esp_lcd_touch_gt911.h"
#include "esp_lv_adapter.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

// Pin assignments and 7B timing are documented in THIRD-PARTY-NOTICES.md.
static const char *TAG = "waveshare_7b";
static const gpio_num_t touch_interrupt = GPIO_NUM_4;
static i2c_master_dev_handle_t control_chip;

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
    return i2c_master_transmit(control_chip, command, sizeof(command), 100);
}

static esp_err_t prepare_touch(i2c_master_bus_handle_t bus, esp_lcd_touch_handle_t *touch)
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
    };
    return esp_lcd_touch_new_i2c_gt911(io, &config, touch);
}

esp_err_t display_board_start(void)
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
    const esp_lv_adapter_rotation_t rotation = ESP_LV_ADAPTER_ROTATE_0;
    const esp_lcd_rgb_panel_config_t panel_config = {
        .clk_src = LCD_CLK_SRC_DEFAULT,
        .timings = {
            .pclk_hz = 30000000,
            .h_res = SCREEN_WIDTH,
            .v_res = SCREEN_HEIGHT,
            .hsync_pulse_width = 162,
            .hsync_back_porch = 152,
            .hsync_front_porch = 48,
            .vsync_pulse_width = 10,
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
    ESP_RETURN_ON_ERROR(prepare_touch(bus, &touch), TAG, "initialize touch");
    esp_lv_adapter_config_t adapter = ESP_LV_ADAPTER_DEFAULT_CONFIG();
    adapter.task_stack_size = 12 * 1024;
    adapter.task_core_id = 1;
    ESP_RETURN_ON_ERROR(esp_lv_adapter_init(&adapter), TAG, "display task");
    esp_lv_adapter_display_config_t display_config = ESP_LV_ADAPTER_DISPLAY_RGB_DEFAULT_CONFIG(
        panel, NULL, SCREEN_WIDTH, SCREEN_HEIGHT, rotation);
    display_config.tear_avoid_mode = tear_mode;
    display_config.profile.use_psram = true;
    lv_display_t *display = esp_lv_adapter_register_display(&display_config);
    ESP_RETURN_ON_FALSE(display, ESP_FAIL, TAG, "register RGB display");
    esp_lv_adapter_touch_config_t touch_config = ESP_LV_ADAPTER_TOUCH_DEFAULT_CONFIG(display, touch);
    ESP_RETURN_ON_FALSE(esp_lv_adapter_register_touch(&touch_config), ESP_FAIL, TAG, "register touch");
    return esp_lv_adapter_start();
}

esp_err_t display_board_enable_backlight(void)
{
    // The 7B controller's backlight duty is inverted. 0 means full brightness.
    ESP_RETURN_ON_ERROR(write_control(REGISTER_PWM, 0), TAG, "backlight duty");
    return write_control(REGISTER_OUTPUT, 0xff);
}
