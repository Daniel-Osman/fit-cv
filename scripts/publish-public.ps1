# Thin wrapper for publish-public.py (dual-publish export engine).
# Default is dry-run; -Push is passed through only in approved runs.
param([switch]$Push, [switch]$NoVerify)
$ErrorActionPreference = 'Stop'
$script = Join-Path $PSScriptRoot 'publish-public.py'
$engineArgs = @()
if ($Push) { $engineArgs += '--push' }
if ($NoVerify) { $engineArgs += '--no-verify' }
& python $script @engineArgs
exit $LASTEXITCODE
