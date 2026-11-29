#pragma once
inline constexpr char shaderSource[] = R"(
Texture2D<float> indices:register(t0);
Texture2D<float> label:register(t1);
Texture2D<float> helpMask:register(t2);
Texture2D<float> fpsMask:register(t3);
Texture2D<float> feedbackMask:register(t4);
Texture2D<float> infoMask:register(t5);
Texture2D<float> phases:register(t6);
Texture2D<float> compareLabel:register(t7);
Texture2D<float4> crossfadeFrame:register(t8);
cbuffer Frame:register(b0) {
    float4 palette[256];
    float4 linearPalette[256];
    float4 view;
    float4 options;
    float4 light;
    float4 colorSettings; // enhanced, FP16, reference white nits, fractional field ready
    float4 comparison;
    float4 canvas;
    float4 warp;
    float4 fadeState; // blend, snapshot available
    float4 toneMap; // display peak ceiling, soft-knee parameter
    // split, divider, test gradient, quantization comparison
};
struct Vertex {float4 pos:SV_POSITION; float2 uv:TEXCOORD;};
Vertex vs(uint i:SV_VertexID){
    Vertex v;v.uv=float2((i<<1)&2,i&2);v.pos=float4(v.uv*float2(2,-2)+float2(-1,1),0,1);return v;
}
float3 pq(float3 nits){
    float3 p=pow(saturate(nits/10000),2610.0/16384);
    return pow((3424.0/4096+2413.0/128*p)/(1+2392.0/128*p),2523.0/32);
}
float3 srgb(float3 value){
    value=max(value,0);
    return lerp(12.92*value,1.055*pow(value,1/2.4)-.055,step(.0031308,value));
}
float3 linearSrgb(float3 value){
    value=max(value,0);
    return lerp(value/12.92,pow((value+.055)/1.055,2.4),step(.04045,value));
}
float3 pqDecode(float3 code){
    float3 p=pow(saturate(code),32.0/2523);
    return 10000*pow(max(p-3424.0/4096,0)/(2413.0/128-2392.0/128*p),16384.0/2610);
}
float3 to2020(float3 c){
    return mul(float3x3(.627404,.329283,.043313,.069097,.919540,.011362,.016391,.088013,.895595),c);
}
float3 to709(float3 c){
    return mul(float3x3(1.660491,-.587641,-.072850,-.124550,1.132900,-.008349,-.018151,-.100579,1.118730),c);
}
int wrapSlot(int i){return (i+510)%255+1;}
float3 continuousColor(float phase){
    int i=(int)floor(phase);float t=frac(phase);
    // Smooth interpolation retains the familiar palette while producing
    // continuous colors between knots. All interpolation is in linear light.
    float3 a=linearPalette[wrapSlot(i-1)].rgb,b=linearPalette[wrapSlot(i)].rgb;
    float3 c=linearPalette[wrapSlot(i+1)].rgb,d=linearPalette[wrapSlot(i+2)].rgb;
    return saturate(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t));
}
float3 outputNits(float3 rgb){
    if(options.y>.5){
        if(colorSettings.y>.5) return rgb/80; // Windows linear scRGB
        return pq(to2020(rgb));
    }
    // SDR has its own bounded shoulder and gamut mapping.
    float3 mapped=max(rgb/colorSettings.z,0);
    float m=max(mapped.r,max(mapped.g,mapped.b));
    if(m>1) mapped/=m;
    return colorSettings.y>.5?mapped:srgb(mapped);
}
float3 overlay(float3 nits,float alpha){
    return lerp(nits*.2,float3(colorSettings.z,colorSettings.z,colorSettings.z),alpha);
}
float4 ps(Vertex v):SV_TARGET{
    float2 uv=v.uv*canvas.xy+canvas.zw;
    uint w,h;indices.GetDimensions(w,h);
    int2 pixel=int2(clamp(uv*float2(w,h),0,float2(w-1,h-1)));
    int slot=(int)round(255*indices.Load(int3(pixel,0)));
    float3 original=pow(saturate(palette[slot].rgb*options.x),2.2)*
                    (options.y>.5?light.x:colorSettings.z);
    float phase=colorSettings.w>.5?phases.Load(int3(pixel,0)):max(0,slot-1);
    float3 rgb=continuousColor(phase);
    if(comparison.z>.5){
        rgb=float3(v.uv.x,v.uv.x,v.uv.x);
        original=rgb*(options.y>.5?light.x:colorSettings.z)*options.x;
    }
    float magnitude=max(rgb.r,max(rgb.g,rgb.b));
    float peak=options.y>.5?light.x:colorSettings.z;
    float diffuse=min(colorSettings.z,peak);
    float luminance=diffuse*magnitude+(peak-diffuse)*pow(magnitude,4);
    // A display-aware Reinhard shoulder keeps highlight detail inside the
    // monitor's reported range. It scales the whole color, preserving hue.
    if(options.y>.5 && toneMap.y>0){
        float excess=max(luminance-diffuse,0);
        luminance=min(luminance,diffuse)+excess*toneMap.y/(toneMap.y+excess);
    }
    float3 enhanced=rgb/max(magnitude,.00001)*luminance*options.x;
    // Interpret the enhanced color volume in Display P3 primaries, then
    // convert to extended linear sRGB for the desktop compositor.
    enhanced=mul(float3x3(1.224745,-.224904,0,-.042058,1.042081,0,-.019642,-.078655,1.098537),enhanced);
    // Wide-gamut conversion can exceed the requested or reported peak in one
    // scRGB channel. Scale uniformly instead of letting the compositor clip it.
    if(options.y>.5){
        float channelMax=max(enhanced.r,max(enhanced.g,enhanced.b));
        enhanced*=min(1,toneMap.x/max(channelMax,.00001));
    }
    bool useEnhanced=colorSettings.x>.5;
    if(comparison.x>.5 && comparison.w<.5) useEnhanced=v.uv.x>=comparison.y;
    float3 nits=useEnhanced?enhanced:original;
    float2 px=v.pos.xy-float2((view.x-400)*.5,view.y*.12);
    if(options.w>0 && all(px>=0)&&all(px<float2(400,options.w))) nits=overlay(nits,label.Load(int3(px,0)));
    float scale=min(1.35,min(view.x/1140,view.y/920));
    float2 hpos=(v.pos.xy-view.xy*.5)/scale+float2(560,450);
    if(light.y>.5 && all(hpos>=0)&&all(hpos<float2(1120,900))){
        float mask=helpMask.Load(int3(hpos,0));
        nits=lerp(nits,float3(0,0,0),.82);
        float3 ink=hpos.y<58?float3(.65,1,1):hpos.y<390?float3(1,.87,1):
                   hpos.y<650?float3(.8,1,.85):float3(.9,.9,1);
        nits=lerp(nits,ink*colorSettings.z,mask);
    }
    float2 fpos=v.pos.xy-float2(view.x-140,4);
    if(light.z>.5 && all(fpos>=0)&&all(fpos<float2(136,48))) nits=overlay(nits,fpsMask.Load(int3(fpos,0)));
    float2 top=v.pos.xy-float2(8,8);
    if(light.w>.5 && all(top>=0)&&all(top<float2(650,48))) nits=overlay(nits,feedbackMask.Load(int3(top,0)));
    float infoScale=min(1.0,view.x/1320);
    float2 ipos=(v.pos.xy-float2(8,light.w>.5?60:8))/infoScale;
    if(options.w<0 && all(ipos>=0)&&all(ipos<float2(1300,90)))
        nits=overlay(nits,infoMask.Load(int3(ipos,0)));
    float2 cp=v.pos.xy-float2((view.x-760)*.5,view.y-56);
    if(comparison.x>.5 && all(cp>=0)&&all(cp<float2(760,48))) nits=overlay(nits,compareLabel.Load(int3(cp,0)));
    float3 outColor=outputNits(nits);
    if(comparison.x>.5){
        if(comparison.w>.5 && v.uv.x<comparison.y){
            // Simulate 8-bit code precision while keeping one physical signal.
            if(options.y>.5){
                float3 q=round(pq(to2020(nits))*255)/255;
                outColor=colorSettings.y>.5?to709(pqDecode(q))/80:q;
            }else outColor=round(saturate(outColor)*255)/255;
        }
        if(abs(v.pos.x-comparison.y*view.x)<1.5) outColor=outputNits(colorSettings.z.xxx);
    }
    if(fadeState.y>.5){
        float3 old=crossfadeFrame.Load(int3(int2(v.pos.xy),0)).rgb;
        if(colorSettings.y>.5)outColor=lerp(old,outColor,fadeState.x); // linear scRGB
        else if(options.y>.5){
            float3 mixed=lerp(pqDecode(old),pqDecode(outColor),fadeState.x);
            outColor=pq(mixed);
        }else{
            outColor=srgb(lerp(linearSrgb(old),linearSrgb(outColor),fadeState.x));
        }
    }
    return float4(outColor,1);
}
)";