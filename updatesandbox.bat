@echo off
REM ==========================================================================
REM  Refresh PDR-Prod (220065406231) credentials from the clipboard.
REM  MERGES into ~/.aws/credentials and config — does NOT wipe other profiles.
REM  Profile: 220065406231_pdr-nyec-program-team-PROD
REM ==========================================================================

powershell.exe -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ErrorActionPreference='Stop';" ^
  "$profileName='220065406231_pdr-nyec-program-team-PROD';" ^
  "$region='us-east-1';" ^
  "$expectedAccount='220065406231';" ^
  "" ^
  "$awsdir=Join-Path $env:USERPROFILE '.aws';" ^
  "if(-not(Test-Path $awsdir)){New-Item -ItemType Directory -Path $awsdir | Out-Null};" ^
  "$credFile=Join-Path $awsdir 'credentials';" ^
  "$cfgFile=Join-Path $awsdir 'config';" ^
  "" ^
  "$c=Get-Clipboard -Raw;" ^
  "if([string]::IsNullOrWhiteSpace($c)){Write-Host 'Clipboard is empty. Copy the credentials block first.' -ForegroundColor Red; exit 1};" ^
  "" ^
  "function Grab($names){foreach($n in $names){$m=[regex]::Match($c,'(?im)^(?:export\s+)?' + $n + '\s*=\s*\""?([^\""\r\n]+?)\""?\s*$'); if($m.Success){return $m.Groups[1].Value.Trim()}}; return ''};" ^
  "$ak=Grab(@('AWS_ACCESS_KEY_ID','aws_access_key_id'));" ^
  "$sk=Grab(@('AWS_SECRET_ACCESS_KEY','aws_secret_access_key'));" ^
  "$st=Grab(@('AWS_SESSION_TOKEN','aws_session_token'));" ^
  "if(-not $ak -or -not $sk -or -not $st){Write-Host 'Could not find all three keys on the clipboard.' -ForegroundColor Red; exit 1};" ^
  "" ^
  "function MergeProfile($file, $header, $body){" ^
  "  $nl=[char]10;" ^
  "  $existing='';" ^
  "  if(Test-Path $file){$existing=[System.IO.File]::ReadAllText($file)};" ^
  "  $pattern='(?ms)^\[' + [regex]::Escape($header) + '\].*?(?=^\[|$)';" ^
  "  $existing=[regex]::Replace($existing, $pattern, '').Trim();" ^
  "  $newBlock='['+$header+']'+$nl+$body;" ^
  "  $final=($existing+$nl+$nl+$newBlock).Trim()+$nl;" ^
  "  $enc=New-Object System.Text.UTF8Encoding($false);" ^
  "  [System.IO.File]::WriteAllText($file,$final,$enc);" ^
  "};" ^
  "" ^
  "$nl=[char]10;" ^
  "MergeProfile $credFile $profileName ('aws_access_key_id = '+$ak+$nl+'aws_secret_access_key = '+$sk+$nl+'aws_session_token = '+$st+$nl);" ^
  "MergeProfile $cfgFile ('profile '+$profileName) ('region = '+$region+$nl+'output = json'+$nl);" ^
  "" ^
  "Write-Host 'Updated profile: ' -NoNewline; Write-Host $profileName -ForegroundColor Cyan;" ^
  "$ErrorActionPreference='Continue';" ^
  "$id=(& cmd /c ('aws sts get-caller-identity --profile '+$profileName+' 2>&1') | Out-String);" ^
  "if($id -match 'ExpiredToken'){Write-Host 'FAIL: token is already expired.' -ForegroundColor Red; exit 1}" ^
  "elseif($id -match $expectedAccount){Write-Host 'Verified: PDR-Prod (220065406231)' -ForegroundColor Green}" ^
  "else{Write-Host 'WARNING: could not verify account.' -ForegroundColor Yellow; Write-Host $id}"

if errorlevel 1 pause
