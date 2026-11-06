<#
.SYNOPSIS
  Upload documents + index to Cloud Storage, build the image with Cloud Build,
  push it to Artifact Registry, deploy to Cloud Run, then test the live URL.

.EXAMPLE
  # from the project root, after setup_gcp.ps1 and `python -m src.ingest`
  .\deploy\deploy.ps1 -ProjectId my-rag-project

.EXAMPLE
  .\deploy\deploy.ps1 -ProjectId my-rag-project -SkipBuild      # only new index/settings
  .\deploy\deploy.ps1 -ProjectId my-rag-project -SkipUpload     # only new code
#>
param(
    [Parameter(Mandatory = $true)][string]$ProjectId,
    [string]$Region = "northamerica-northeast1",
    [string]$Bucket = "",
    [string]$Repo = "rag-repo",
    [string]$Service = "rag-api",
    [string]$ServiceAccount = "rag-api-sa",
    [string]$Tag = (Get-Date -Format "yyyyMMdd-HHmmss"),
    [string]$EnvFile = ".env",
    [string]$Question = "What topics do these documents cover?",
    [switch]$SkipUpload,
    [switch]$SkipBuild
)

$ErrorActionPreference = "Continue"
if (-not $Bucket) { $Bucket = "$ProjectId-rag-docs" }
$SaEmail = "$ServiceAccount@$ProjectId.iam.gserviceaccount.com"
$ImageBase = "$Region-docker.pkg.dev/$ProjectId/$Repo/$Service"

function Run([string[]]$CmdArgs) {
    Write-Host "> gcloud $($CmdArgs -join ' ')" -ForegroundColor DarkGray
    & gcloud @CmdArgs
    if ($LASTEXITCODE -ne 0) { throw "gcloud failed (exit code $LASTEXITCODE)" }
}

function Exists([string[]]$CmdArgs) {
    & gcloud @CmdArgs *> $null
    return ($LASTEXITCODE -eq 0)
}

function Read-DotEnv([string]$Path) {
    $vals = @{}
    if (Test-Path $Path) {
        foreach ($line in Get-Content $Path) {
            $t = $line.Trim()
            if ($t -eq "" -or $t.StartsWith("#") -or -not $t.Contains("=")) { continue }
            $k, $v = $t.Split("=", 2)
            $vals[$k.Trim()] = $v.Trim().Trim('"').Trim("'")
        }
    }
    return $vals
}

$envVals = Read-DotEnv $EnvFile
$indexDir = if ($envVals["INDEX_DIR"]) { $envVals["INDEX_DIR"] } else { "index" }
if ($envVals["EMBED_BACKEND"] -eq "local") {
    throw "EMBED_BACKEND=local is not supported in the container (no sentence-transformers). Use gemini embeddings for the deployed index."
}

# ---------------------------------------------------------------------------
if (-not $SkipUpload) {
    Write-Host "`n[1/4] Uploading documents + index to gs://$Bucket" -ForegroundColor Cyan
    foreach ($f in @("faiss.index", "chunks.jsonl", "index_info.json")) {
        if (-not (Test-Path (Join-Path $indexDir $f))) {
            throw "Missing $indexDir\$f - build the index first: python -m src.ingest"
        }
    }
    if (Test-Path "data/raw") {
        Run @("storage", "rsync", "data/raw", "gs://$Bucket/documents/raw", "--recursive",
              "--delete-unmatched-destination-objects", "--project", $ProjectId)
    }
    if (Test-Path "data/processed") {
        Run @("storage", "rsync", "data/processed", "gs://$Bucket/documents/processed", "--recursive",
              "--delete-unmatched-destination-objects", "--project", $ProjectId)
    }
    Run @("storage", "rsync", $indexDir, "gs://$Bucket/index", "--recursive",
          "--delete-unmatched-destination-objects", "--project", $ProjectId)
} else {
    Write-Host "`n[1/4] Skipping upload" -ForegroundColor DarkGray
}

