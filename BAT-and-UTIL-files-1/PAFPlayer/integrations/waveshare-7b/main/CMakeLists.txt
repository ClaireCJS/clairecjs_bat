idf_component_register(SRCS "board.c" "main.c" "player.c" "player_clock.c" "song_cache.c" "lyric_layout.c" "text_shadow.c" "text_halo.c" "alpha_scale.c" "network.c" "album_art.c" "art_scale.c" "screen_capture.c" "swarm_election.c" "swarm.c" "swarm_update.c"
    INCLUDE_DIRS "."
    REQUIRES esp_driver_gpio esp_driver_i2c esp_event esp_http_client esp_lcd esp_netif
        esp_timer esp_wifi json lwip nvs_flash
    PRIV_REQUIRES esp_driver_uart espressif__esp_new_jpeg mbedtls esp_http_server app_update bootloader_support)
