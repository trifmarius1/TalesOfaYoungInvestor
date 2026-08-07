# Notify Bing/Yandex (IndexNow) about public URLs after deploy.
# Google does not use IndexNow — use Google Search Console for Google.
# Usage: powershell -File scripts/notify-search-engines.ps1

$ErrorActionPreference = "Stop"
$key = "ef9d2c823e31996dee57607d1be55f30"
$hostName = "talesofayounginvestor.com"
$keyLocation = "https://$hostName/$key.txt"
$urls = @(
  "https://$hostName/",
  "https://$hostName/crypto-latest.html",
  "https://$hostName/sp500-latest.html",
  "https://$hostName/tales-whitepaper.html",
  "https://$hostName/crypto-whitepapers.html",
  "https://$hostName/wall-street-sp500-history.html",
  "https://$hostName/sitemap.html",
  "https://$hostName/sitemap.xml",
  "https://$hostName/robots.txt"
)

$bodyObj = @{
  host        = $hostName
  key         = $key
  keyLocation = $keyLocation
  urlList     = $urls
}
$json = $bodyObj | ConvertTo-Json -Compress
$endpoints = @(
  "https://api.indexnow.org/indexnow",
  "https://www.bing.com/indexnow",
  "https://yandex.com/indexnow"
)

Write-Host "IndexNow key file check..."
try {
  $k = Invoke-WebRequest -Uri $keyLocation -UseBasicParsing -TimeoutSec 20
  Write-Host "Key file HTTP $($k.StatusCode) body=$($k.Content.Trim())"
} catch {
  Write-Host "WARNING: key file not reachable yet: $($_.Exception.Message)"
}

foreach ($ep in $endpoints) {
  try {
    $resp = Invoke-WebRequest -Method POST -Uri $ep -Body $json -ContentType "application/json; charset=utf-8" -UseBasicParsing -TimeoutSec 30
    Write-Host "OK $ep -> HTTP $($resp.StatusCode)"
  } catch {
    $code = $null
    if ($_.Exception.Response) { $code = [int]$_.Exception.Response.StatusCode }
    # 200/202 accepted; 422 may mean key not found yet; 429 rate limit
    Write-Host "NOTE $ep -> $code $($_.Exception.Message)"
  }
}

Write-Host ""
Write-Host "Google: add the property in Search Console and submit sitemap:"
Write-Host "  https://search.google.com/search-console"
Write-Host "  Sitemap: https://$hostName/sitemap.xml"
Write-Host "Bing Webmaster: https://www.bing.com/webmasters (Yahoo uses Bing index)"
