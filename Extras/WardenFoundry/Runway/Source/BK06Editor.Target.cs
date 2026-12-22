using UnrealBuildTool;
public class BK06EditorTarget : TargetRules
{
    public BK06EditorTarget(TargetInfo target) : base(target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("BK06");
    }
}
