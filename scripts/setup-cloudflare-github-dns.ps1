# Requires: Cloudflare API token with Zone:Read + DNS:Edit for talesofayounginvestor.com
# Create token: https://dash.cloudflare.com/profile/api-tokens
#   Use template "Edit zone DNS" → only this zone
#
# Usage (PowerShell):
#   $env:CLOUDFLARE_API_TOKEN = "your_token_here"
#   .\scripts\setup-cloudflare-github-dns.ps1
#
# Optional:
#   $env:CLOUDFLARE_ZONE_NAME = "talesofayounginvestor.com"

$ErrorActionPreference = "Stop"
$zoneName = if ($env:CLOUDFLARE_ZONE_NAME) { $env:CLOUDFLARE_ZONE_NAME } else { "talesofayounginvestor.com" }
$token = $env:CLOUDFLARE_API_TOKEN
if (-not $token) {
  Write-Host "ERROR: Set CLOUDFLARE_API_TOKEN first." -ForegroundColor Red
  Write-Host "Create a token at: https://dash.cloudflare.com/profile/api-tokens"
  Write-Host "Template: Edit zone DNS (only for $zoneName)"
  exit 1
}

$headers = @{
  "Authorization" = "Bearer $token"
  "Content-Type"  = "application/json"
}

function Invoke-CfApi {
  param([string]$Method, [string]$Path, $Body = $null)
  $uri = "https://api.cloudflare.com/client/v4$Path"
  if ($null -eq $Body) {
    return Invoke-RestMethod -Method $Method -Uri $uri -Headers $headers
  }
  $json = $Body | ConvertTo-Json -Depth 6 -Compress
  return Invoke-RestMethod -Method $Method -Uri $uri -Headers $headers -Body $json
}

Write-Host "Looking up zone: $zoneName ..."
$zones = Invoke-CfApi -Method GET -Path "/zones?name=$zoneName"
if (-not $zones.success -or $zones.result.Count -lt 1) {
  Write-Host "Zone not found for $zoneName. Is the domain in this Cloudflare account?" -ForegroundColor Red
  exit 1
}
$zoneId = $zones.result[0].id
Write-Host "Zone ID: $zoneId"

# Desired records for GitHub Pages (DNS only / grey cloud = proxied:false)
$desired = @(
  @{ type = "A";     name = $zoneName; content = "185.199.108.153"; proxied = $false },
  @{ type = "A";     name = $zoneName; content = "185.199.109.153"; proxied = $false },
  @{ type = "A";     name = $zoneName; content = "185.199.110.153"; proxied = $false },
  @{ type = "A";     name = $zoneName; content = "185.199.111.153"; proxied = $false },
  @{ type = "AAAA";  name = $zoneName; content = "2606:50c0:8000::153"; proxied = $false },
  @{ type = "AAAA";  name = $zoneName; content = "2606:50c0:8001::153"; proxied = $false },
  @{ type = "AAAA";  name = $zoneName; content = "2606:50c0:8002::153"; proxied = $false },
  @{ type = "AAAA";  name = $zoneName; content = "2606:50c0:8003::153"; proxied = $false },
  @{ type = "CNAME"; name = "www.$zoneName"; content = "trifmarius1.github.io"; proxied = $false }
)

Write-Host "Fetching existing DNS records..."
$existing = Invoke-CfApi -Method GET -Path "/zones/$zoneId/dns_records?per_page=100"
$records = @($existing.result)

function Find-Record {
  param($Type, $Name, $Content)
  foreach ($r in $records) {
    if ($r.type -eq $Type -and $r.name -eq $Name -and $r.content -eq $Content) { return $r }
  }
  return $null
}

# Remove conflicting apex A/AAAA and www CNAME that are NOT our GitHub targets
$githubA = @("185.199.108.153","185.199.109.153","185.199.110.153","185.199.111.153")
$githubAAAA = @("2606:50c0:8000::153","2606:50c0:8001::153","2606:50c0:8002::153","2606:50c0:8003::153")
$wwwName = "www.$zoneName"

foreach ($r in $records) {
  $remove = $false
  if ($r.name -eq $zoneName -and $r.type -eq "A" -and ($githubA -notcontains $r.content)) { $remove = $true }
  if ($r.name -eq $zoneName -and $r.type -eq "AAAA" -and ($githubAAAA -notcontains $r.content)) { $remove = $true }
  if ($r.name -eq $wwwName -and $r.type -eq "CNAME" -and $r.content -ne "trifmarius1.github.io") { $remove = $true }
  # Cloudflare parking / default pages sometimes use these
  if ($r.name -eq $zoneName -and $r.type -eq "CNAME") { $remove = $true }

  if ($remove) {
    Write-Host "Removing conflicting $($r.type) $($r.name) -> $($r.content)"
    Invoke-CfApi -Method DELETE -Path "/zones/$zoneId/dns_records/$($r.id)" | Out-Null
  }
}

# Refresh list after deletes
$existing = Invoke-CfApi -Method GET -Path "/zones/$zoneId/dns_records?per_page=100"
$records = @($existing.result)

foreach ($d in $desired) {
  $found = Find-Record -Type $d.type -Name $d.name -Content $d.content
  if ($found) {
    if ($found.proxied -ne $d.proxied) {
      Write-Host "Updating proxy off for $($d.type) $($d.name) $($d.content)"
      Invoke-CfApi -Method PUT -Path "/zones/$zoneId/dns_records/$($found.id)" -Body @{
        type = $d.type; name = $d.name; content = $d.content; proxied = $d.proxied; ttl = 1
      } | Out-Null
    } else {
      Write-Host "OK exists: $($d.type) $($d.name) -> $($d.content)"
    }
  } else {
    Write-Host "Creating: $($d.type) $($d.name) -> $($d.content)"
    Invoke-CfApi -Method POST -Path "/zones/$zoneId/dns_records" -Body @{
      type = $d.type; name = $d.name; content = $d.content; proxied = $d.proxied; ttl = 1
    } | Out-Null
  }
}

Write-Host ""
Write-Host "Done. DNS points to GitHub Pages (DNS only / grey cloud)." -ForegroundColor Green
Write-Host "Wait 5-30 minutes, then open https://$zoneName"
Write-Host "Then in GitHub: Settings → Pages → enable Enforce HTTPS when available."
Write-Host "You can revoke the API token after this if you want."
