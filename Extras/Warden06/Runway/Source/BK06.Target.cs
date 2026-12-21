using UnrealBuildTool;
public class BK06Target : TargetRules
{
    public BK06Target(TargetInfo target) : base(target)
    {
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("BK06");
    }
}
