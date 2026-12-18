# Download a pinned open-weight story model once and serve it on 127.0.0.1:8080 for
# Tools/storygen/draft.py --provider local. Nothing here is paid or networked after the download.
#   Tools\StoryLocal.ps1                 # default model, all layers on the RTX 5070
#   Tools\StoryLocal.ps1 -Model ministral3-14b
#   Tools\StoryLocal.ps1 -Fit            # editor open: let llama.cpp keep only what fits in free VRAM
# Needs llama-server on PATH (winget install llama.cpp) or $env:LLAMA_SERVER pointing at it.
param(
    [ValidateSet("qwen35-9b","ministral3-14b","llama31-8b")][string]$Model = "qwen35-9b",
    [int]$Context = 16384,
    [int]$Port = 8080,
    [switch]$Fit,
    [switch]$DownloadOnly
)
$ErrorActionPreference = 'Stop'
# Repo, file, SHA-256 (matches the Hub's X-Linked-ETag), licence.
$Models = @{
    "qwen35-9b"      = @("unsloth/Qwen3.5-9B-GGUF", "Qwen3.5-9B-Q4_K_M.gguf", "03b74727a860a56338e042c4420bb3f04b2fec5734175f4cb9fa853daf52b7e8", "Apache-2.0")
    "ministral3-14b" = @("mistralai/Ministral-3-14B-Instruct-2512-GGUF", "Ministral-3-14B-Instruct-2512-Q4_K_M.gguf", "824e0f3373e69b84f2cae46fdcb9bd1ebc6ab3bfc7acc125d818b7b8178cc613", "Apache-2.0")
    "llama31-8b"     = @("bartowski/Meta-Llama-3.1-8B-Instruct-GGUF", "Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf", "7b064f5842bf9532c91456deda288a1b672397a54fa729aa665952863033557c", "Llama 3.1 Community")
}
$Repo, $File, $Sha, $Licence = $Models[$Model]
$Dir = if ($env:TORRID_MODELS) { $env:TORRID_MODELS } else { Join-Path $env:LOCALAPPDATA "Torrid\Models" }
New-Item -ItemType Directory -Force -Path $Dir | Out-Null
$Path = Join-Path $Dir $File
if (!(Test-Path $Path)) {
    Write-Host "Downloading $File ($Licence) from Hugging Face to $Dir"
    curl.exe -L --fail -C - -o "$Path.part" "https://huggingface.co/$Repo/resolve/main/$File"
    if ($LASTEXITCODE) { throw "Download failed" }
    Move-Item "$Path.part" $Path
}
$Got = (Get-FileHash -Algorithm SHA256 $Path).Hash.ToLower()
if ($Got -ne $Sha) { Remove-Item $Path; throw "Checksum mismatch for $File. Deleted it; run again." }
Write-Host "Verified $File"
if ($DownloadOnly) { return }
$Server = if ($env:LLAMA_SERVER) { $env:LLAMA_SERVER } else { (Get-Command llama-server -ErrorAction Stop).Source }
$Args = @("-m", "`"$Path`"", "-c", $Context, "--host", "127.0.0.1", "--port", $Port, "--jinja", "-np", "1")
if ($Fit) { $Args += @("-fit", "on") } else { $Args += @("-ngl", "99") }
# Qwen 3.5 thinks by default; story drafts want the answer only.
if ($Model -like "qwen*") { $Args += @("--reasoning", "off") }
Write-Host "Serving $Model on http://127.0.0.1:$Port/v1  (Ctrl+C to stop)"
& $Server @Args
