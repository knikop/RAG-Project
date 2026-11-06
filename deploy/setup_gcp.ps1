<#
.SYNOPSIS
  One-time Google Cloud setup for the RAG API. Safe to re-run: anything that
  already exists is left alone (secrets get a new version with the current .env value).

.DESCRIPTION
  Creates / configures:
    - required APIs (Cloud Run, Artifact Registry, Cloud Build, Secret Manager, Storage)
    - Artifact Registry Docker repository      (Docker images)
    - Cloud Storage bucket                     (documents + FAISS index)
    - Secret Manager secrets from your .env    (Gemini + Langfuse keys)
    - service account "rag-api-sa" for Cloud Run, allowed to read the bucket + secrets
    - permission for Cloud Build to push images (common first-build failure)

  Prerequisites: Google Cloud CLI installed, `gcloud auth login` done, a project
  with billing enabled, and your keys filled in .env.

.EXAMPLE
  # from the project root
  .\deploy\setup_gcp.ps1 -ProjectId my-rag-project
#>
param(
    [Parameter(Mandatory = $true)][string]$ProjectId,
    [string]$Region = "northamerica-northeast1",   # Montreal
    [string]$Bucket = "",                           # default: <ProjectId>-rag-docs
    [string]$Repo = "rag-repo",
    [string]$ServiceAccount = "rag-api-sa",
    [string]$EnvFile = ".env"
)

$ErrorActionPreference = "Continue"   # we check gcloud exit codes ourselves
if (-not $Bucket) { $Bucket = "$ProjectId-rag-docs" }
$SaEmail = "$ServiceAccount@$ProjectId.iam.gserviceaccount.com"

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

function Set-Secret([string]$Name, [string]$Value) {
    if (-not $Value -or $Value -like "your-*" -or $Value -like "*...") {
        Write-Warning "Skipping secret ${Name}: no real value in $EnvFile"
        return
    }
    # Write to a temp file WITHOUT a trailing newline (piping in PowerShell adds one,
    # which would break the API key).
    $tmp = [System.IO.Path]::GetTempFileName()
    [System.IO.File]::WriteAllText($tmp, $Value)
    try {
        if (Exists @("secrets", "describe", $Name, "--project", $ProjectId)) {
            Run @("secrets", "versions", "add", $Name, "--data-file=$tmp", "--project", $ProjectId)
        } else {
            Run @("secrets", "create", $Name, "--data-file=$tmp", "--replication-policy=automatic",
                  "--project", $ProjectId)
        }
    } finally {
        Remove-Item $tmp -Force
    }
    Run @("secrets", "add-iam-policy-binding", $Name, "--member=serviceAccount:$SaEmail",
          "--role=roles/secretmanager.secretAccessor", "--project", $ProjectId, "--quiet")
}

# ---------------------------------------------------------------------------
if (-not (Get-Command gcloud -ErrorAction SilentlyContinue)) {
    throw "gcloud not found. Install the Google Cloud CLI: https://cloud.google.com/sdk/docs/install"
}
$account = (& gcloud auth list --filter=status:ACTIVE --format="value(account)") | Select-Object -First 1
if (-not $account) { throw "Not logged in. Run: gcloud auth login" }
Write-Host "Logged in as $account" -ForegroundColor Cyan

$envVals = Read-DotEnv $EnvFile
if ($envVals.Count -eq 0) { throw "Could not read $EnvFile - run this from the project root." }

Write-Host "`n[1/6] Project + APIs" -ForegroundColor Cyan
Run @("config", "set", "project", $ProjectId)
Run @("services", "enable", "run.googleapis.com", "artifactregistry.googleapis.com",
      "cloudbuild.googleapis.com", "secretmanager.googleapis.com", "storage.googleapis.com",
      "compute.googleapis.com", "--project", $ProjectId)

Write-Host "`n[2/6] Artifact Registry repository '$Repo'" -ForegroundColor Cyan
if (Exists @("artifacts", "repositories", "describe", $Repo, "--location", $Region, "--project", $ProjectId)) {
    Write-Host "  already exists"
} else {
    Run @("artifacts", "repositories", "create", $Repo, "--repository-format=docker",
          "--location", $Region, "--description=RAG API images", "--project", $ProjectId)
}

Write-Host "`n[3/6] Cloud Storage bucket gs://$Bucket" -ForegroundColor Cyan
if (Exists @("storage", "buckets", "describe", "gs://$Bucket", "--project", $ProjectId)) {
    Write-Host "  already exists"
} else {
    Run @("storage", "buckets", "create", "gs://$Bucket", "--location", $Region,
          "--uniform-bucket-level-access", "--project", $ProjectId)
}

Write-Host "`n[4/6] Service account $SaEmail" -ForegroundColor Cyan
if (Exists @("iam", "service-accounts", "describe", $SaEmail, "--project", $ProjectId)) {
    Write-Host "  already exists"
} else {
    Run @("iam", "service-accounts", "create", $ServiceAccount,
          "--display-name=RAG API (Cloud Run)", "--project", $ProjectId)
    Write-Host "  waiting 15s for the new account to propagate..."
    Start-Sleep -Seconds 15
}
Run @("storage", "buckets", "add-iam-policy-binding", "gs://$Bucket",
      "--member=serviceAccount:$SaEmail", "--role=roles/storage.objectViewer", "--project", $ProjectId)

Write-Host "`n[5/6] Secrets from $EnvFile" -ForegroundColor Cyan
Set-Secret "gemini-api-key" $envVals["GEMINI_API_KEY"]
Set-Secret "langfuse-public-key" $envVals["LANGFUSE_PUBLIC_KEY"]
Set-Secret "langfuse-secret-key" $envVals["LANGFUSE_SECRET_KEY"]

Write-Host "`n[6/6] Cloud Build permissions" -ForegroundColor Cyan
$projectNumber = (& gcloud projects describe $ProjectId --format="value(projectNumber)").Trim()
$buildSa = "$projectNumber-compute@developer.gserviceaccount.com"
& gcloud projects add-iam-policy-binding $ProjectId "--member=serviceAccount:$buildSa" `
    "--role=roles/cloudbuild.builds.builder" "--condition=None" "--quiet" *> $null
if ($LASTEXITCODE -eq 0) {
    Write-Host "  granted Cloud Build role to $buildSa"
} else {
    Write-Warning "Could not grant the Cloud Build role to $buildSa (fine if your first build works)."
}

Write-Host "`nSetup complete." -ForegroundColor Green
Write-Host "  Region:          $Region"
Write-Host "  Bucket:          gs://$Bucket"
Write-Host "  Image repo:      $Region-docker.pkg.dev/$ProjectId/$Repo"
Write-Host "  Service account: $SaEmail"
Write-Host "`nNext: .\deploy\deploy.ps1 -ProjectId $ProjectId"
