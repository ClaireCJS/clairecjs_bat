"""Apply the reviewed fleet firmware changes with verified replacement backups."""
from pathlib import Path
from datetime import datetime
import shutil
import hashlib

ROOT = Path(__file__).resolve().parents[1]
FW = ROOT / 'integrations/waveshare-7b'

def write(path, text):
    if path.exists():
        original = path.read_bytes()
        backup = path.with_name(path.name + datetime.now().strftime('.bak.%Y%m%d%H%M.replaced-by-chatgpt.bak'))
        n = 0
        while backup.exists():
            n += 1
            backup = path.with_name(path.name + datetime.now().strftime('.bak.%Y%m%d%H%M.replaced-by-chatgpt') + f' ({n}).bak')
        shutil.copy2(path, backup)
        assert hashlib.sha256(original).digest() == hashlib.sha256(backup.read_bytes()).digest()
    path.write_text(text, encoding='utf-8', newline='\n')

def replace(path, before, after):
    text = path.read_text(encoding='utf-8-sig')
    assert text.count(before) == 1, (path, before)
    write(path, text.replace(before, after))

if __name__ == '__main__':
    replace(FW/'main/swarm_update.c', 'static _Atomic(unsigned char *) requested_digest;',
            'static _Atomic(unsigned char *) requested_digest;\nstatic _Atomic uint32_t update_host;\nstatic _Atomic unsigned update_port;')
    replace(FW/'main/swarm_update.c', 'const uint32_t leader = swarm_remote_leader();',
            'const uint32_t requested_host = atomic_exchange(&update_host, 0);\n    const unsigned requested_port = atomic_exchange(&update_port, 0);\n    const uint32_t leader = requested_host ? requested_host : swarm_remote_leader();')
    replace(FW/'main/swarm_update.c', 'snprintf(url, sizeof(url), "http://%s:36661/firmware", ip);',
            'snprintf(url, sizeof(url), "http://%s:%u/firmware", ip, requested_port ? requested_port : 36661);')
    replace(FW/'main/swarm_update.c', 'void swarm_update_request(const char *digest)\n{',
            'bool swarm_update_from(const char *digest, uint32_t host, unsigned port)\n{')
    path = FW/'main/swarm_update.c'
    text = path.read_text()
    start = text.index('bool swarm_update_from(')
    end = text.index('\nvoid swarm_confirm_boot', start)
    section = text[start:end].replace('return;', 'return false;')
    section = section.replace('atomic_store(&requested_digest, expected);',
        'atomic_store(&update_host, host);\n    atomic_store(&update_port, port);\n    atomic_store(&requested_digest, expected);')
    section = section.replace('ESP_LOGI(TAG, "Peer update queued");', 'ESP_LOGI(TAG, "Peer update queued");\n    return true;')
    section += '\nvoid swarm_update_request(const char *digest)\n{\n    swarm_update_from(digest, 0, 0);\n}\n'
    write(path, text[:start] + section + text[end:])
    replace(FW/'main/swarm.h', 'void swarm_update_request(const char *digest);',
        'void swarm_update_request(const char *digest);\nbool swarm_update_from(const char *digest, uint32_t host, unsigned port);')
    replace(FW/'main/swarm.c', '#include "esp_mac.h"', '#include "esp_mac.h"\n#include "esp_app_desc.h"\n#include "esp_system.h"')
    management = '''
static void reboot_worker(void *unused)
{
    vTaskDelay(pdMS_TO_TICKS(700));
    esp_restart();
}

static esp_err_t device_info(httpd_req_t *request)
{
    char response[256], leader[INET_ADDRSTRLEN] = "";
    uint32_t address = swarm_remote_leader();
    if (address) inet_ntop(AF_INET, &address, leader, sizeof(leader));
    snprintf(response, sizeof(response),
        "{\\"id\\":\\"%012llx\\",\\"version\\":\\"%s\\",\\"leader\\":%s,\\"upstream\\":\\"%s\\",\\"uptime_ms\\":%llu}",
        (unsigned long long)self_id, esp_app_get_description()->version,
        swarm_is_leader() ? "true" : "false", leader,
        (unsigned long long)(esp_timer_get_time() / 1000));
    httpd_resp_set_type(request, "application/json");
    return httpd_resp_sendstr(request, response);
}

static esp_err_t device_control(httpd_req_t *request)
{
    struct sockaddr_in peer;
    socklen_t size = sizeof(peer);
    if (getpeername(httpd_req_to_sockfd(request), (struct sockaddr *)&peer, &size) ||
        peer.sin_family != AF_INET || peer.sin_addr.s_addr != group_id ||
        httpd_req_get_hdr_value_len(request, "Origin")) {
        return httpd_resp_send_err(request, HTTPD_403_FORBIDDEN, "Use the configured PAFPlayer fleet interface");
    }
    httpd_resp_set_type(request, "application/json");
    if (!strcmp(request->uri, "/manage/reboot")) {
        if (xTaskCreateWithCaps(reboot_worker, "fleet_reboot", 2048, NULL, 2, NULL,
                MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT) != pdPASS)
            return httpd_resp_send_err(request, HTTPD_500_INTERNAL_SERVER_ERROR, "Busy");
        return httpd_resp_sendstr(request, "{\\"accepted\\":true}");
    }
    if (strcmp(request->uri, "/manage/update") || request->content_len != 64)
        return httpd_resp_send_err(request, HTTPD_400_BAD_REQUEST, "Expected a release SHA-256 digest");
    char digest[65];
    unsigned received = 0;
    while (received < 64) {
        int count = httpd_req_recv(request, digest + received, 64 - received);
        if (count <= 0) return ESP_FAIL;
        received += count;
    }
    digest[64] = 0;
    if (!swarm_update_from(digest, group_id, 36662)) {
        httpd_resp_set_status(request, "409 Conflict");
        return httpd_resp_sendstr(request, "{\\"accepted\\":false,\\"error\\":\\"Invalid digest or update already running\\"}");
    }
    return httpd_resp_sendstr(request, "{\\"accepted\\":true}");
}

'''
    replace(FW/'main/swarm.c', 'esp_err_t swarm_start(uint32_t group)', management+'esp_err_t swarm_start(uint32_t group)')
    replace(FW/'main/swarm.c', 'config.max_open_sockets = 5;', 'config.max_open_sockets = 5;\n    config.max_uri_handlers = 10;')
    replace(FW/'main/swarm.c', '        if (result == ESP_OK && xTaskCreateWithCaps(election_worker,',
        '''        if (result == ESP_OK) {
            const httpd_uri_t info = {.uri = "/device", .method = HTTP_GET, .handler = device_info};
            result = httpd_register_uri_handler(server, &info);
        }
        if (result == ESP_OK) {
            const httpd_uri_t manage = {.uri = "/manage/*", .method = HTTP_POST, .handler = device_control};
            result = httpd_register_uri_handler(server, &manage);
        }
        if (result == ESP_OK && xTaskCreateWithCaps(election_worker,''')
    replace(FW/'CMakeLists.txt', 'set(PROJECT_VER "1.0.35")', 'set(PROJECT_VER "1.0.36")')
