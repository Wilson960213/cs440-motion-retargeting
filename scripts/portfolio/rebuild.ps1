#Requires -Version 5.1
param(
 [Parameter(Mandatory=$true)][string]$Python,
 [Parameter(Mandatory=$true)][string]$Blender,
 [Parameter(Mandatory=$true)][string]$Source,
 [switch]$ReuseFrames
)
$ErrorActionPreference='Stop'
$Source=[IO.Path]::GetFullPath($Source)
function Invoke-CheckedProcess([string]$Program, [string[]]$Parameters) {
    & $Program @Parameters
    if ($LASTEXITCODE -ne 0) { throw "Failed with $LASTEXITCODE at $Program $Parameters" }
}
function Invoke-StudyRender([string]$File, [string[]]$Options) {
    Invoke-CheckedProcess $Blender (@('-b','--factory-startup','--python-exit-code','1','--python',"scripts/portfolio/$File.py",'--')+$Options)
}
Push-Location (Join-Path $PSScriptRoot '../..')
try {
    if (!$ReuseFrames) {
        Invoke-StudyRender 'cinematic' @('--clip','Salsa_Dancing','--out',"$Source\salsa",'--samples','32','--width','1920','--height','1080')
        Invoke-StudyRender 'avatar_variants' @("$Source\dances")
        Invoke-StudyRender 'avatar_variants' @("$Source\solo",'--solo')
        Invoke-StudyRender 'avatar_variants' @("$Source\hook",'--clip','Gangnam_Style','--first','18','--last','137')
        Invoke-StudyRender 'avatar_variants' @("$Source\shoesPair",'--shoes','--pick','70','--last','150')
        Invoke-StudyRender 'avatar_variants' @("$Source\hero",'--clip','Gangnam_Style','--first','18','--last','137','--pick','113','--cover')
    }
    New-Item -ItemType Directory -Force "$Source/art" | Out-Null
    Copy-Item -LiteralPath "$Source/hero/0113.png" -Destination "$Source/art/hero.png"
    Copy-Item -LiteralPath "$Source/shoesPair/0070.png" -Destination "$Source/art/shoePair.png"
    Invoke-CheckedProcess $Python @('scripts/portfolio/transfer.py',$Source)
} finally { Pop-Location }
