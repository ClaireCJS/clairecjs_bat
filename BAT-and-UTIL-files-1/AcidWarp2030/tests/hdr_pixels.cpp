// Read back the actual FP16 shader output to detect precision regressions.
#include "../src/render.hpp"
#include "../src/shader.hpp"
#include <DirectXPackedVector.h>
#include <set>
#include <iostream>
#include <stdexcept>
struct Uniforms {Color palette[256],linearPalette[256];float view[4],options[4],light[4],colorSettings[4],comparison[4],canvas[4],warp[4],fadeState[4],toneMap[4];};
void require(bool ok,const char* msg){if(!ok)throw std::runtime_error(msg);}
void hr(HRESULT value){require(SUCCEEDED(value),"D3D operation failed");}
extern "C" int abort_draw=0;
int main(){
 try {
  const int w=4096,h=2;
  Bytes indices(w*h);std::vector<float> phases(w*h);
  srand(100);generate_image_continuous(0,indices.data(),w/2,h/2,w,h,256,w,1,phases.data());
  require(std::set<float>(phases.begin(),phases.end()).size()>256,"Fractional generator lost precision");
  for(int i=0;i<w*h;i++){phases[i]=float(i%w)*254/(w-1);indices[i]=BYTE(phases[i]+1);}
  ComPtr<ID3D11Device> dev;ComPtr<ID3D11DeviceContext> ctx;
  hr(D3D11CreateDevice(nullptr,D3D_DRIVER_TYPE_HARDWARE,nullptr,0,nullptr,0,D3D11_SDK_VERSION,&dev,nullptr,&ctx));
  auto compile=[&](const char* name,const char* model){ComPtr<ID3DBlob>b,e;
   HRESULT result=D3DCompile(shaderSource,sizeof(shaderSource)-1,nullptr,nullptr,nullptr,name,model,0,0,&b,&e);
   if(FAILED(result))throw std::runtime_error(e?(char*)e->GetBufferPointer():"Shader failed");return b;};
  auto v=compile("vs","vs_4_0"),p=compile("ps","ps_4_0");
  ComPtr<ID3D11VertexShader> vs;ComPtr<ID3D11PixelShader> ps;
  hr(dev->CreateVertexShader(v->GetBufferPointer(),v->GetBufferSize(),nullptr,&vs));
  hr(dev->CreatePixelShader(p->GetBufferPointer(),p->GetBufferSize(),nullptr,&ps));
  auto srv=[&](DXGI_FORMAT format,void* data,UINT pitch){
   D3D11_TEXTURE2D_DESC d{};d.Width=w;d.Height=h;d.MipLevels=d.ArraySize=d.SampleDesc.Count=1;d.Format=format;d.BindFlags=D3D11_BIND_SHADER_RESOURCE;
   D3D11_SUBRESOURCE_DATA bytes{data,pitch,0};ComPtr<ID3D11Texture2D> tex;
   hr(dev->CreateTexture2D(&d,&bytes,&tex));ComPtr<ID3D11ShaderResourceView> view;hr(dev->CreateShaderResourceView(tex.Get(),nullptr,&view));return view;};
  auto indexed=srv(DXGI_FORMAT_R8_UNORM,indices.data(),w),fractional=srv(DXGI_FORMAT_R32_FLOAT,phases.data(),w*4);
  D3D11_TEXTURE2D_DESC d{};d.Width=w;d.Height=h;d.MipLevels=d.ArraySize=d.SampleDesc.Count=1;d.Format=DXGI_FORMAT_R16G16B16A16_FLOAT;d.BindFlags=D3D11_BIND_RENDER_TARGET;
  ComPtr<ID3D11Texture2D> target,staging;hr(dev->CreateTexture2D(&d,nullptr,&target));
  ComPtr<ID3D11RenderTargetView> rtv;hr(dev->CreateRenderTargetView(target.Get(),nullptr,&rtv));
  d.Usage=D3D11_USAGE_STAGING;d.BindFlags=0;d.CPUAccessFlags=D3D11_CPU_ACCESS_READ;hr(dev->CreateTexture2D(&d,nullptr,&staging));
  D3D11_BUFFER_DESC bd{};bd.ByteWidth=sizeof(Uniforms);bd.BindFlags=D3D11_BIND_CONSTANT_BUFFER;
  ComPtr<ID3D11Buffer> buffer;hr(dev->CreateBuffer(&bd,nullptr,&buffer));
  Uniforms u{};for(int i=0;i<256;i++){float c=float(i)/255;u.palette[i]={c,c,c,1};u.linearPalette[i]={c,c,c,1};}
  u.canvas[0]=u.canvas[1]=1;u.warp[0]=u.warp[1]=.5f;u.warp[2]=1;
  u.view[0]=w;u.view[1]=h;u.view[2]=u.view[3]=1;u.options[0]=u.options[1]=1;u.options[2]=-1;
  u.light[0]=3000;u.colorSettings[0]=u.colorSettings[1]=u.colorSettings[3]=1;u.colorSettings[2]=203;u.toneMap[0]=3000;
  ctx->VSSetShader(vs.Get(),nullptr,0);ctx->PSSetShader(ps.Get(),nullptr,0);ctx->PSSetConstantBuffers(0,1,buffer.GetAddressOf());
  ID3D11ShaderResourceView* textures[]={indexed.Get(),nullptr,nullptr,nullptr,nullptr,nullptr,fractional.Get(),nullptr};
  ctx->PSSetShaderResources(0,8,textures);ctx->OMSetRenderTargets(1,rtv.GetAddressOf(),nullptr);
  ctx->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
  D3D11_VIEWPORT vp{0,0,float(w),float(h),0,1};ctx->RSSetViewports(1,&vp);
  auto draw=[&](){ctx->UpdateSubresource(buffer.Get(),0,nullptr,&u,0,0);ctx->Draw(3,0);ctx->CopyResource(staging.Get(),target.Get());
   D3D11_MAPPED_SUBRESOURCE map{};hr(ctx->Map(staging.Get(),0,D3D11_MAP_READ,0,&map));auto data=(uint64_t*)map.pData;
   std::vector<uint64_t> result(data,data+w);ctx->Unmap(staging.Get(),0);return result;};
  auto enhanced=draw();u.colorSettings[0]=0;auto original=draw();
  auto rich=std::set<uint64_t>(enhanced.begin(),enhanced.end()).size();
  auto legacy=std::set<uint64_t>(original.begin(),original.end()).size();
  require(rich>1000 && legacy<=256,"Precision regression");
  for(uint64_t pixel:enhanced){float r=DirectX::PackedVector::XMConvertHalfToFloat(WORD(pixel));require(std::isfinite(r)&&r>=0&&r<50,"Invalid HDR pixel");}
  u.comparison[0]=1;u.comparison[1]=.5f;auto split=draw();
  for(int x=0;x<w;x++)if(abs(x-w/2)>3)require(split[x]==(x<w/2?original[x]:enhanced[x]),"Split mismatch");
  u.comparison[1]=.25f;require(draw()[w/3]==enhanced[w/3],"Divider ignored");
  u.comparison[0]=0;u.colorSettings[0]=1;u.light[0]=1000;require(draw().back()!=enhanced.back(),"Peak target ignored");
  u.light[0]=3000;u.canvas[0]=u.canvas[1]=1;u.canvas[2]=u.canvas[3]=0;auto whole=draw();
  u.canvas[0]=.5f;auto leftView=draw();u.canvas[2]=.5f;auto rightView=draw();
  for(int x=0;x<w;x++){
      require(leftView[x]==whole[x/2],"Left spanning viewport mismatch");
      require(rightView[x]==whole[w/2+x/2],"Right spanning viewport mismatch");
  }
  u.canvas[0]=1;u.canvas[2]=0;
  auto incoming=draw();
  std::vector<Color> oldPixels(w*h,Color{.25f,.5f,.75f,1});
  auto oldView=srv(DXGI_FORMAT_R32G32B32A32_FLOAT,oldPixels.data(),w*sizeof(Color));
  ID3D11ShaderResourceView *oldResource=oldView.Get();ctx->PSSetShaderResources(8,1,&oldResource);
  u.fadeState[1]=1;u.fadeState[0]=0;auto start=draw();
  require(std::abs(DirectX::PackedVector::XMConvertHalfToFloat(WORD(start[w/2]))-.25f)<.001,"Crossfade source mismatch");
  u.fadeState[0]=.5f;auto middle=draw();
  float next=DirectX::PackedVector::XMConvertHalfToFloat(WORD(incoming[w/2]));
  require(std::abs(DirectX::PackedVector::XMConvertHalfToFloat(WORD(middle[w/2]))-(next+.25f)*.5f)<.02,"Crossfade is not linear");
  u.fadeState[0]=1;require(draw()==incoming,"Crossfade endpoint mismatch");
  u.fadeState[1]=0;u.colorSettings[1]=0;auto pqIncoming=draw();
  oldPixels.assign(w*h,Color{.5f,.5f,.5f,1});
  auto pqView=srv(DXGI_FORMAT_R32G32B32A32_FLOAT,oldPixels.data(),w*sizeof(Color));
  oldResource=pqView.Get();ctx->PSSetShaderResources(8,1,&oldResource);
  auto decode=[](double code){double p=pow(code,32./2523);return 10000*pow(std::max(p-3424./4096,0.)/(2413./128-2392./128*p),16384./2610);};
  auto encode=[](double nits){double p=pow(nits/10000,2610./16384);return pow((3424./4096+2413./128*p)/(1+2392./128*p),2523./32);};
  u.fadeState[1]=1;u.fadeState[0]=.5f;auto pqMiddle=draw();
  double nextPQ=DirectX::PackedVector::XMConvertHalfToFloat(WORD(pqIncoming[w/2]));
  double expectedPQ=encode((decode(.5)+decode(nextPQ))*.5);
  require(std::abs(DirectX::PackedVector::XMConvertHalfToFloat(WORD(pqMiddle[w/2]))-expectedPQ)<.002,"PQ crossfade did not blend in linear light");
  u.fadeState[1]=0;u.colorSettings[1]=1;u.light[0]=3000;
  u.toneMap[0]=1500;
  auto bounded=draw();
  auto redNits=[](uint64_t pixel){return 80*DirectX::PackedVector::XMConvertHalfToFloat(WORD(pixel));};
  require(redNits(bounded[w-1])>1400 && redNits(bounded[w-1])<1510,"HDR white not mapped to reported peak");
  require(redNits(bounded[w/4])<redNits(bounded[w/2]) && redNits(bounded[w/2])<redNits(bounded[w-1]),"Highlight shoulder lost gradation");
  for(int i=0;i<256;i++){float c=float(i)/255;u.linearPalette[i]={c,0,0,1};}
  auto redBounded=draw();
  require(redNits(redBounded[w-1])<=1510,"Wide-gamut red exceeded display peak");
  u.toneMap[0]=3000;
  auto redUnbounded=draw();
  require(redNits(redUnbounded[w-1])>redNits(redBounded[w-1])*1.5,"HDR target change had no effect");
  // Seven fixed chromaticity ramps, sampled in both HDR swap-chain encodings.
  const float colors[][3]={{1,0,0},{0,1,0},{0,0,1},{0,1,1},{1,0,1},{1,1,0},{1,1,1}};
  const char* names[]={"red","green","blue","cyan","magenta","yellow","white"};
  auto toXYZ=[](const std::array<double,3>& s,bool bt2020){
      const double m709[][3]={{.41239,.35758,.18048},{.21264,.71517,.07219},{.01933,.11919,.95053}};
      const double m2020[][3]={{.63696,.14462,.16888},{.26270,.67800,.05930},{0,.02807,1.06099}};
      const auto &m=bt2020?m2020:m709;
      std::array<double,3> out{};
      for(int i=0;i<3;i++)for(int j=0;j<3;j++)out[i]+=m[i][j]*s[j];
      return out;
  };
  auto chromaticity=[](const std::array<double,3>& xyz){
      double sum=xyz[0]+xyz[1]+xyz[2];
      return std::array<double,2>{xyz[0]/sum,xyz[1]/sum};
  };
  auto half=[](uint64_t p,int i){return double(DirectX::PackedVector::XMConvertHalfToFloat(WORD(p>>(16*i))));};
  std::cout<<"Encoding,Target,Color,Peak,Y at 90%,Distinct codes in last 10%,xy drift from 50% to 100%\n";
  for(int target:{600,1500,3000}){
      u.colorSettings[2]=129.2f;u.light[0]=float(target);
      u.toneMap[0]=std::min(1499.f,float(target));
      for(int c=0;c<7;c++){
          for(int i=0;i<256;i++){
              float v=float(i)/255;
              u.linearPalette[i]={v*colors[c][0],v*colors[c][1],v*colors[c][2],1};
          }
          for(int pq=0;pq<2;pq++){
              u.colorSettings[1]=pq?0.f:1.f;
              auto pixels=draw();
              auto components=[&](int x){
                  std::array<double,3> rgb{};
                  for(int i=0;i<3;i++)rgb[i]=pq?decode(half(pixels[x],i)):80*half(pixels[x],i);
                  return rgb;
              };
              auto start=chromaticity(toXYZ(components(w/2),pq));
              auto finish=chromaticity(toXYZ(components(w-1),pq));
              auto peak=components(w-1);
              double drift=std::hypot(start[0]-finish[0],start[1]-finish[1]);
              auto tail=std::set<uint64_t>(pixels.begin()+w*9/10,pixels.end()).size();
              require(drift<.0025,"Hue or chroma changed along a fixed-chromaticity ramp");
              require(tail>(pq?40:120),"Saturated highlights lost gradation near peak");
              require(toXYZ(peak,pq)[1]>toXYZ(components(w*9/10),pq)[1],"Highlight luma stalled before peak");
              std::cout<<(pq?"PQ":"scRGB")<<","<<target<<","<<names[c]<<","
                       <<*std::max_element(peak.begin(),peak.end())<<","
                       <<toXYZ(components(w*9/10),pq)[1]<<","<<tail<<","<<drift<<"\n";
          }
      }
  }
  std::cout<<"PASS: display-aware highlight shoulder, color peak ceiling and preserved gradient\n";
  std::cout<<"PASS: crossfade source, linear FP16/PQ HDR blend and exact endpoint\n";
  std::cout<<"PASS: fractional generation, FP16 output, split, divider, brightness and adjacent spanning viewports\n"
           <<"Distinct colors: original "<<legacy<<", enhanced "<<rich<<"\n";
 }catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}
}
