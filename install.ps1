#Requires -Version 5.1
<#
  install.ps1 -- copy skills from this repo into %USERPROFILE%\.claude\skills

  Usage:
    .\install.ps1                       install all skills
    .\install.ps1 douyin-turtle-video   install only the named skill(s)

  An existing skill with the same name is backed up to
  %USERPROFILE%\.claude\backups\skills-<timestamp>\ before being replaced.
  ASCII-only on purpose: Windows PowerShell 5.1 mis-decodes UTF-8 without a BOM.
#>
param([string[]]$Names)
$ErrorActionPreference = 'Stop'

$RepoRoot  = Split-Path -Parent $MyInvocation.MyCommand.Path
$Src       = Join-Path $RepoRoot 'skills'
$Dst       = Join-Path $HOME '.claude\skills'
$BackupDir = Join-Path $HOME ('.claude\backups\skills-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))

New-Item -ItemType Directory -Path $Dst -Force | Out-Null
$skills = Get-ChildItem $Src -Directory
if ($Names) { $skills = $skills | Where-Object { $Names -contains $_.Name } }
if (-not $skills) { Write-Warning 'no matching skills found'; exit 1 }

foreach ($s in $skills) {
    $to = Join-Path $Dst $s.Name
    if (Test-Path $to) {
        New-Item -ItemType Directory -Path $BackupDir -Force | Out-Null
        Copy-Item $to (Join-Path $BackupDir $s.Name) -Recurse -Force
        Remove-Item $to -Recurse -Force
        Write-Host "  backed up   $($s.Name)  ->  $BackupDir"
    }
    Copy-Item $s.FullName $to -Recurse -Force
    Write-Host "  installed   $($s.Name)"
}
Write-Host ''
Write-Host '  Done. Restart Claude Code to load the skills.'
