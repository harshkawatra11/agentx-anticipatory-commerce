# PASS or FAIL per check, for the local copy and the live deployment.
# powershell -ExecutionPolicy Bypass -File scripts\finals-check.ps1            (both)
# powershell -ExecutionPolicy Bypass -File scripts\finals-check.ps1 -Target local
param([ValidateSet("both", "local", "live")][string]$Target = "both")

$targets = @{
    local = "http://127.0.0.1:8080"
    live  = "https://agentx-api-71548078115.asia-south1.run.app"
}
if ($Target -ne "both") { $targets = @{ $Target = $targets[$Target] } }
$text = "show me black Urbanyx hooded sweatshirt XXL if you have it"
$script:failed = 0

function Test-Step($name, [scriptblock]$check) {
    try { if (& $check) { Write-Host "PASS  $name" } else { Write-Host "FAIL  $name"; $script:failed++ } }
    catch { Write-Host "FAIL  $name ($($_.Exception.Message))"; $script:failed++ }
}

foreach ($t in $targets.Keys) {
    $base = $targets[$t]
    Test-Step "$t health" { (Invoke-WebRequest "$base/health" -UseBasicParsing -TimeoutSec 30).StatusCode -eq 200 }
    Test-Step "$t request list" { (Invoke-WebRequest "$base/api/requests" -UseBasicParsing -TimeoutSec 30).StatusCode -eq 200 }
    foreach ($policy in "best", "strict") {
        Test-Step "$t trace ($policy) ends on the black Urbanyx hoodie P0657" {
            $body = @{ text = $text; policy = $policy } | ConvertTo-Json
            $r = Invoke-WebRequest "$base/api/trace" -Method Post -Body $body -ContentType "application/json" -UseBasicParsing -TimeoutSec 30
            $r.Content -match "P0657"
        }
    }
}
if ($Target -ne "local") {
    Test-Step "live web page" { (Invoke-WebRequest "https://agentx-anticipatory-commerce.vercel.app" -UseBasicParsing -TimeoutSec 30).StatusCode -eq 200 }
}
Write-Host "$script:failed failed"
exit $script:failed
