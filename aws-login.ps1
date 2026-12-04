# aws-login.ps1 — One script to rule them all
# Copy credentials from any AWS portal tile, then run this.
# Auto-detects the account and merges the profile.

$ErrorActionPreference = 'Stop'

$map = @{
    '304507007699' = '304507007699_AWSPowerUserAccess'
    '220065406231' = '220065406231_pdr-nyec-program-team-PROD'
    '696923547046' = '696923547046_PDR-QA'
    '127218178817' = '127218178817_HIPAA-QA'
}
$labels = @{
    '304507007699' = 'Sandbox'
    '220065406231' = 'PDR-Prod'
    '696923547046' = 'PDR-QA'
    '127218178817' = 'HIPAA-QA'
}

# ---- Read clipboard ----
Write-Host "[1] Reading clipboard..." -ForegroundColor DarkGray
$c = Get-Clipboard -Raw
if ([string]::IsNullOrWhiteSpace($c)) {
    Write-Host "Clipboard is empty. Copy credentials from the AWS portal first." -ForegroundColor Red
    Read-Host "Press Enter"; exit 1
}
Write-Host "    Clipboard: $($c.Length) chars" -ForegroundColor DarkGray

# ---- Parse keys ----
Write-Host "[2] Parsing keys..." -ForegroundColor DarkGray
function Grab($names) {
    foreach ($n in $names) {
        $m = [regex]::Match($c, "(?im)^(?:export\s+)?${n}\s*=\s*`"?([^`"\r\n]+?)`"?\s*$")
        if ($m.Success) { return $m.Groups[1].Value.Trim() }
    }
    return ''
}
$ak = Grab @('AWS_ACCESS_KEY_ID', 'aws_access_key_id')
$sk = Grab @('AWS_SECRET_ACCESS_KEY', 'aws_secret_access_key')
$st = Grab @('AWS_SESSION_TOKEN', 'aws_session_token')

Write-Host "    Access key: $(if($ak){"YES ($($ak.Substring(0,8))...)"}else{'NO'})" -ForegroundColor DarkGray
Write-Host "    Secret key: $(if($sk){'YES'}else{'NO'})" -ForegroundColor DarkGray
Write-Host "    Session token: $(if($st){"YES ($($st.Length) chars)"}else{'NO'})" -ForegroundColor DarkGray

if (-not $ak -or -not $sk -or -not $st) {
    Write-Host "Could not find all three keys on the clipboard." -ForegroundColor Red
    Read-Host "Press Enter"; exit 1
}

# ---- INI file helpers ----
# These parse the file into an ordered list of (header, body) pairs,
# replace/add the target section, and write back cleanly.

$nl = "`n"
$enc = New-Object System.Text.UTF8Encoding($false)

function ParseIni($file) {
    # Returns a list of @{header; body} in order
    $sections = [System.Collections.ArrayList]::new()
    if (-not (Test-Path $file)) { return $sections }
    $text = [System.IO.File]::ReadAllText($file)
    $lines = $text -split "`r?`n"
    $curHeader = $null
    $curBody = [System.Collections.ArrayList]::new()
    foreach ($line in $lines) {
        if ($line -match '^\[(.+)\]\s*$') {
            if ($null -ne $curHeader) {
                [void]$sections.Add(@{ header = $curHeader; body = ($curBody -join $nl).Trim() })
            }
            $curHeader = $Matches[1]
            $curBody = [System.Collections.ArrayList]::new()
        } elseif ($null -ne $curHeader) {
            [void]$curBody.Add($line)
        }
        # Lines before first header are dropped (shouldn't exist in valid files)
    }
    if ($null -ne $curHeader) {
        [void]$sections.Add(@{ header = $curHeader; body = ($curBody -join $nl).Trim() })
    }
    return $sections
}

function WriteIni($file, $sections) {
    $parts = @()
    foreach ($s in $sections) {
        $parts += "[$($s.header)]"
        if ($s.body) { $parts += $s.body }
        $parts += ""
    }
    $text = ($parts -join $nl).Trim() + $nl
    [System.IO.File]::WriteAllText($file, $text, $enc)
}

function SetSection($file, $header, $body) {
    Write-Host "    Writing [$header] in $(Split-Path $file -Leaf)" -ForegroundColor DarkGray
    $sections = ParseIni $file
    # Remove existing section with this header
    $sections = [System.Collections.ArrayList]@($sections | Where-Object { $_.header -ne $header })
    # Add new section
    [void]$sections.Add(@{ header = $header; body = $body })
    WriteIni $file $sections
}

function RemoveSection($file, $header) {
    if (-not (Test-Path $file)) { return }
    $sections = ParseIni $file
    $sections = [System.Collections.ArrayList]@($sections | Where-Object { $_.header -ne $header })
    WriteIni $file $sections
}

# ---- Setup ----
$awsdir = Join-Path $env:USERPROFILE '.aws'
if (-not (Test-Path $awsdir)) { New-Item -ItemType Directory -Path $awsdir | Out-Null }
$credFile = Join-Path $awsdir 'credentials'
$cfgFile  = Join-Path $awsdir 'config'

# ---- Detect account via STS ----
Write-Host "[3] Detecting account..." -ForegroundColor DarkGray
$tmpProf = '_detect_tmp'
$credBody = "aws_access_key_id = $ak$nl" + "aws_secret_access_key = $sk$nl" + "aws_session_token = $st"
SetSection $credFile $tmpProf $credBody
SetSection $cfgFile "profile $tmpProf" "region = us-east-1"

$ErrorActionPreference = 'Continue'
$id = (& aws sts get-caller-identity --profile $tmpProf --output json 2>&1) | Out-String
$ErrorActionPreference = 'Stop'
Write-Host "    STS: $($id.Trim().Substring(0, [Math]::Min(120, $id.Trim().Length)))" -ForegroundColor DarkGray

# Clean up temp
RemoveSection $credFile $tmpProf
RemoveSection $cfgFile "profile $tmpProf"

# ---- Match account ----
$acct = ''
foreach ($key in $map.Keys) {
    if ($id -match $key) { $acct = $key; break }
}

if (-not $acct) {
    Write-Host "[4] Account: NOT DETECTED" -ForegroundColor Red
    if ($id -match 'ExpiredToken') {
        Write-Host "Token is already expired. Copy fresh keys." -ForegroundColor Red
    } else {
        Write-Host "STS said:" -ForegroundColor Red
        Write-Host $id
    }
    Read-Host "Press Enter"; exit 1
}

$profileName = $map[$acct]
$label = $labels[$acct]
Write-Host "[4] Account: $acct ($label)" -ForegroundColor Cyan

# ---- Write the real profile ----
Write-Host "[5] Writing profile..." -ForegroundColor DarkGray
SetSection $credFile $profileName $credBody
SetSection $cfgFile "profile $profileName" ("region = us-east-1" + $nl + "output = json")

Write-Host ""
Write-Host "  Account:  " -NoNewline; Write-Host "$acct ($label)" -ForegroundColor Cyan
Write-Host "  Profile:  " -NoNewline; Write-Host $profileName -ForegroundColor Green
Write-Host ""

# ---- Show all active profiles ----
Write-Host "  All profiles:" -ForegroundColor DarkGray
$ErrorActionPreference = 'Continue'
$allProfiles = (& aws configure list-profiles 2>&1) | Out-String
$allProfiles = $allProfiles.Trim() -split '[\r\n]+' | Where-Object { $_ -and $_ -ne '_detect_tmp' }
foreach ($p in $allProfiles) {
    $check = (& aws sts get-caller-identity --profile $p --output text 2>&1) | Out-String
    if ($check -match 'arn:aws') {
        $pLabel = ''
        foreach ($k in $labels.Keys) { if ($check -match $k) { $pLabel = $labels[$k]; break } }
        Write-Host "    OK  $p ($pLabel)" -ForegroundColor Green
    } else {
        Write-Host "    --  $p (expired)" -ForegroundColor DarkGray
    }
}
Write-Host ""
Read-Host "Press Enter to close"
