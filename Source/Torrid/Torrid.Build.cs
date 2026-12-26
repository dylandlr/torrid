using System.Diagnostics;
using System.IO;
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
        PrivateDependencyModuleNames.AddRange(new string[]{"HairStrandsCore","Niagara"});
        WriteBuildSha();
    }
    // The commit the module is built from, for the test logs (PorterBlock.inl), as TORRID_BUILD_SHA in a generated
    // header under Intermediate/BuildSha: the full sha from git, "+dirty" when Source differs from it, "unknown" with
    // no git. Only these rules write it, and UnrealBuildTool runs them only when its makefile is out of date, so the
    // checkout's HEAD and reflog are listed as dependencies: a commit, checkout or reset runs them again. A source
    // edit alone does not, so "+dirty" can be stale; the Python driver records the tree it runs on as well.
    void WriteBuildSha()
    {
        string Sha = "unknown";
        string Head = Git("rev-parse HEAD");
        if (Head != null && Head.Length == 40)
        {
            Sha = Head;
            string Changes = Git("--no-optional-locks status --porcelain -- :/Source");
            if (Changes == null) Sha += "+unread";
            else if (Changes.Length > 0) Sha += "+dirty";
            string GitDir = Git("rev-parse --absolute-git-dir");
            if (GitDir != null)
                foreach (string Moves in new [] {Path.Combine(GitDir, "HEAD"), Path.Combine(GitDir, "logs", "HEAD")})
                    if (File.Exists(Moves)) ExternalDependencies.Add(Moves);
        }
        string Folder = Path.GetFullPath(Path.Combine(ModuleDirectory, "..", "..", "Intermediate", "BuildSha"));
        string Header = Path.Combine(Folder, "TorridBuildSha.h");
        string Text = "#pragma once\n#define TORRID_BUILD_SHA TEXT(\"" + Sha + "\")\n";
        Directory.CreateDirectory(Folder);
        // Rewritten only when it changes, so an unchanged commit recompiles nothing.
        if (!File.Exists(Header) || File.ReadAllText(Header) != Text) File.WriteAllText(Header, Text);
        PrivateIncludePaths.Add(Folder);
    }
    // One git command in the module's folder: its trimmed output, or null if git is missing or fails. Its error
    // stream is drained as it comes, so a long warning cannot fill the pipe while its output is being read.
    string Git(string Arguments)
    {
        try
        {
            var Start = new ProcessStartInfo("git", Arguments) {WorkingDirectory = ModuleDirectory, RedirectStandardOutput = true, RedirectStandardError = true, UseShellExecute = false, CreateNoWindow = true};
            using (System.Diagnostics.Process Run = System.Diagnostics.Process.Start(Start))
            {
                Run.ErrorDataReceived += (Sender, Line) => {};
                Run.BeginErrorReadLine();
                string Out = Run.StandardOutput.ReadToEnd();
                Run.WaitForExit();
                return Run.ExitCode == 0 ? Out.Trim() : null;
            }
        }
        catch (System.Exception)
        {
            return null;
        }
    }
}
