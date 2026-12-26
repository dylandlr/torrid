#pragma once
// Gives EarModel.h to Unreal's mixer as a spatialization plugin. Called by the game's module, before the first audio device starts.
namespace EarPlugin
{
    void Register();
    void Unregister();
}