# ---------------------------------------------------------------------------
if (-not $SkipBuild) {
    Write-Host "`n[2/4] Building image with Cloud Build -> $ImageBase`:$Tag" -ForegroundColor Cyan
    Run @("builds", "submit", "--tag", "$ImageBase`:$Tag", "--project", $ProjectId, ".")
    $Image = "$ImageBase`:$Tag"
} else {
    Write-Host "`n[2/4] Skipping build: reusing the image the service runs now" -ForegroundColor DarkGray
    $Image = (& gcloud run services describe $Service --region $Region --project $ProjectId `
        --format="value(spec.template.spec.containers[0].image)").Trim()
    if (-not $Image) { throw "No existing service to reuse an image from - run without -SkipBuild." }
}

# ---------------------------------------------------------------------------
Write-Host "`n[3/4] Deploying $Service to Cloud Run ($Region)" -ForegroundColor Cyan
$envVars = @("GCS_BUCKET=$Bucket", "DEPLOYED_AT=$Tag")   # DEPLOYED_AT forces a fresh revision
foreach ($k in @("LANGFUSE_BASE_URL", "GEMINI_MODEL", "TEMPERATURE", "MAX_OUTPUT_TOKENS",
                 "EMBED_BACKEND", "GEMINI_EMBED_MODEL", "EMBED_DIM", "TOP_K")) {
    if ($envVals[$k]) { $envVars += "$k=$($envVals[$k])" }
}
$secrets = @()
$secretMap = [ordered]@{
    "GEMINI_API_KEY" = "gemini-api-key"
    "LANGFUSE_PUBLIC_KEY" = "langfuse-public-key"
    "LANGFUSE_SECRET_KEY" = "langfuse-secret-key"
}
foreach ($envName in $secretMap.Keys) {
    $secretName = $secretMap[$envName]
    if (Exists @("secrets", "describe", $secretName, "--project", $ProjectId)) {
        $secrets += "$envName=$secretName`:latest"
    } elseif ($envName -eq "GEMINI_API_KEY") {
        throw "Secret gemini-api-key not found - run setup_gcp.ps1 first."
    } else {
        Write-Warning "Secret $secretName not found: Langfuse tracing will be OFF in the cloud."
    }
}

Run @("run", "deploy", $Service,
      "--image", $Image,
      "--region", $Region,
      "--project", $ProjectId,
      "--service-account", $SaEmail,
      "--allow-unauthenticated",
      "--port", "8080",
      "--memory", "1Gi",
      "--cpu", "1",
      "--min-instances", "0",
      "--max-instances", "3",
      "--concurrency", "20",
      "--timeout", "120",
      "--set-env-vars", ($envVars -join ","),
      "--set-secrets", ($secrets -join ","))

# ---------------------------------------------------------------------------
Write-Host "`n[4/4] Testing the live service" -ForegroundColor Cyan
$url = (& gcloud run services describe $Service --region $Region --project $ProjectId `
    --format="value(status.url)").Trim()
Write-Host "URL: $url" -ForegroundColor Green
try {
    $health = Invoke-RestMethod -Uri "$url/health" -TimeoutSec 120
    Write-Host "GET /health ->" ($health | ConvertTo-Json -Depth 4 -Compress)
    $body = @{ question = $Question; top_k = 5 } | ConvertTo-Json
    $resp = Invoke-RestMethod -Uri "$url/query" -Method Post -ContentType "application/json" `
        -Body $body -TimeoutSec 120
    Write-Host "`nPOST /query -> $Question"
    Write-Host $resp.answer
    Write-Host ("`n{0} sources, {1} ms, trace {2}" -f $resp.sources.Count, $resp.latency_ms.total, $resp.trace_id)
} catch {
    Write-Warning "Smoke test failed: $($_.Exception.Message)"
    Write-Host "Check the logs:  gcloud run services logs read $Service --region $Region --limit 50"
}
Write-Host "`nDone. Submit this URL: $url" -ForegroundColor Green
Write-Host "Interactive docs:  $url/docs"
