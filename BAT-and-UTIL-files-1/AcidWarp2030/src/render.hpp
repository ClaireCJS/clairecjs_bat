#pragma once
#define NOMINMAX
#include "scene.hpp"
#include <d3d11.h>
#include <d3dcompiler.h>
#include <dxgi1_6.h>
#include <future>
#include <memory>
#include <sstream>
#include <windows.h>
#include <wrl/client.h>
using Microsoft::WRL::ComPtr;
void check(HRESULT hr, const char *what);
struct Render
{
    HWND window;
    int canvasWidth=0,canvasHeight=0,canvasX=0,canvasY=0;
    ComPtr<ID3D11Device> device;
    ComPtr<ID3D11DeviceContext> ctx;
    ComPtr<IDXGISwapChain1> swap;
    ComPtr<ID3D11RenderTargetView> target;
    ComPtr<ID3D11VertexShader> vs;
    ComPtr<ID3D11PixelShader> ps;
    ComPtr<ID3D11Buffer> constants;
    ComPtr<ID3D11ShaderResourceView> classic, modern, labels[5], helpText, fpsText;
    int shownFps = -2;
    ComPtr<ID3D11ShaderResourceView> feedbackText, infoText;
    std::wstring shownFeedback, shownInfo;
    struct Field {
        int width, height;
        Bytes indices;
        std::vector<float> phases;
    };
    std::future<Field> job;
    ComPtr<ID3D11ShaderResourceView> continuous, comparisonLabels, quantizationLabels, crossfadeFrame;
    int crossfadeGeneration=-1;
    bool fp16 = false;
    float paperWhite = 203;
    double nextOutputCheck = 0;
    int fieldWidth = 320, fieldHeight = 200;
    bool capabilitiesChanged() const;
    int jobGen = 0, classicGen = 0, modernGen = 0, width, height;
    int jobDecade = -1, modernDecade = -1;
    float jobCenterX=.5f,jobCenterY=.5f,jobScale=1,fieldCenterX=.5f,fieldCenterY=.5f,fieldScale=1;
    float classicCenterX=.5f,classicCenterY=.5f,classicScale=1;
    DXGI_COLOR_SPACE_TYPE outputColorSpace=DXGI_COLOR_SPACE_RGB_FULL_G22_NONE_P709;
    bool tenOutput = false;
    bool hdr = false;
    float peak = 400, reportedPeak = 0;
    float mappedPeak(int requested) const {
        return hdr && reportedPeak > paperWhite ? std::min(float(requested), reportedPeak) : float(requested);
    }
    double rate = 60, deadline = 0, displayFps = 0;
    UINT lastCount = 0;
    LONGLONG lastQpc = 0, frequency = 1;
    std::wstring monitor;
    Render(HWND, HMONITOR, int, bool);
    bool frame(Scene &, double);
    ComPtr<ID3D11ShaderResourceView> texture(int, int, const Bytes &);
    ComPtr<ID3D11ShaderResourceView> phaseTexture(int, int, const std::vector<float> &);
};
