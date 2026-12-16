using UnrealBuildTool;
public class TorridEditorTarget : TargetRules
{
    public TorridEditorTarget(TargetInfo target) : base(target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("Torrid");
    }
}
