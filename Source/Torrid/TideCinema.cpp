#include "TideCinema.h"

#include "Async/Async.h"
#include "Engine/Texture2D.h"
#include "HAL/FileManager.h"
#include "IImageWrapperModule.h"
#include "ImageCore.h"
#include "Misc/Paths.h"
#include "Misc/ScopeLock.h"
#include "Modules/ModuleManager.h"
#include "RHITypes.h"
#include "Serialization/Archive.h"
#include <atomic>

namespace TideFilm
{
    // See Tools/movies.py. Absolute offsets also allow a seek after a hitch.
    constexpr uint32 Magic = 0x314C4552; // REL1
    constexpr uint32 Width = 1920;
    constexpr uint32 Height = 1080;
    constexpr uint32 FPS = 24;
    constexpr uint32 HeaderBytes = 20;
    constexpr int32 Ahead = 3;
    using FPixels = TSharedPtr<FImage, ESPMode::ThreadSafe>;

    // No game objects are referenced by decode jobs. A retired reader remains
    // alive just long enough to let already-running reads finish safely.
    struct FReader
    {
        TUniquePtr<FArchive> File;
        TArray<uint32> Offsets;
        FCriticalSection FileLock;
        std::atomic<bool> Cancelled{false};
        IImageWrapperModule* Decoder = nullptr;

        bool Open(const FString& Path)
        {
            File.Reset(IFileManager::Get().CreateFileReader(*Path));
            if (!File)
            {
                return false;
            }

            const int64 Size = File->TotalSize();
            if (Size < HeaderBytes + 8 || Size > 1200000000)
            {
                return false;
            }
            uint32 Tag = 0, W = 0, H = 0, Rate = 0, Count = 0;
            *File << Tag << W << H << Rate << Count;
            if (File->IsError() || Tag != Magic || W != Width || H != Height ||
                Rate != FPS || Count == 0 || Count > 180 * FPS)
            {
                return false;
            }

            const int64 Table = Size - static_cast<int64>((Count + 1) * sizeof(uint32));
            if (Table < HeaderBytes)
            {
                return false;
            }
            File->Seek(Table);
            Offsets.SetNumUninitialized(static_cast<int32>(Count + 1));
            for (uint32& Offset : Offsets)
            {
                *File << Offset;
            }
            if (File->IsError() || Offsets[0] != HeaderBytes || Offsets.Last() != Table)
            {
                return false;
            }
            for (int32 I = 1; I < Offsets.Num(); ++I)
            {
                const int64 Bytes = static_cast<int64>(Offsets[I]) - Offsets[I - 1];
                if (Bytes < 4 || Bytes > 8 * 1024 * 1024)
                {
                    return false;
                }
            }
            Decoder = FModuleManager::LoadModulePtr<IImageWrapperModule>(TEXT("ImageWrapper"));
            return Decoder != nullptr;
        }

        FPixels Decode(int32 Index)
        {
            TArray<uint8> JPEG;
            {
                // Only seek and read share state. Independent JPEGs decompress
                // concurrently and include no inter-frame reference dependencies.
                FScopeLock Lock(&FileLock);
                if (Cancelled.load())
                {
                    return nullptr;
                }
                const uint32 Start = Offsets[Index];
                JPEG.SetNumUninitialized(static_cast<int32>(Offsets[Index + 1] - Start));
                File->Seek(Start);
                File->Serialize(JPEG.GetData(), JPEG.Num());
                if (File->IsError())
                {
                    return nullptr;
                }
            }

            if (Cancelled.load() || JPEG[0] != 0xFF || JPEG[1] != 0xD8 ||
                JPEG.Last(1) != 0xFF || JPEG.Last() != 0xD9)
            {
                return nullptr;
            }
            auto Pixels = MakeShared<FImage, ESPMode::ThreadSafe>();
            if (!Decoder->DecompressImage(JPEG.GetData(), JPEG.Num(), *Pixels) ||
                Pixels->SizeX != static_cast<int32>(Width) || Pixels->SizeY != static_cast<int32>(Height) ||
                Pixels->NumSlices != 1 || Pixels->Format != ERawImageFormat::BGRA8 ||
                Pixels->RawData.Num() != Width * Height * 4)
            {
                return nullptr;
            }
            return Pixels;
        }
    };
}

struct FTidePlayback
{
    TSharedRef<TideFilm::FReader, ESPMode::ThreadSafe> Reader = MakeShared<TideFilm::FReader, ESPMode::ThreadSafe>();
    TArray<TFuture<TideFilm::FPixels>> Pending;
    FString Clip;
    int64 FirstPending = 0;
    double Seconds = 0.0;
    bool bLoop = false;
    bool bPresented = false;

    int32 Count() const { return Reader->Offsets.Num() - 1; }

