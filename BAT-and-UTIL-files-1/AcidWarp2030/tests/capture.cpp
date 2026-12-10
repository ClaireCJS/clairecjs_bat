// Sample the test visualizer's composed client, including flip-model DirectX content.
#define NOMINMAX
#include <windows.h>
#include <windows.graphics.capture.interop.h>
#include <windows.graphics.directx.direct3d11.interop.h>
#include <d3d11.h>
#include <winrt/Windows.Foundation.h>
#include <winrt/Windows.Graphics.Capture.h>
#include <winrt/Windows.Graphics.DirectX.Direct3D11.h>
#include <set>
#include <vector>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <DirectXPackedVector.h>
#include <algorithm>
#include <cmath>
using namespace winrt;
using namespace winrt::Windows::Graphics;
using namespace winrt::Windows::Graphics::Capture;
int main(int argc,char **argv) {
    try {
        init_apartment(apartment_type::multi_threaded);
        bool raw=argc>=3 && std::strcmp(argv[1],"--raw")==0;
        HWND w=raw && argc==4 ? reinterpret_cast<HWND>(std::strtoull(argv[3],nullptr,10)) :
            FindWindowW(L"Claire.AcidWarp2030.View.1",L"AcidWarp 2030");
        if(!w)return 2;
        auto interop=get_activation_factory<GraphicsCaptureItem,IGraphicsCaptureItemInterop>();
        GraphicsCaptureItem item{nullptr};
        check_hresult(interop->CreateForWindow(w,guid_of<GraphicsCaptureItem>(),put_abi(item)));
        com_ptr<ID3D11Device> gpu;com_ptr<ID3D11DeviceContext> context;
        check_hresult(D3D11CreateDevice(nullptr,D3D_DRIVER_TYPE_HARDWARE,nullptr,D3D11_CREATE_DEVICE_BGRA_SUPPORT,
            nullptr,0,D3D11_SDK_VERSION,gpu.put(),nullptr,context.put()));
        com_ptr<IInspectable> wrapper;
        check_hresult(CreateDirect3D11DeviceFromDXGIDevice(gpu.as<IDXGIDevice>().get(),wrapper.put()));
        auto pool=Direct3D11CaptureFramePool::CreateFreeThreaded(wrapper.as<winrt::Windows::Graphics::DirectX::Direct3D11::IDirect3DDevice>(),
            argc>1?winrt::Windows::Graphics::DirectX::DirectXPixelFormat::R16G16B16A16Float:winrt::Windows::Graphics::DirectX::DirectXPixelFormat::B8G8R8A8UIntNormalized,2,item.Size());
        auto session=pool.CreateCaptureSession(item);
        session.StartCapture();
        std::vector<unsigned> first;
        for(int attempt=0;attempt<35;++attempt) {
            Sleep(100);auto frame=pool.TryGetNextFrame();if(!frame)continue;
            auto access=frame.Surface().as<::Windows::Graphics::DirectX::Direct3D11::IDirect3DDxgiInterfaceAccess>();
            com_ptr<ID3D11Texture2D> texture;
            check_hresult(access->GetInterface(__uuidof(ID3D11Texture2D),texture.put_void()));
            D3D11_TEXTURE2D_DESC desc{};texture->GetDesc(&desc);
            desc.Usage=D3D11_USAGE_STAGING;desc.BindFlags=desc.MiscFlags=0;desc.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
            com_ptr<ID3D11Texture2D> staging;
            check_hresult(gpu->CreateTexture2D(&desc,nullptr,staging.put()));
            context->CopyResource(staging.get(),texture.get());D3D11_MAPPED_SUBRESOURCE map{};
            check_hresult(context->Map(staging.get(),0,D3D11_MAP_READ,0,&map));
            if(raw){
                HANDLE file=CreateFileA(argv[2],GENERIC_WRITE,0,nullptr,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr);
                if(file==INVALID_HANDLE_VALUE){context->Unmap(staging.get(),0);return 3;}
                auto write=[&](const void *data,DWORD size){
                    DWORD written=0;
                    return WriteFile(file,data,size,&written,nullptr) && written==size;
                };
                const uint32_t shape[]{desc.Width,desc.Height};
                bool ok=write(shape,sizeof shape);
                for(UINT y=0;ok&&y<desc.Height;y++)
                    ok=write(static_cast<const BYTE*>(map.pData)+size_t(y)*map.RowPitch,desc.Width*8);
                CloseHandle(file);
                context->Unmap(staging.get(),0);
                return ok?0:4;
            }
            if(argc>1){
                HANDLE file=CreateFileA(argv[1],GENERIC_WRITE,0,nullptr,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr);
                if(file==INVALID_HANDLE_VALUE){context->Unmap(staging.get(),0);return 3;}
                BITMAPFILEHEADER header{};header.bfType=0x4d42;header.bfOffBits=sizeof(header)+sizeof(BITMAPINFOHEADER);
                header.bfSize=header.bfOffBits+desc.Width*desc.Height*4;
                BITMAPINFOHEADER info{};info.biSize=sizeof(info);info.biWidth=desc.Width;info.biHeight=-LONG(desc.Height);
                info.biPlanes=1;info.biBitCount=32;info.biCompression=BI_RGB;
                DWORD count;
                WriteFile(file,&header,sizeof(header),&count,nullptr);WriteFile(file,&info,sizeof(info),&count,nullptr);
                // SDR preview of the FP16 capture, with an explicit 3000-nit
                // Reinhard shoulder. This file is not a physical HDR measurement.
                std::vector<BYTE> row(desc.Width*4);
                for(UINT y=0;y<desc.Height;y++){
                    const WORD *source=(WORD*)((BYTE*)map.pData+y*map.RowPitch);
                    for(UINT x=0;x<desc.Width;x++){
                        for(int c=0;c<3;c++){
                            float value=std::max(0.f,::DirectX::PackedVector::XMConvertHalfToFloat(source[4*x+c]));
                            float relative=value*80/203;
                            float mapped=relative/(1+relative)*(1+203.f/3000);
                            row[4*x+2-c]=BYTE(std::clamp(std::pow(mapped,1/2.2f)*255,0.f,255.f));
                        }
                        row[4*x+3]=255;
                    }
                    WriteFile(file,row.data(),DWORD(row.size()),&count,nullptr);
                }
                CloseHandle(file);context->Unmap(staging.get(),0);return 0;
            }
            std::vector<unsigned> samples;
            for(unsigned y=1;y<=10;++y)for(unsigned x=1;x<=10;++x) {
                auto row=(unsigned*)((BYTE*)map.pData+(desc.Height*y/11)*map.RowPitch);
                samples.push_back(row[desc.Width*x/11]);
            }
            context->Unmap(staging.get(),0);
            std::set<unsigned> colors(samples.begin(),samples.end());
            if(colors.size()<4)continue;
            if(!first.empty()&&first!=samples){printf("Windows Graphics Capture: %zu distinct colors, animation confirmed\n",colors.size());return 0;}
            first=samples;
        }
        fprintf(stderr,"No changing visualizer pixels in capture\n");return 1;
    }catch(hresult_error const& e){fwprintf(stderr,L"%ls\n",e.message().c_str());return 1;}
}
