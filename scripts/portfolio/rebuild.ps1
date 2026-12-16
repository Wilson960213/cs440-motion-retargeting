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
        foreach($chapter in @('cartwheel','salsa','dual')){
            $clip=if($chapter -eq 'salsa'){'Salsa_Dancing'}else{'Cartwheel'}
            $opt=@('--clip',$clip,'--out',"$Source\$chapter",'--samples','32','--width','1920','--height','1080')
            if($chapter -eq 'dual'){$opt+='--dual'}
            Invoke-StudyRender 'cinematic' $opt
        }
        $opt=@('--rig','Soldier','--prop','chibi','--samples','32','--width','960','--height','1080')
        Invoke-StudyRender 'collision_still' ($opt+@('--out',$Source,'--motion','walk','--frame','6'))
        Invoke-StudyRender 'collision_still' ($opt+@('--out',"$Source\collision_seq",'--motion','walk','--start','1','--end','8'))
        Invoke-StudyRender 'collision_still' ($opt+@('--out',"$Source\collision_clean",'--motion','run','--frame','5'))
    }
    Invoke-CheckedProcess $Python @('scripts/portfolio/collision_plate.py',$Source,'results/portfolio/collision_highlight.png')
    Invoke-CheckedProcess $Python @('scripts/portfolio/collision_plate.py',"$Source\collision_clean",'results/portfolio/collision_clean_case.png')
    Invoke-CheckedProcess $Python @('scripts/portfolio/compose.py','--source',$Source)
} finally { Pop-Location }
