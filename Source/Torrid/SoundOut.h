#pragma once
#include "CoreMinimal.h"
namespace SoundOut
{
    // Game thread only. False when Windows doesn't say, because panning works on headphones too.
    bool OnHeadphones();
}
