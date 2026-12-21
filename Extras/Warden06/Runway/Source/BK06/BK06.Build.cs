using UnrealBuildTool;
public class BK06 : ModuleRules
{
    public BK06(ReadOnlyTargetRules target) : base(target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new string[]{"Core","CoreUObject","Engine","InputCore","Json","RHI","RenderCore"});
    }
}
