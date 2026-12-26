using UnrealBuildTool;
public class Torrid : ModuleRules
{
    public Torrid(ReadOnlyTargetRules target) : base(target)
    {
        // Explicit runtime allowlist. Keep source models, receipts and credentials out.
        if (target.Type == TargetType.Game && target.Configuration != UnrealTargetConfiguration.Shipping)
        {
            foreach (string file in new [] {"AshRow.study","Crick.study","Crick.pcm"})
                RuntimeDependencies.Add("$(ProjectDir)/Art/" + file, StagedFileType.UFS);

        }
        // Stage the original instrument artwork, keeping the private archive out of the game.
        RuntimeDependencies.Add("$(ProjectDir)/Docs/Interface/Case.png", StagedFileType.UFS);
        // Rig physics profiles: read at runtime by UTidePhysics in every configuration.
        RuntimeDependencies.Add("$(ProjectDir)/Config/TidePhysics.json", StagedFileType.UFS);
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new string[]{"Core","CoreUObject","Engine","InputCore","Json","ProceduralMeshComponent","Slate","SlateCore","ImageWrapper","ImageCore","RHI","RenderCore"});
        PrivateDependencyModuleNames.AddRange(new string[]{"AudioExtensions","HairStrandsCore","Niagara"});
    }
}
