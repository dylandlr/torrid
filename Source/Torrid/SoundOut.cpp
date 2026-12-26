// Whether Windows plays through headphones. Panning between two speakers suits both, but only headphones can carry the tiny
// difference in time between the ears, so TideAudio.cpp asks here before it uses that.
#include "SoundOut.h"
#if PLATFORM_WINDOWS
#include "Async/Async.h"
#include "HAL/PlatformTime.h"
#include "Windows/AllowWindowsPlatformTypes.h"
#include "Windows/WindowsHWrapper.h"
#include <mmdeviceapi.h>
#include <atomic>
#ifdef small
#undef small
#endif
namespace SoundOut
{
    // 3 headphones, 5 a headset, 1 speakers, 9 a screen. -1 when Windows doesn't say.
    static int Form()
    {
        int Found=-1;
        const HRESULT Begun=::CoInitializeEx(nullptr,COINIT_MULTITHREADED);
        IMMDeviceEnumerator* List=nullptr;
        if(SUCCEEDED(::CoCreateInstance(__uuidof(MMDeviceEnumerator),nullptr,CLSCTX_ALL,__uuidof(IMMDeviceEnumerator),reinterpret_cast<void**>(&List))))
        {
            IMMDevice* Device=nullptr;
            if(SUCCEEDED(List->GetDefaultAudioEndpoint(eRender,eConsole,&Device)))
            {
                IPropertyStore* Store=nullptr;
                if(SUCCEEDED(Device->OpenPropertyStore(STGM_READ,&Store)))
                {
                    // PKEY_AudioEndpoint_FormFactor, written out so that nothing more has to be linked.
                    const PROPERTYKEY Key={{0x1da5d803,0xd492,0x4edd,{0x8c,0x23,0xe0,0xc0,0xff,0xee,0x7f,0x0e}},0};
                    PROPVARIANT Value;
                    FMemory::Memzero(&Value,sizeof(Value));
                    if(SUCCEEDED(Store->GetValue(Key,&Value)) && Value.vt==VT_UI4)Found=int(Value.ulVal);
                    // A stream to another computer (Sunshine, Steam) plays into a stand-in device here. What is on the other end can't be seen.
                    const PROPERTYKEY Title={{0xa45c254e,0xdf1c,0x4efd,{0x80,0x20,0x67,0xd1,0x46,0xa8,0x50,0xe0}},14};
                    FMemory::Memzero(&Value,sizeof(Value));
                    if(SUCCEEDED(Store->GetValue(Title,&Value)) && Value.vt==VT_LPWSTR && Value.pwszVal)
                    {
                        const FString Name(Value.pwszVal);
                        if(Name.Contains(TEXT("Streaming")) || Name.Contains(TEXT("Virtual")) || Name.Contains(TEXT("Remote")))Found=-1;
                        ::CoTaskMemFree(Value.pwszVal);
                    }
                    Store->Release();
                }
                Device->Release();
            }
            List->Release();
        }
        if(SUCCEEDED(Begun))::CoUninitialize();
        return Found;
    }
}
#include "Windows/HideWindowsPlatformTypes.h"
bool SoundOut::OnHeadphones()
{
    // Asked on another thread every three seconds, so plugging a headset in is noticed and no frame waits for Windows.
    static std::atomic<int> Known{-2};
    static std::atomic<bool> Asking{false};
    static double Due=0.;
    const double Now=FPlatformTime::Seconds();
    if(Known.load()==-2){Due=Now+3.;Known=Form();}
    else if(Now>=Due && !Asking.exchange(true))
    {
        Due=Now+3.;
        Async(EAsyncExecution::ThreadPool,[]
        {
            Known=Form();
            Asking=false;
        });
    }
    const int Is=Known.load();
    return Is==3 || Is==5;
}
#else
bool SoundOut::OnHeadphones(){return false;}
#endif
