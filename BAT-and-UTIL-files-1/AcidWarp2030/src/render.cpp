#include "render.hpp"
#include "shader.hpp"
#include <stdexcept>
void check(HRESULT hr, const char *what)
{
    if (FAILED(hr))
    {
        std::ostringstream s;
        s << what << " (0x" << std::hex << unsigned(hr) << ")";
        throw std::runtime_error(s.str());
    }
}
static Bytes textMask(const wchar_t *text, int w=400, int h=48, bool multiline=false)
{
    HDC dc = CreateCompatibleDC(nullptr);
    BITMAPINFO info{};
    info.bmiHeader = {sizeof(BITMAPINFOHEADER), w, -h, 1, 32, BI_RGB};
    void *pixels = nullptr;
    HBITMAP bitmap = CreateDIBSection(dc, &info, DIB_RGB_COLORS, &pixels, nullptr, 0);
    if (!bitmap || !pixels)
    {
        DeleteDC(dc);
        throw std::runtime_error("Could not create overlay bitmap");
    }
    auto old = SelectObject(dc, bitmap);
    HFONT font =
        CreateFontW(-26, 0, 0, 0, FW_SEMIBOLD, 0, 0, 0, DEFAULT_CHARSET, 0, 0, ANTIALIASED_QUALITY, 0, L"Segoe UI");
    auto oldFont = SelectObject(dc, font);
    RECT r{0, 0, w, h};
    FillRect(dc, &r, (HBRUSH)GetStockObject(BLACK_BRUSH));
    SetTextColor(dc, RGB(255, 255, 255));
    SetBkMode(dc, TRANSPARENT);
    DrawTextW(dc, text, -1, &r, multiline ? DT_CENTER | DT_TOP | DT_NOPREFIX : DT_CENTER | DT_VCENTER | DT_SINGLELINE);
    GdiFlush();
    Bytes b(w * h);
    for (size_t i = 0; i < b.size(); i++)
        b[i] = ((BYTE *)pixels)[4 * i + 1];
    SelectObject(dc, oldFont);
    SelectObject(dc, old);
    DeleteObject(font);
    DeleteObject(bitmap);
    DeleteDC(dc);
    return b;
}
static Bytes keyboardTable(){
    constexpr int w=1120,h=900;
    HDC dc=CreateCompatibleDC(nullptr);
    BITMAPINFO info{};info.bmiHeader={sizeof(BITMAPINFOHEADER),w,-h,1,32,BI_RGB};
    void *pixels=nullptr;HBITMAP bitmap=CreateDIBSection(dc,&info,DIB_RGB_COLORS,&pixels,nullptr,0);
    if(!bitmap||!pixels){DeleteDC(dc);throw std::runtime_error("Could not make keyboard overlay");}
    auto old=SelectObject(dc,bitmap);
    RECT area{0,0,w,h};FillRect(dc,&area,(HBRUSH)GetStockObject(BLACK_BRUSH));
    SetBkMode(dc,TRANSPARENT);SetTextColor(dc,RGB(255,255,255));
    HFONT face=CreateFontW(-25,0,0,0,FW_SEMIBOLD,0,0,0,DEFAULT_CHARSET,0,0,ANTIALIASED_QUALITY,0,L"Segoe UI");
    HFONT strong=CreateFontW(-30,0,0,0,FW_BOLD,0,0,0,DEFAULT_CHARSET,0,0,ANTIALIASED_QUALITY,0,L"Segoe UI");
    SelectObject(dc,strong);
    RECT title{18,14,w-18,52};DrawTextW(dc,L"ACIDWARP 2030  /  KEYBOARD", -1,&title,DT_CENTER|DT_VCENTER|DT_SINGLELINE|DT_NOPREFIX);
    struct Row{const wchar_t *key,*meaning;bool heading=false;};
    const Row rows[]={
        {L"PATTERNS AND PALETTES",L"",true},
        {L"Space / N",L"Fade to next pattern"},
        {L"Backspace",L"Previous pattern"},
        {L"C / P    Shift+C/P",L"Next / previous palette"},
        {L"K    Alt+C/P",L"Random / recall favorite palette"},
        {L"Ctrl+Alt+C/P",L"Save favorite palette"},
        {L"V",L"Vivid grayscale palettes (modern, experimental)"},
        {L"Right / Left",L"Faster / slower palette cycling"},
        {L"= / NumPad 5 / modified F1",L"Reset palette speed"},
        {L"Up / Down",L"Longer / shorter pattern hold"},
        {L"L / Scroll Lock    Pause",L"Hold pattern / pause animation"},
        {L"COLOR AND PRESET",L"",true},
        {L"O    Alt+O",L"First/last decade / next decade"},
        {L"NumPad +    Ctrl+T",L"Enhanced color / output precision"},
        {L"Ctrl+Alt+T",L"Original left / enhanced right; drag divider"},
        {L"Alt+N    Ctrl+Alt+N",L"Nits targets; monitor max shown"},
        {L"F4    F5",L"Display details / measured FPS"},
        {L"[ / ]",L"Lower / raise frame cap by 10 FPS"},
        {L"WINDOWS AND GEOMETRY",L"",true},
        {L"Alt+Enter    Alt+D",L"Fullscreen / desktop wallpaper"},
        {L"Ctrl+Alt+S",L"Multi-monitor layout menu"},
        {L"Ctrl+Alt+Arrows",L"Move warp center (keypad works)"},
        {L"Ctrl+Alt+Plus / Minus",L"Grow / shrink warp"},
        {L"Ctrl+Alt+Home / NumPad 5",L"Restore center and size"},
        {L"? / F1    Right-click",L"Help / categorized menu"},
        {L"Esc    Q",L"Leave fullscreen / quit"}
    };
    SelectObject(dc,face);
    int y=59;
    for(const auto &row:rows){
        if(row.heading){
            y+=5;
            SelectObject(dc,strong);
            RECT heading{32,y,w-32,y+29};DrawTextW(dc,row.key,-1,&heading,DT_CENTER|DT_VCENTER|DT_SINGLELINE|DT_NOPREFIX);
            SelectObject(dc,face);y+=34;
        }else{
            RECT key{25,y,510,y+29},meaning{535,y,w-20,y+29};
            DrawTextW(dc,row.key,-1,&key,DT_RIGHT|DT_VCENTER|DT_SINGLELINE|DT_NOPREFIX);
            DrawTextW(dc,row.meaning,-1,&meaning,DT_LEFT|DT_VCENTER|DT_SINGLELINE|DT_NOPREFIX);
            y+=30;
        }
    }
    GdiFlush();
    Bytes result(size_t(w)*h);
    for(size_t i=0;i<result.size();i++)result[i]=((BYTE*)pixels)[4*i+1];
    SelectObject(dc,old);DeleteObject(face);DeleteObject(strong);DeleteObject(bitmap);DeleteDC(dc);
    return result;
}
ComPtr<ID3D11ShaderResourceView> Render::texture(int w, int h, const Bytes &bytes)
{
    D3D11_TEXTURE2D_DESC d{};
    d.Width = w;
    d.Height = h;
    d.MipLevels = d.ArraySize = d.SampleDesc.Count = 1;
    d.Format = DXGI_FORMAT_R8_UNORM;
    d.Usage = D3D11_USAGE_IMMUTABLE;
    d.BindFlags = D3D11_BIND_SHADER_RESOURCE;
    D3D11_SUBRESOURCE_DATA data{bytes.data(), UINT(w), 0};
    ComPtr<ID3D11Texture2D> t;
    check(device->CreateTexture2D(&d, &data, &t), "Index texture");
    ComPtr<ID3D11ShaderResourceView> srv;
    check(device->CreateShaderResourceView(t.Get(), nullptr, &srv), "Index texture view");
    return srv;
}
ComPtr<ID3D11ShaderResourceView> Render::phaseTexture(int w,int h,const std::vector<float> &values)
{
    D3D11_TEXTURE2D_DESC d{};
    d.Width=w;d.Height=h;d.MipLevels=d.ArraySize=d.SampleDesc.Count=1;
    d.Format=DXGI_FORMAT_R32_FLOAT;d.Usage=D3D11_USAGE_IMMUTABLE;d.BindFlags=D3D11_BIND_SHADER_RESOURCE;
    D3D11_SUBRESOURCE_DATA data{values.data(),UINT(w*sizeof(float)),0};
    ComPtr<ID3D11Texture2D> t;
    check(device->CreateTexture2D(&d,&data,&t),"Continuous phase field");
    ComPtr<ID3D11ShaderResourceView> view;
    check(device->CreateShaderResourceView(t.Get(),nullptr,&view),"Continuous phase view");
    return view;
}
bool Render::capabilitiesChanged() const
{
    if(MonitorFromWindow(window,MONITOR_DEFAULTTONEAREST)!=MonitorFromWindow(window,MONITOR_DEFAULTTONULL)) return true;
    ComPtr<IDXGIOutput> output;
    if(FAILED(swap->GetContainingOutput(&output))) return false;
    ComPtr<IDXGIOutput6> output6;DXGI_OUTPUT_DESC1 d{};
    if(FAILED(output.As(&output6)) || FAILED(output6->GetDesc1(&d))) return false;
    return monitor!=d.DeviceName || d.ColorSpace!=outputColorSpace || std::abs(d.MaxLuminance-reportedPeak)>.5f;
}
struct Uniforms
{
    Color palette[256];
    Color linearPalette[256];
    float view[4], options[4], light[4], colorSettings[4], comparison[4], canvas[4], warp[4], fadeState[4], toneMap[4];
};
Render::Render(HWND win, HMONITOR mon, int decade, bool tenBit) : window(win)
{
    MONITORINFOEXW mi{};
    mi.cbSize = sizeof(mi);
    GetMonitorInfoW(mon, &mi);
    monitor = mi.szDevice;
    DEVMODEW mode{};
    mode.dmSize = sizeof(mode);
    if (EnumDisplaySettingsW(mi.szDevice, ENUM_CURRENT_SETTINGS, &mode) && mode.dmDisplayFrequency > 1)
        rate = mode.dmDisplayFrequency;
    LARGE_INTEGER freq;
    QueryPerformanceFrequency(&freq);
    frequency = freq.QuadPart;
    RECT rect{};
    GetClientRect(win, &rect);
    width = std::max(1L, rect.right);
    height = std::max(1L, rect.bottom);
    canvasWidth=width;canvasHeight=height;
    ComPtr<IDXGIFactory2> factory;
    check(CreateDXGIFactory1(IID_PPV_ARGS(&factory)), "DXGI factory");
    ComPtr<IDXGIAdapter1> choice;
    bool advanced = false;
    for (UINT i = 0; !choice; i++)
    {
        ComPtr<IDXGIAdapter1> a;
        if (factory->EnumAdapters1(i, &a) != S_OK)
            break;
        for (UINT j = 0;; j++)
        {
            ComPtr<IDXGIOutput> o;
            if (a->EnumOutputs(j, &o) != S_OK)
                break;
            DXGI_OUTPUT_DESC d{};
            o->GetDesc(&d);
            if (d.Monitor != mon)
                continue;
            choice = a;
            ComPtr<IDXGIOutput6> o6;
            DXGI_OUTPUT_DESC1 d1{};
            if (SUCCEEDED(o.As(&o6)) && SUCCEEDED(o6->GetDesc1(&d1)))
            {
                reportedPeak=d1.MaxLuminance;
                outputColorSpace=d1.ColorSpace;
                advanced = d1.ColorSpace == DXGI_COLOR_SPACE_RGB_FULL_G2084_NONE_P2020;
                if (d1.MaxLuminance > 80)
                    peak = d1.MaxLuminance;
            }
            break;
        }
    }
    check(D3D11CreateDevice(choice.Get(), choice ? D3D_DRIVER_TYPE_UNKNOWN : D3D_DRIVER_TYPE_HARDWARE, nullptr, 0,
                            nullptr, 0, D3D11_SDK_VERSION, &device, nullptr, &ctx),
          "D3D11 device");
    DXGI_SWAP_CHAIN_DESC1 d{};
    d.Width = width;
    d.Height = height;
    d.SampleDesc.Count = 1;
    d.BufferCount = 2;
    d.BufferUsage = DXGI_USAGE_RENDER_TARGET_OUTPUT;
    d.SwapEffect = DXGI_SWAP_EFFECT_FLIP_DISCARD;
    if (decade == 4 && tenBit)
    {
        d.Format = DXGI_FORMAT_R16G16B16A16_FLOAT;
        if (SUCCEEDED(factory->CreateSwapChainForHwnd(device.Get(), win, &d, nullptr, nullptr, &swap)))
        {
            ComPtr<IDXGISwapChain3> sc; UINT support=0;
            auto cs = DXGI_COLOR_SPACE_RGB_FULL_G10_NONE_P709;
            if(SUCCEEDED(swap.As(&sc)) && SUCCEEDED(sc->CheckColorSpaceSupport(cs,&support)) &&
               (support & DXGI_SWAP_CHAIN_COLOR_SPACE_SUPPORT_FLAG_PRESENT) && SUCCEEDED(sc->SetColorSpace1(cs))) {
                fp16=true; hdr=advanced;
            } else { sc.Reset(); swap.Reset(); ctx->Flush(); }
        }
    }
    if (!swap && decade == 4 && tenBit && advanced)
    {
        d.Format = DXGI_FORMAT_R10G10B10A2_UNORM;
        if (SUCCEEDED(factory->CreateSwapChainForHwnd(device.Get(), win, &d, nullptr, nullptr, &swap)))
        {
            ComPtr<IDXGISwapChain3> s;
            UINT flags = 0;
            auto cs = DXGI_COLOR_SPACE_RGB_FULL_G2084_NONE_P2020;
            hdr = SUCCEEDED(swap.As(&s)) && SUCCEEDED(s->CheckColorSpaceSupport(cs, &flags)) && (flags & 1) &&
                  SUCCEEDED(s->SetColorSpace1(cs));
            if (!hdr)
            {
                s.Reset();
                swap.Reset();
                ctx->Flush();
            }
        }
    }
    if (swap) tenOutput = true;
    if (!swap && decade >= 3 && tenBit)
    {
        d.Format = DXGI_FORMAT_R10G10B10A2_UNORM;
        if (SUCCEEDED(factory->CreateSwapChainForHwnd(device.Get(), win, &d, nullptr, nullptr, &swap))) tenOutput = true;
    }
    if (!swap)
    {
        d.Format = DXGI_FORMAT_R8G8B8A8_UNORM;
        check(factory->CreateSwapChainForHwnd(device.Get(), win, &d, nullptr, nullptr, &swap), "SDR swap chain");
    }
    factory->MakeWindowAssociation(win, DXGI_MWA_NO_ALT_ENTER | DXGI_MWA_NO_WINDOW_CHANGES);
    ComPtr<ID3D11Texture2D> back;
    check(swap->GetBuffer(0, IID_PPV_ARGS(&back)), "Back buffer");
    check(device->CreateRenderTargetView(back.Get(), nullptr, &target), "Render target");
    auto shader = [&](const char *entry, const char *model) {
        ComPtr<ID3DBlob> b, errors;
        HRESULT hr = D3DCompile(shaderSource, sizeof(shaderSource) - 1, nullptr, nullptr, nullptr, entry, model, 0, 0,
                                &b, &errors);
        check(hr, errors ? (char *)errors->GetBufferPointer() : "Compile shader");
        return b;
    };
    auto v = shader("vs", "vs_4_0"), p = shader("ps", "ps_4_0");
    check(device->CreateVertexShader(v->GetBufferPointer(), v->GetBufferSize(), nullptr, &vs), "Vertex shader");
    check(device->CreatePixelShader(p->GetBufferPointer(), p->GetBufferSize(), nullptr, &ps), "Pixel shader");
    D3D11_BUFFER_DESC bd{};
    bd.ByteWidth = sizeof(Uniforms);
    bd.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
    check(device->CreateBuffer(&bd, nullptr, &constants), "Frame constants");
    // Match UI white to the selected output's Windows SDR white setting.
    UINT paths=0,modes=0;
    if(GetDisplayConfigBufferSizes(QDC_ONLY_ACTIVE_PATHS,&paths,&modes)==ERROR_SUCCESS){
        std::vector<DISPLAYCONFIG_PATH_INFO> path(paths);
        std::vector<DISPLAYCONFIG_MODE_INFO> modeInfo(modes);
        if(QueryDisplayConfig(QDC_ONLY_ACTIVE_PATHS,&paths,path.data(),&modes,modeInfo.data(),nullptr)==ERROR_SUCCESS)
            for(UINT i=0;i<paths;i++){
                DISPLAYCONFIG_SOURCE_DEVICE_NAME name{};
                name.header={DISPLAYCONFIG_DEVICE_INFO_GET_SOURCE_NAME,sizeof(name),path[i].sourceInfo.adapterId,path[i].sourceInfo.id};
                if(DisplayConfigGetDeviceInfo(&name.header)==ERROR_SUCCESS && monitor==name.viewGdiDeviceName){
                    DISPLAYCONFIG_SDR_WHITE_LEVEL white{};
                    white.header={DISPLAYCONFIG_DEVICE_INFO_GET_SDR_WHITE_LEVEL,sizeof(white),path[i].targetInfo.adapterId,path[i].targetInfo.id};
                    if(DisplayConfigGetDeviceInfo(&white.header)==ERROR_SUCCESS)
                        paperWhite=std::clamp(80.f*white.SDRWhiteLevel/1000.f,80.f,500.f);
                    break;
                }
            }
    }
    comparisonLabels=texture(760,48,textMask(L"Original   |   Enhanced",760,48));
    quantizationLabels=texture(760,48,textMask(L"Simulated 8-bit   |   High precision",760,48));
    helpText = texture(1120,900,keyboardTable());
    /* Previous prose help removed: each control now has a separate aligned row. */
    /* helpText = texture(760, 650, textMask(
        L"AcidWarp 2030   |   Keyboard\n\n"
        L"? or F1   Help       F4   Pattern and palette       F5   FPS\n"
        L"[ / ]   Lower / raise frame cap by 10 fps\n"
        L"Right / Left   Faster / slower palette rotation\n"
        L"= or Numpad 5   Reset speed (also modified F1)\n"
        L"Up / Down   Longer / shorter pattern duration\n"
        L"C or P   Next palette       Shift+C/P   Previous\n"
        L"Ctrl+Alt+C/P   Save favorite       Alt+C/P   Recall\n"
        L"Space/N   Next pattern    Backspace   Previous    L   Lock    K   Random\n"
        L"Pause/Break   Pause   Scroll Lock   Hold pattern\n"
        L"O   Earliest/latest   Alt+O   Next decade\n"
        L"Ctrl+Alt+S   Multi-monitor layouts\n"
        L"Ctrl+Alt+Arrows   Center    Ctrl+Alt +/-   Size\n"
        L"Ctrl+Alt+Home / keypad 5   Restore center and size\n"
        L"NumPad+   Enhanced    Ctrl+Alt+T   Compare\n"
        L"Ctrl+T   Output precision    Ctrl+Alt+T   Original / enhanced\n"
        L"Alt+Enter   Fullscreen       Alt+D   Wallpaper\n"
        L"Esc   Leave fullscreen       Q   Quit",760,650,true)); */
    for(int i=0;i<5;i++){
        std::wstring title=std::to_wstring(1990+10*i)+L"s mode";
        labels[i]=texture(400,48,textMask(title.c_str()));
    }
}
bool Render::frame(Scene &scene, double now)
{
    if (now < deadline)
        return false;
    double limit = std::min(rate, double(scene.fpsCap));
    deadline = (deadline == 0 || now - deadline > .1) ? now + 1 / limit : deadline + 1 / limit;
    if(scene.crossfading&&scene.transition>=0&&classicGen&&crossfadeGeneration!=scene.generation){
        // Re-render the previous submitted frame into a private texture before
        // replacing its fields/uniforms. Flip-model back buffers cannot be retained.
        ComPtr<ID3D11Resource> resource;target->GetResource(&resource);
        ComPtr<ID3D11Texture2D> backBuffer;check(resource.As(&backBuffer),"Crossfade target");
        D3D11_TEXTURE2D_DESC description{};backBuffer->GetDesc(&description);
        description.BindFlags=D3D11_BIND_RENDER_TARGET|D3D11_BIND_SHADER_RESOURCE;
        description.Usage=D3D11_USAGE_DEFAULT;description.CPUAccessFlags=description.MiscFlags=0;
        ComPtr<ID3D11Texture2D> image;check(device->CreateTexture2D(&description,nullptr,&image),"Crossfade image");
        ComPtr<ID3D11RenderTargetView> imageTarget;check(device->CreateRenderTargetView(image.Get(),nullptr,&imageTarget),"Crossfade image target");
        ctx->OMSetRenderTargets(1,imageTarget.GetAddressOf(),nullptr);
        ctx->Draw(3,0);
        ctx->OMSetRenderTargets(0,nullptr,nullptr);
        check(device->CreateShaderResourceView(image.Get(),nullptr,&crossfadeFrame),"Crossfade image view");
        crossfadeGeneration=scene.generation;
    }
    bool classicGeometryChanged = classicCenterX != scene.centerX || classicCenterY != scene.centerY || classicScale != scene.scale;
    if (classicGen != scene.generation || (scene.decade == 0 && classicGeometryChanged))
    {
        if (scene.decade == 0 && scene.pattern >= 0 &&
            (scene.centerX != .5f || scene.centerY != .5f || scene.scale != 1.f))
        {
            Bytes indices(320 * 200);
            std::vector<float> phases(320 * 200);
            srand(scene.seed);
            generate_image_continuous_view(scene.pattern, indices.data(), 320, 200, phases.data(),
                                           scene.centerX, scene.centerY, scene.scale);
            classic = texture(320, 200, indices);
        }
        else
            classic = texture(320, 200, scene.classic);
        classicGen = scene.generation;
        classicCenterX = scene.centerX;
        classicCenterY = scene.centerY;
        classicScale = scene.scale;
    }
    if (scene.decade == 0) { fieldWidth = 320; fieldHeight = 200; }
    if (job.valid() && job.wait_for(std::chrono::seconds(0)) == std::future_status::ready)
    {
        auto pixels = job.get();
        if (jobGen == classicGen && jobDecade == scene.decade && jobCenterX==scene.centerX && jobCenterY==scene.centerY && jobScale==scene.scale)
        {
            modern = texture(pixels.width, pixels.height, pixels.indices);
            continuous = phaseTexture(pixels.width,pixels.height,pixels.phases);
            fieldWidth=pixels.width;fieldHeight=pixels.height;
            modernGen = jobGen;
            modernDecade = jobDecade;
            fieldCenterX=jobCenterX;fieldCenterY=jobCenterY;fieldScale=jobScale;
        }
    }
    if (scene.modern && scene.pattern >= 0 && (modernGen != classicGen || modernDecade != scene.decade || fieldCenterX!=scene.centerX || fieldCenterY!=scene.centerY || fieldScale!=scene.scale) && !job.valid())
    {
        jobGen = classicGen; jobDecade = scene.decade;
        jobCenterX=scene.centerX;jobCenterY=scene.centerY;jobScale=scene.scale;
        const int widths[] = {320,1024,1280,1920,canvasWidth};
        const int heights[] = {200,760,720,1080,canvasHeight};
        job = std::async(std::launch::async, [w = widths[scene.decade], h = heights[scene.decade], seed = scene.seed, pat = scene.pattern, cx=scene.centerX,cy=scene.centerY,zoom=scene.scale]() {
            Field f{w,h,Bytes(size_t(w)*h),std::vector<float>(size_t(w)*h)};
            srand(seed);
            generate_image_continuous_view(pat,f.indices.data(),w,h,f.phases.data(),cx,cy,zoom);
            return f;
        });
    }
    Uniforms u{};
    float blend = scene.modern ? float(scene.tick / scene.interval) : 1.f;
    for (int i = 0; i < 256; i++)
    {
        auto a = scene.previous[i], b = scene.current[i];
        u.palette[i] = {a.r + blend * (b.r - a.r), a.g + blend * (b.g - a.g), a.b + blend * (b.b - a.b), 1};
        auto linear=[](float v){return v<=.04045f?v/12.92f:std::pow((v+.055f)/1.055f,2.4f);};
        u.linearPalette[i]={linear(a.r)+blend*(linear(b.r)-linear(a.r)),
                           linear(a.g)+blend*(linear(b.g)-linear(a.g)),
                           linear(a.b)+blend*(linear(b.b)-linear(a.b)),1};
        if(scene.modern && scene.vividPalette && grayPalette(scene.paletteState.paletteTypeNum))
            u.linearPalette[i]=vividGray(u.linearPalette[i],float(i));
    }
    u.fadeState[0]=scene.crossfadeBlend;
    u.fadeState[1]=scene.crossfading&&scene.transition>=0&&crossfadeFrame&&crossfadeGeneration==scene.generation;
    u.view[0] = float(width);
    u.view[1] = float(height);
    // Every decade's field covers the output; its dimensions set detail, not viewport size.
    u.view[2] = u.view[3] = 1.f;
    int fps = displayFps>0 ? int(std::lround(displayFps)) : -1;
    if(scene.fpsVisible && fps != shownFps){
        auto caption = fps<0 ? std::wstring(L"FPS --") : std::to_wstring(fps)+L" FPS";
        fpsText=texture(136,48,textMask(caption.c_str(),136,48)); shownFps=fps;
    }
    if(now<scene.feedbackUntil){
        std::wstring caption=scene.feedback;
        if(caption.rfind(L"HDR peak target:",0)==0){
            auto pos=monitor.find(L"DISPLAY");
            std::wstring display=pos==std::wstring::npos?monitor:monitor.substr(pos);
            caption=L"Target "+std::to_wstring(scene.nits)+L" nits | "+display+L" max "+
                (reportedPeak>0?std::to_wstring(int(std::lround(reportedPeak)))+L" nits":L"unknown");
            if(!hdr)caption+=L" (SDR)";
        }
        if(shownFeedback!=caption){
            shownFeedback=caption;
            feedbackText=texture(650,48,textMask(shownFeedback.c_str(),650,48));
        }
    }
    std::wstring resolution=fieldWidth==3840&&fieldHeight==2160?L"4K":fieldWidth==1920&&fieldHeight==1080?L"1080p":
        fieldWidth==1280&&fieldHeight==720?L"720p":std::to_wstring(fieldWidth)+L"x"+std::to_wstring(fieldHeight);
    std::wstring info=std::to_wstring(1990+10*scene.decade)+L"s mode  |  "+resolution+
        L" ("+std::to_wstring(fieldWidth)+L"x"+std::to_wstring(fieldHeight)+L")"+
        L"  |  "+(scene.pattern<0?L"Opening image":L"Pattern "+std::to_wstring(scene.pattern+1))+
        L"\nPalette "+std::to_wstring(scene.paletteState.paletteTypeNum+1)+L"  |  "+
        (hdr?(fp16?L"HDR scRGB, 16-bit/channel FP16 swap chain":L"HDR10 PQ, 10-bit/channel swap chain"):
             fp16?L"SDR, 16-bit/channel FP16 swap chain":tenOutput?L"SDR, 10-bit/channel swap chain":L"SDR, 8-bit/channel swap chain");
    info += L"  |  "+std::to_wstring(scene.nits)+L" nits target";
    if(scene.vividPalette && scene.modern)info += L"  |  Vivid gray (experimental)";
    if(hdr && mappedPeak(scene.nits) < scene.nits-1)
        info += L" (mapped to "+std::to_wstring(int(std::lround(mappedPeak(scene.nits))))+L" reported nits)";
    if(scene.infoVisible && shownInfo!=info){shownInfo=info;infoText=texture(1300,90,textMask(info.c_str(),1300,90,true));}
    u.light[3]=now<scene.feedbackUntil && feedbackText;
    u.options[2]=scene.split ? scene.divider : -1;
    u.light[1]=scene.helpVisible; u.light[2]=scene.fpsVisible;
    u.options[0] = scene.brightness;
    u.options[1] = hdr ? 1.f : 0.f;
    u.light[0] = float(scene.nits);
    u.toneMap[0] = mappedPeak(scene.nits);
    float white = std::min(paperWhite, float(scene.nits));
    float sourceRange = float(scene.nits) - white;
    float outputRange = u.toneMap[0] - white;
    u.toneMap[1] = hdr && outputRange > 0 && sourceRange - outputRange > 1.f
        ? sourceRange * outputRange / (sourceRange - outputRange) : 0.f;
    u.colorSettings[0]=scene.enhanced && scene.modern;
    u.colorSettings[1]=fp16;
    u.colorSettings[2]=paperWhite;
    u.colorSettings[3]=scene.modern && modernGen==classicGen && modernDecade==scene.decade && continuous;
    u.comparison[0]=scene.split?1.f:0.f;
    u.comparison[1]=scene.divider;
    u.comparison[2]=scene.gradientTest;
    u.comparison[3]=scene.quantizeComparison;
    u.canvas[0]=float(width)/canvasWidth;u.canvas[1]=float(height)/canvasHeight;
    u.canvas[2]=float(canvasX)/canvasWidth;u.canvas[3]=float(canvasY)/canvasHeight;
    if (now < scene.messageUntil)
    {
        u.options[2] = scene.split ? scene.divider : -1;
        u.options[3] = 48;
    }
    if(scene.infoVisible && now>=scene.messageUntil) u.options[3]=-1;
    ctx->UpdateSubresource(constants.Get(), 0, nullptr, &u, 0, 0);
    D3D11_VIEWPORT vp{0, 0, float(width), float(height), 0, 1};
    ctx->RSSetViewports(1, &vp);
    ctx->OMSetRenderTargets(1, target.GetAddressOf(), nullptr);
    ctx->VSSetShader(vs.Get(), nullptr, 0);
    ctx->PSSetShader(ps.Get(), nullptr, 0);
    ctx->PSSetConstantBuffers(0, 1, constants.GetAddressOf());
    ID3D11ShaderResourceView *tex[] = {scene.modern && modernGen == classicGen && modernDecade == scene.decade ? modern.Get() : classic.Get(),
                                       labels[scene.decade].Get(), helpText.Get(), fpsText.Get(), feedbackText.Get(), infoText.Get(), continuous.Get(), scene.quantizeComparison?quantizationLabels.Get():comparisonLabels.Get(),crossfadeFrame.Get()};
    ctx->PSSetShaderResources(0, 9, tex);
    ctx->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
    ctx->Draw(3, 0);
    if(!u.fadeState[1]&&crossfadeFrame){
        ID3D11ShaderResourceView *none=nullptr;ctx->PSSetShaderResources(8,1,&none);crossfadeFrame.Reset();
    }
    HRESULT hr = swap->Present(0, DXGI_PRESENT_DO_NOT_WAIT);
    if (hr == DXGI_ERROR_WAS_STILL_DRAWING)
        return false;
    check(hr, "Present");
    DXGI_FRAME_STATISTICS stats{};
    if (SUCCEEDED(swap->GetFrameStatistics(&stats)))
    {
        if (lastQpc && stats.SyncQPCTime.QuadPart - lastQpc >= frequency)
        {
            displayFps = double(stats.PresentCount - lastCount) * frequency / (stats.SyncQPCTime.QuadPart - lastQpc);
            lastQpc = 0;
        }
        if (!lastQpc)
        {
            lastQpc = stats.SyncQPCTime.QuadPart;
            lastCount = stats.PresentCount;
        }
    }
    return true;
}
