$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

function Invoke-Checked {
    param([string]$Command, [string[]]$Arguments)

    & $Command @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$Command failed with exit code $LASTEXITCODE."
    }
}

$npm = Get-Command npm.cmd -CommandType Application -ErrorAction SilentlyContinue
if (-not $npm) {
    throw 'Node.js and npm are required. Install Node.js 22 and retry.'
}

$venvPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $venvPython)) {
    if (Test-Path '.venv') {
        throw 'The .venv directory exists but has no Python executable. Repair or remove it and retry.'
    }
    $python = Get-Command python.exe -CommandType Application -ErrorAction SilentlyContinue
    if (-not $python) {
        throw 'Python is required. Install Python 3.11 or newer and retry.'
    }
    Invoke-Checked $python.Source @('-c', 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)')
    Invoke-Checked $python.Source @('-m', 'venv', '.venv')
}

Invoke-Checked $venvPython @('-c', 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)')
Invoke-Checked $venvPython @('-m', 'pip', 'install', '-r', 'requirements.txt')
Invoke-Checked $npm.Source @('--prefix', 'frontend', 'ci')
Invoke-Checked $npm.Source @('--prefix', 'frontend', 'run', 'build')

$envPath = Join-Path $PSScriptRoot '.env'
if (-not (Test-Path $envPath)) {
    $template = [System.IO.File]::ReadAllText((Join-Path $PSScriptRoot '.env.example'))
    $placeholder = 'TAMANA_SECRET_KEY=replace-with-a-long-random-secret'
    if (-not $template.Contains($placeholder)) {
        throw '.env.example does not contain the expected signing key placeholder.'
    }
    $bytes = New-Object byte[] 48
    $random = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $random.GetBytes($bytes)
    } finally {
        $random.Dispose()
    }
    $key = [Convert]::ToBase64String($bytes)
    $content = $template.Replace($placeholder, "TAMANA_SECRET_KEY=$key")
    $stream = [System.IO.File]::Open($envPath, [System.IO.FileMode]::CreateNew)
    try {
        $writer = New-Object System.IO.StreamWriter($stream, (New-Object System.Text.UTF8Encoding($false)))
        try {
            $writer.Write($content)
        } finally {
            $writer.Dispose()
        }
    } finally {
        $stream.Dispose()
    }
    Write-Host 'Created .env with a new signing key.'
} else {
    Write-Host 'Kept the existing .env unchanged.'
    if (-not (Select-String -Path $envPath -Quiet -Pattern '^\s*TAMANA_SECRET_KEY\s*=\s*(?!replace-with-a-long-random-secret\s*$)\S+')) {
        Write-Warning 'Set TAMANA_SECRET_KEY to a unique random value in the existing .env before starting.'
    }
}

Write-Host 'Setup complete. Start the app with: .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --env-file .env'