    void Prefetch()
    {
        while (Pending.Num() < TideFilm::Ahead)
        {
            const int64 Next = FirstPending + Pending.Num();
            if (!bLoop && Next >= Count())
            {
                break;
            }
            const int32 Index = static_cast<int32>(Next % Count());
            Pending.Emplace(Async(EAsyncExecution::ThreadPool, [Source = Reader, Index]()
            {
                return Source->Decode(Index);
            }));
        }
    }
};

UTideCinema::UTideCinema()
{
    PrimaryComponentTick.bCanEverTick = true;
    PrimaryComponentTick.bStartWithTickEnabled = false;
}

bool UTideCinema::Play(const FString& Name, bool bLoop)
{
    Stop();
    if (Name.IsEmpty() || FPaths::GetCleanFilename(Name) != Name || Name.Contains(TEXT(":")))
    {
        return false;
    }

    const FString Path = FPaths::ProjectContentDir() / TEXT("Film") / (Name + TEXT(".reel"));
    if (!FPaths::FileExists(Path))
    {
        return false;
    }

    auto Cut = MakeShared<FTidePlayback>();
    if (!Cut->Reader->Open(Path))
    {
        UE_LOG(LogTemp, Warning, TEXT("TORRID REEL invalid index or missing decoder for %s"), *Name);
        return false;
    }
    Cut->Clip = Name;
    Cut->bLoop = bLoop;
    Cut->Prefetch();

    // One mip, one allocation for the entire clip. Prepare the resource while
    // the first frames are decoding. GetFrame hides it until the first upload.
    Surface = UTexture2D::CreateTransient(TideFilm::Width, TideFilm::Height, PF_B8G8R8A8);
    if (!Surface)
    {
        Cut->Reader->Cancelled.store(true);
        return false;
    }
    Surface->NeverStream = true;
    Surface->SRGB = true;
    Surface->Filter = TF_Bilinear;
    Surface->AddressX = TA_Clamp;
    Surface->AddressY = TA_Clamp;
    Surface->UpdateResource();
    Playback = Cut;
    SetComponentTickEnabled(true);
    return true;
}

void UTideCinema::TickComponent(float DeltaTime, ELevelTick TickType,
                                FActorComponentTickFunction* ThisTickFunction)
{
    Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
    if (!Playback)
    {
        return;
    }
    FTidePlayback& Cut = *Playback;
    if (Cut.bPresented)
    {
        Cut.Seconds += DeltaTime;
    }
    const int64 Wanted = static_cast<int64>(Cut.Seconds * TideFilm::FPS);
    if (!Cut.bLoop && Wanted >= Cut.Count())
    {
        Stop();
        return;
    }

    // Never wait on the game thread. During a hitch, present only the newest
    // due frame and seek the prefetch window to the current presentation time.
    TideFilm::FPixels Pixels;
    while (!Cut.Pending.IsEmpty() && Cut.FirstPending <= Wanted && Cut.Pending[0].IsReady())
    {
        Pixels = Cut.Pending[0].Consume();
        Cut.Pending.RemoveAt(0, 1, EAllowShrinking::No);
        if (!Pixels)
        {
            UE_LOG(LogTemp, Warning, TEXT("TORRID REEL decode failed for %s at %d"),
                   *Cut.Clip, static_cast<int32>(Cut.FirstPending % Cut.Count()));
            Stop();
            return;
        }
        ++Cut.FirstPending;
    }
    if (!Pixels)
    {
        return;
    }
    if (Cut.Pending.IsEmpty() && Cut.FirstPending < Wanted)
    {
        Cut.FirstPending = Wanted;
    }
    Cut.Prefetch();

    // The region and decoded pixels must outlive the render and RHI commands,
    // including the case where the user skips the clip on this same tick.
    static const FUpdateTextureRegion2D Region(0, 0, 0, 0, TideFilm::Width, TideFilm::Height);
    Surface->UpdateTextureRegions(0, 1, &Region, TideFilm::Width * 4, 4, Pixels->RawData.GetData(),
        [KeepAlive = Pixels](uint8*, const FUpdateTextureRegion2D*) mutable
        {
            KeepAlive.Reset();
        });
    if (!Cut.bPresented)
    {
        Cut.bPresented = true;
        UE_LOG(LogTemp, Display, TEXT("TORRID REEL %s presenting %d frames at 24 fps"), *Cut.Clip, Cut.Count());
    }
}

bool UTideCinema::IsPlaying() const
{
    return Playback.IsValid();
}

UTexture2D* UTideCinema::GetFrame() const
{
    return Playback && Playback->bPresented ? Surface.Get() : nullptr;
}

void UTideCinema::Stop()
{
    SetComponentTickEnabled(false);
    if (Playback)
    {
        Playback->Reader->Cancelled.store(true);
        Playback.Reset();
    }
    Surface = nullptr;
}

void UTideCinema::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    Stop();
    Super::EndPlay(EndPlayReason);
}
