// A visual HDR comparison using the same renderer as AcidWarp2030.
#include "render.hpp"
#include "hdr_visual.hpp"
#include "options.hpp"
#include <map>
#include <iterator>
#include <stdexcept>

namespace {
struct Display {
    HMONITOR monitor{};
    RECT area{};
    float peak{};
};

Display findTv() {
    ComPtr<IDXGIFactory2> factory;
    check(CreateDXGIFactory1(IID_PPV_ARGS(&factory)), "DXGI factory");
    Display best{};
    for (UINT i = 0; ; ++i) {
        ComPtr<IDXGIAdapter1> adapter;
        if (factory->EnumAdapters1(i, &adapter) == DXGI_ERROR_NOT_FOUND)
            break;
        if (!adapter)
            continue;
        for (UINT j = 0; ; ++j) {
            ComPtr<IDXGIOutput> base;
            if (adapter->EnumOutputs(j, &base) == DXGI_ERROR_NOT_FOUND)
                break;
            ComPtr<IDXGIOutput6> output;
            DXGI_OUTPUT_DESC1 descriptor{};
            if (!base || FAILED(base.As(&output)) || FAILED(output->GetDesc1(&descriptor)))
                continue;
            if (!descriptor.AttachedToDesktop ||
                descriptor.ColorSpace != DXGI_COLOR_SPACE_RGB_FULL_G2084_NONE_P2020)
                continue;
            if (!best.monitor || descriptor.MaxLuminance > best.peak)
                best = {descriptor.Monitor, descriptor.DesktopCoordinates, descriptor.MaxLuminance};
        }
    }
    if (best.monitor) return best;
    throw std::runtime_error("Enable Windows HDR on the TV, then reopen the comparison.");
}

struct Test {
    bool startRequested = false, gradient = false;
    bool sideBySide = false, layoutChanged = false;
    bool showKeys = false, finishRequested = false, finishing = false;
    std::vector<int> patternChanges, paletteChanges;
    int savedNits = 1500, chosenNits = 1500;
    std::array<bool, 3> visible{true, true, true};
    int selected = 0;
    float reportedPeak = 0;
};

constexpr wchar_t windowClass[] = L"AcidWarp2030.HdrVisualTest";
constexpr wchar_t waitingTitle[] = L"AcidWarp HDR visual test - waiting for Space";

void textLine(HDC dc, const std::wstring &text, RECT rect, COLORREF color, int height, int weight) {
    HFONT font = CreateFontW(-height, 0, 0, 0, weight, FALSE, FALSE, FALSE,
                             DEFAULT_CHARSET, OUT_DEFAULT_PRECIS, CLIP_DEFAULT_PRECIS,
                             CLEARTYPE_QUALITY, DEFAULT_PITCH, L"Segoe UI");
    auto old = SelectObject(dc, font);
    SetTextColor(dc, color);
    DrawTextW(dc, text.c_str(), -1, &rect, DT_CENTER | DT_VCENTER | DT_SINGLELINE | DT_NOPREFIX);
    SelectObject(dc, old);
    DeleteObject(font);
}

Bytes comparisonKeys() {
    constexpr int width = 1120, height = 900;
    HDC dc = CreateCompatibleDC(nullptr);
    BITMAPINFO description{};
    description.bmiHeader = {sizeof(BITMAPINFOHEADER), width, -height, 1, 32, BI_RGB};
    void *pixels = nullptr;
    HBITMAP bitmap = CreateDIBSection(dc, &description, DIB_RGB_COLORS, &pixels, nullptr, 0);
    if (!bitmap || !pixels) {
        if (bitmap) DeleteObject(bitmap);
        DeleteDC(dc);
        throw std::runtime_error("Could not create the HDR comparison key summary");
    }
    auto old = SelectObject(dc, bitmap);
    RECT area{0, 0, width, height};
    FillRect(dc, &area, static_cast<HBRUSH>(GetStockObject(BLACK_BRUSH)));
    SetBkMode(dc, TRANSPARENT);
    const wchar_t *lines[] = {
        L"HDR COMPARISON KEYS", L"",
        L"P   Next pattern    Shift+P / Backspace   Previous",
        L"C / Shift+C   Next / previous frozen palette",
        L"S   Single view / all three nits targets",
        L"1 / 2 / 3   600 / 1500 / 3000 nits",
        L"Single view selects a target",
        L"Columns toggle sections and stretch to fill",
        L"G   Pattern / grayscale ramp",
        L"Space   Show / hide these keys",
        L"Q / Esc   Finish and choose a saved nits default",
        L"", L"The last visible section stays enabled"
    };
    int top = 60;
    for (const auto line : lines) {
        textLine(dc, line, {20, top, width - 20, top + 48}, RGB(255,255,255), 30, FW_SEMIBOLD);
        top += 60;
    }
    GdiFlush();
    Bytes mask(size_t(width) * height);
    for (size_t i = 0; i < mask.size(); ++i)
        mask[i] = static_cast<BYTE*>(pixels)[i * 4 + 1];
    SelectObject(dc, old);
    DeleteObject(bitmap);
    DeleteDC(dc);
    return mask;
}

void paintFinish(HWND window, const Test &test) {
    PAINTSTRUCT paint{};
    HDC dc = BeginPaint(window, &paint);
    RECT rect{};
    GetClientRect(window, &rect);
    FillRect(dc, &rect, static_cast<HBRUSH>(GetStockObject(BLACK_BRUSH)));
    SetBkMode(dc, TRANSPARENT);
    textLine(dc, L"Choose your HDR nits default", {0, 20, rect.right, 77},
             RGB(239,248,255), 36, FW_BOLD);
    textLine(dc, L"Current saved default  " + std::to_wstring(test.savedNits) + L" nits",
             {0, 82, rect.right, 122}, RGB(157,199,221), 24, FW_NORMAL);
    textLine(dc, L"1   600 nits       2   1500 nits       3   3000 nits",
             {0, 140, rect.right, 182}, RGB(235,241,250), 27, FW_SEMIBOLD);
    textLine(dc, L"Selected  " + std::to_wstring(test.chosenNits) + L" nits",
             {0, 191, rect.right, 240}, RGB(117,247,216), 32, FW_BOLD);
    textLine(dc, L"Enter   Save for future launches", {0, 250, rect.right, 291},
             RGB(235,241,250), 24, FW_NORMAL);
    textLine(dc, L"Esc / Q   Keep current default and close", {0, 300, rect.right, 338},
             RGB(157,199,221), 23, FW_NORMAL);
    EndPaint(window, &paint);
}

void paintPrompt(HWND window, float peak) {
    PAINTSTRUCT paint{};
    HDC dc = BeginPaint(window, &paint);
    RECT rect{};
    GetClientRect(window, &rect);
    HBRUSH panel = CreateSolidBrush(RGB(15, 21, 32));
    FillRect(dc, &rect, panel);
    DeleteObject(panel);
    SetBkMode(dc, TRANSPARENT);
    textLine(dc, L"HDR visual comparison", {0, 22, rect.right, 75}, RGB(239, 248, 255), 40, FW_BOLD);
    std::wstring output = L"HDR display  |  Windows HDR is on";
    if (peak > 0)
        output += L"  |  Reported peak " + std::to_wstring(int(std::lround(peak))) + L" nits";
    textLine(dc, output, {0, 82, rect.right, 119}, RGB(157, 199, 221), 23, FW_NORMAL);
    textLine(dc, L"Press Space to begin fullscreen", {0, 135, rect.right, 191}, RGB(117, 247, 216), 34, FW_BOLD);
    textLine(dc, L"1 / 2 / 3   Select 600 / 1500 / 3000 nits", {0, 205, rect.right, 243},
             RGB(235, 241, 250), 27, FW_SEMIBOLD);
    textLine(dc, L"S   Single view / all three nits targets side by side", {0, 246, rect.right, 285},
             RGB(117, 247, 216), 26, FW_SEMIBOLD);
    textLine(dc, L"P  Next pattern    Shift+P / Backspace  Previous    C / Shift+C  Palettes",
             {0, 292, rect.right, 327}, RGB(157, 199, 221), 21, FW_NORMAL);
    textLine(dc, L"Space  Keys    G  Ramp    Q / Esc  Finish",
             {0, 332, rect.right, 367}, RGB(157, 199, 221), 23, FW_NORMAL);
    textLine(dc, L"In columns, 1 / 2 / 3 toggle sections. Visible sections fill the screen.",
             {0, 373, rect.right, 408}, RGB(202, 216, 230), 20, FW_NORMAL);
    EndPaint(window, &paint);
}

LRESULT CALLBACK procedure(HWND window, UINT message, WPARAM key, LPARAM info) {
    if (message == WM_NCCREATE) {
        auto create = reinterpret_cast<const CREATESTRUCTW*>(info);
        SetWindowLongPtrW(window, GWLP_USERDATA, reinterpret_cast<LONG_PTR>(create->lpCreateParams));
    }
    auto test = reinterpret_cast<Test*>(GetWindowLongPtrW(window, GWLP_USERDATA));

    if (test && message == WM_DESTROY) {
        PostQuitMessage(0);
        return 0;
    }
    if (test && message == WM_PAINT) {
        if (test->finishing) {
            paintFinish(window, *test);
        } else if (!test->startRequested) {
            paintPrompt(window, test->reportedPeak);
        } else {
            PAINTSTRUCT paint{};
            BeginPaint(window, &paint);
            EndPaint(window, &paint);
        }
        return 0;
    }
    if (test && message == WM_CLOSE && test->startRequested && !test->finishing) {
        test->finishRequested = true;
        return 0;
    }
    if (test && message == WM_KEYDOWN && !(info & (1LL << 30))) {
        if (test->finishing) {
            int choice = -1;
            if (key >= '1' && key <= '3') choice = int(key - '1');
            if (key >= VK_NUMPAD1 && key <= VK_NUMPAD3) choice = int(key - VK_NUMPAD1);
            if (choice >= 0) {
                const int values[] = {600, 1500, 3000};
                test->chosenNits = values[choice];
                SetWindowTextW(window, (L"AcidWarp HDR comparison - selected " +
                               std::to_wstring(test->chosenNits) + L" nits").c_str());
                InvalidateRect(window, nullptr, TRUE);
            } else if (key == VK_RETURN) {
                try {
                    Options options;
                    options.update({{"Display", "PeakNits", std::to_string(test->chosenNits)}});
                    DestroyWindow(window);
                } catch (const std::exception &error) {
                    MessageBoxA(window, error.what(), "Could not save nits default", MB_OK | MB_ICONERROR);
                }
            } else if (key == VK_ESCAPE || key == 'Q') {
                DestroyWindow(window);
            }
            return 0;
        }
        if (key == VK_ESCAPE || key == 'Q') {
            if (test->startRequested) test->finishRequested = true;
            else DestroyWindow(window);
            return 0;
        }
        if (!test->startRequested) {
            if (key == VK_SPACE)
                test->startRequested = true;
            return 0;
        }
        if (key == VK_SPACE) {
            test->showKeys = !test->showKeys;
        } else if (key == 'P' || key == VK_BACK) {
            const bool previous = key == VK_BACK || (GetKeyState(VK_SHIFT) & 0x8000);
            test->patternChanges.push_back(previous ? -1 : 1);
            test->gradient = false;
        } else if (key == 'C') {
            test->paletteChanges.push_back((GetKeyState(VK_SHIFT) & 0x8000) ? -1 : 1);
            test->gradient = false;
        } else if (key == 'G') {
            test->gradient = !test->gradient;
        } else if (key == 'S') {
            test->sideBySide = !test->sideBySide;
            if (test->sideBySide) test->visible.fill(true);
            test->layoutChanged = true;
        } else {
            int index = -1;
            if (key >= '1' && key <= '3') index = int(key - '1');
            if (key >= VK_NUMPAD1 && key <= VK_NUMPAD3) index = int(key - VK_NUMPAD1);
            if (index < 0) return 0;
            if (test->sideBySide) {
                const auto count = std::count(test->visible.begin(), test->visible.end(), true);
                if (!test->visible[index] || count > 1)
                    test->visible[index] = !test->visible[index];
            } else {
                test->selected = index;
            }
            test->layoutChanged = true;
        }
        return 0;
    }
    return DefWindowProcW(window, message, key, info);
}

int run(HINSTANCE instance) {
    SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
    const auto display = findTv();
    Test test;
    test.reportedPeak = display.peak;
    Options settings;
    test.savedNits = int(settings.number("Display", "PeakNits", 1500, 80, 10000));
    test.chosenNits = test.savedNits;

    WNDCLASSW wc{};
    wc.lpfnWndProc = procedure;
    wc.hInstance = instance;
    wc.hCursor = LoadCursorW(nullptr, IDC_ARROW);
    wc.hbrBackground = static_cast<HBRUSH>(GetStockObject(BLACK_BRUSH));
    wc.lpszClassName = windowClass;
    if (!RegisterClassW(&wc))
        throw std::runtime_error("Could not register the HDR test window.");

    constexpr LONG width = 900, height = 460;
    const auto &area = display.area;
    HWND window = CreateWindowExW(WS_EX_TOPMOST, windowClass, waitingTitle,
                                  WS_OVERLAPPED | WS_CAPTION | WS_SYSMENU,
                                  (area.left + area.right - width) / 2,
                                  (area.top + area.bottom - height) / 2,
                                  width, height, nullptr, nullptr, instance, &test);
    if (!window)
        throw std::runtime_error("Could not open the HDR test window.");
    ShowWindow(window, SW_SHOW);
    UpdateWindow(window);
    SetForegroundWindow(window);

    MSG message{};
    while (!test.startRequested) {
        if (GetMessageW(&message, nullptr, 0, 0) <= 0)
            return 0;
        TranslateMessage(&message);
        DispatchMessageW(&message);
    }

    SetWindowLongPtrW(window, GWL_STYLE, WS_POPUP | WS_VISIBLE);
    SetWindowPos(window, HWND_TOPMOST, area.left, area.top,
                 area.right - area.left, area.bottom - area.top, SWP_FRAMECHANGED | SWP_SHOWWINDOW);
    std::array<std::unique_ptr<Render>, 3> renderers;
    std::array<HWND, 3> panels{};
    auto rebuild = [&]() {
        for (int i = 0; i < 3; ++i) {
            renderers[i].reset();
            if (panels[i]) DestroyWindow(panels[i]);
            panels[i] = nullptr;
        }
        const int width = area.right - area.left;
        const int height = area.bottom - area.top;
        const int count = test.sideBySide ? int(std::count(test.visible.begin(), test.visible.end(), true)) : 1;
        int column = 0;
        for (int i = 0; i < 3; ++i) {
            const bool visible = test.sideBySide ? test.visible[i] : i == test.selected;
            if (!visible) continue;
            const int left = width * column / count;
            const int right = width * (column + 1) / count;
            ++column;
            panels[i] = CreateWindowExW(0, windowClass, L"", WS_CHILD | WS_VISIBLE,
                left, 0, right - left, height, window, nullptr, instance, nullptr);
            if (!panels[i]) throw std::runtime_error("Could not create comparison panel.");
            renderers[i] = std::make_unique<Render>(panels[i], display.monitor, 4, true);
            if (!renderers[i]->hdr) throw std::runtime_error("HDR is unavailable on the display.");
        }
        InvalidateRect(window, nullptr, TRUE);
        SetFocus(window);
        test.layoutChanged = false;
    };
    rebuild();

    Scene scene(false);
    scene.setDecade(4);
    scene.messageUntil = 0;
    scene.paused = true;
    scene.pattern = 12;
    scene.seed = 2030;
    ++scene.generation;
    srand(scene.seed);
    generate_image(scene.pattern, scene.classic.data(), 160, 100, 320, 200, 256, 320);
    // Select the unchanged RGBW palette and never advance its clock.
    scene.paletteState.paletteTypeNum = 7;
    scene.cyclePalette(1);
    // The image is still. Render often enough to respond promptly without a 120 fps load.
    scene.fpsCap = 30;
    const Bytes keys = comparisonKeys();
    std::vector<int> patternHistory;

    for (;;) {
        while (PeekMessageW(&message, nullptr, 0, 0, PM_REMOVE)) {
            if (message.message == WM_QUIT)
                return 0;
            TranslateMessage(&message);
            DispatchMessageW(&message);
        }
        if (test.finishRequested) {
            test.finishing = true;
            for (int i = 0; i < 3; ++i) {
                renderers[i].reset();
                if (panels[i]) DestroyWindow(panels[i]);
                panels[i] = nullptr;
            }
            SetWindowLongPtrW(window, GWL_STYLE, WS_OVERLAPPED | WS_CAPTION | WS_SYSMENU | WS_VISIBLE);
            SetWindowTextW(window, L"AcidWarp HDR comparison - choose nits default");
            SetWindowPos(window, HWND_TOPMOST, (area.left + area.right - width) / 2,
                         (area.top + area.bottom - height) / 2, width, height,
                         SWP_FRAMECHANGED | SWP_SHOWWINDOW);
            InvalidateRect(window, nullptr, TRUE);
            while (GetMessageW(&message, nullptr, 0, 0) > 0) {
                TranslateMessage(&message);
                DispatchMessageW(&message);
            }
            return 0;
        }
        bool patternChanged = false;
        for (int direction : test.patternChanges) {
            if (direction > 0) {
                patternHistory.push_back(scene.pattern);
                scene.pattern = (scene.pattern + 1) % 40;
            } else {
                if (patternHistory.empty()) continue;
                scene.pattern = patternHistory.back();
                patternHistory.pop_back();
            }
            patternChanged = true;
        }
        test.patternChanges.clear();
        if (patternChanged) {
            ++scene.generation;
            srand(scene.seed);
            std::fill(scene.classic.begin(), scene.classic.end(), 0);
            generate_image(scene.pattern, scene.classic.data(), 160, 100, 320, 200, 256, 320);
        }
        for (int direction : test.paletteChanges)
            scene.cyclePalette(direction);
        test.paletteChanges.clear();
        if (test.layoutChanged) rebuild();
        // Prepare each new field for all visible views before presenting it.
        std::map<std::pair<int,int>, Render::Field> fields;
        for (auto &renderer : renderers) {
            if (!renderer || renderer->modernGen == scene.generation) continue;
            const auto size = std::make_pair(renderer->width, renderer->height);
            auto found = fields.find(size);
            if (found == fields.end()) {
                Render::Field field{size.first, size.second, Bytes(size_t(size.first) * size.second),
                                    std::vector<float>(size_t(size.first) * size.second)};
                srand(scene.seed);
                generate_image_continuous_view(scene.pattern, field.indices.data(), field.width,
                                               field.height, field.phases.data(), .5, .5, 1);
                found = fields.emplace(size, std::move(field)).first;
            }
            const auto &field = found->second;
            renderer->modern = renderer->texture(field.width, field.height, field.indices);
            renderer->continuous = renderer->phaseTexture(field.width, field.height, field.phases);
            renderer->modernGen = scene.generation;
            renderer->modernDecade = scene.decade;
            renderer->fieldWidth = field.width;
            renderer->fieldHeight = field.height;
            renderer->helpText = renderer->texture(1120, 900, keys);
        }
        SetWindowTextW(window, (L"AcidWarp HDR comparison - pattern " +
                        std::to_wstring(scene.pattern + 1) + L" - palette " +
                        std::to_wstring(scene.paletteState.paletteTypeNum + 1) + (test.showKeys ? L" - keys" : L"")).c_str());
        const double now = seconds();
        const int targets[] = {600, 1500, 3000};
        scene.gradientTest = test.gradient;
        scene.helpVisible = test.showKeys;
        for (int i = 0; i < 3; ++i) {
            if (!renderers[i]) continue;
            scene.nits = targets[i];
            scene.feedback = std::to_wstring(targets[i]) + L" nits | Pattern " + std::to_wstring(scene.pattern + 1) +
                             L" | Palette " + std::to_wstring(scene.paletteState.paletteTypeNum + 1) +
                             (test.sideBySide ? L" | S: single view" : L" | S: 3 columns");
            scene.feedbackUntil = now + 3600;
            renderers[i]->frame(scene, now);
        }
        MsgWaitForMultipleObjects(0, nullptr, FALSE, 10, QS_ALLINPUT);
    }
}
}

int runHdrVisualTest() {
    HINSTANCE instance = GetModuleHandleW(nullptr);
    try {
        return run(instance);
    } catch (const std::exception &error) {
        MessageBoxA(nullptr, error.what(), "AcidWarp HDR visual test", MB_OK | MB_ICONERROR);
        return 1;
    }
}
