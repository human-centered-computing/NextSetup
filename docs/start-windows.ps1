[CmdletBinding()]
param(
    [ValidatePattern('^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$')]
    [string] $Distro = 'Ubuntu',
    [ValidatePattern('^[0-9]{1,4}[.][0-9]{1,4}[.][0-9]{1,4}
)
Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'
if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) {
    throw 'Use this launcher in PowerShell on Windows.'
}

if ($ReleaseVersion -ne '0.2.5' -and -not $PSBoundParameters.ContainsKey('ArchiveSha256')) {
    throw 'A different release version requires its explicitly pinned ArchiveSha256. Nothing was downloaded.'
}
$release = 'hc-nextsetup-v' + $ReleaseVersion
$archiveName = 'hc-nextsetup-' + $ReleaseVersion + '-guided.tar.gz'
$sha256 = $ArchiveSha256.ToLowerInvariant()
$url = "https://github.com/human-centered-computing/NextSetup/releases/download/$release/$archiveName"

function Convert-WslOutput($Output) {
    return (($Output | ForEach-Object { "$_" }) -join [Environment]::NewLine).Replace([string][char]0, '')
}

if (-not $VerifyOnly) {
    $wsl = (Get-Command wsl.exe -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
    $registered = & $wsl --list --quiet
    if ($LASTEXITCODE -ne 0) { throw 'WSL is not ready. No settings were changed.' }
    $names = (Convert-WslOutput $registered) -split '\r?\n' | ForEach-Object { $_.Trim() }
    if ($names -notcontains $Distro) {
        throw "WSL distribution '$Distro' is not installed. Run 'wsl --list --verbose' and select a registered WSL 2 distribution with -Distro."
    }
    $versions = & $wsl --list --verbose
    if ($LASTEXITCODE -ne 0) { throw 'Could not read installed WSL versions.' }
    $selected = (Convert-WslOutput $versions) -split '\r?\n' | Where-Object {
        $_ -match ('^\s*\*?\s*' + [regex]::Escape($Distro) + '\s+\S(?:.*\S)?\s+2\s*$')
    } | Select-Object -First 1
    if (-not $selected) { throw "Distribution '$Distro' is not WSL 2. No settings were changed." }
}

$stage = Join-Path ([IO.Path]::GetTempPath()) ('NextSetup-' + [guid]::NewGuid().ToString('N'))
$null = [IO.Directory]::CreateDirectory($stage)
$oldTls = [Net.ServicePointManager]::SecurityProtocol
try {
    $archive = Join-Path $stage $archiveName
    if ($PSVersionTable.PSVersion.Major -le 5) {
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    }
    $previousProgress = $ProgressPreference
    $ProgressPreference = 'SilentlyContinue'
    try { Invoke-WebRequest -Uri $url -OutFile $archive -UseBasicParsing -MaximumRedirection 5 }
    finally { $ProgressPreference = $previousProgress }
    if ((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ine $sha256) {
        throw 'The NextSetup archive SHA256 did not match. Nothing was executed.'
    }
    Write-Host "Verified NextSetup $release SHA256."
    if ($VerifyOnly) {
        $tar = (Get-Command tar.exe -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
        $contents = & $tar -tzf $archive
        if ($LASTEXITCODE -ne 0 -or -not ($contents -match '^(\./)?NextSetup/bootstrap/guided[.]py$')) {
            throw 'The verified archive does not contain the expected guided installer entry point.'
        }
        Write-Host 'Verified archive layout. No WSL or Docker command was run.'
        return
    }

    $entry = Join-Path $stage 'start-verified-wsl.sh'
    $bash = @'
set -euo pipefail
archive=$1
expected=$2
for command in bash docker python3 curl git openssl sha256sum tar; do
  command -v "$command" >/dev/null || { printf 'Missing WSL command: %s\n' "$command" >&2; exit 1; }
done
unset DOCKER_HOST DOCKER_CONTEXT DOCKER_API_VERSION
arch=$(docker version --format '{{.Server.Os}}/{{.Server.Arch}}') || {
  echo 'Start Docker Desktop and enable WSL integration for this distribution.' >&2
  exit 1
}
case "$arch" in linux/amd64|linux/x86_64) ;; *) echo 'This release requires an amd64 Linux Docker server.' >&2; exit 1;; esac
docker compose version >/dev/null
printf '%s  %s\n' "$expected" "$archive" | sha256sum -c --status || {
  echo 'Archive SHA256 failed after conversion to the WSL path.' >&2
  exit 1
}
umask 077
work=$(mktemp -d "$HOME/nextsetup-windows.XXXXXXXX")
tar -xzf "$archive" -C "$work"
cd "$work/NextSetup"
printf '%s\n' 'Keep PowerShell open. Open the printed private wizard address in your Windows browser.'
printf '%s\n' 'Harran is review-only on Windows. Windows HTTPS browser acceptance has not been verified.'
exec python3 bootstrap/guided.py
'@
    [IO.File]::WriteAllText($entry, ($bash -replace '\r\n', [string][char]10), [Text.UTF8Encoding]::new($false))
    $archiveWsl = & $wsl --distribution $Distro --exec wslpath -a -u $archive
    if ($LASTEXITCODE -ne 0) { throw 'Could not locate the verified archive from WSL.' }
    $entryWsl = & $wsl --distribution $Distro --exec wslpath -a -u $entry
    if ($LASTEXITCODE -ne 0) { throw 'Could not locate the launcher from WSL.' }
    $archiveWsl = (Convert-WslOutput $archiveWsl).Trim()
    $entryWsl = (Convert-WslOutput $entryWsl).Trim()
    if (-not $archiveWsl.StartsWith('/') -or -not $entryWsl.StartsWith('/')) {
        throw 'WSL did not return absolute paths to the verified files.'
    }
    & $wsl --distribution $Distro --exec bash $entryWsl $archiveWsl $sha256
    if ($LASTEXITCODE -ne 0) { throw "The WSL wizard stopped with exit code $LASTEXITCODE." }
} finally {
    [Net.ServicePointManager]::SecurityProtocol = $oldTls
    Remove-Item -LiteralPath $stage -Recurse -Force -ErrorAction SilentlyContinue
}
)]
    [string] $ReleaseVersion = '0.2.5',
    [ValidatePattern('^[0-9A-Fa-f]{64}
)
Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'
if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) {
    throw 'Use this launcher in PowerShell on Windows.'
}

$release = 'hc-nextsetup-v0.2.5'
$archiveName = 'hc-nextsetup-0.2.5-guided.tar.gz'
$sha256 = '29bac8efd7ba0be77a51fb0e3cbef11de98a1b09db1eda3d3592e6287db6bd9b'
$url = "https://github.com/human-centered-computing/NextSetup/releases/download/$release/$archiveName"

function Convert-WslOutput($Output) {
    return (($Output | ForEach-Object { "$_" }) -join [Environment]::NewLine).Replace([string][char]0, '')
}

if (-not $VerifyOnly) {
    $wsl = (Get-Command wsl.exe -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
    $registered = & $wsl --list --quiet
    if ($LASTEXITCODE -ne 0) { throw 'WSL is not ready. No settings were changed.' }
    $names = (Convert-WslOutput $registered) -split '\r?\n' | ForEach-Object { $_.Trim() }
    if ($names -notcontains $Distro) {
        throw "WSL distribution '$Distro' is not installed. Run 'wsl --list --verbose' and select a registered WSL 2 distribution with -Distro."
    }
    $versions = & $wsl --list --verbose
    if ($LASTEXITCODE -ne 0) { throw 'Could not read installed WSL versions.' }
    $selected = (Convert-WslOutput $versions) -split '\r?\n' | Where-Object {
        $_ -match ('^\s*\*?\s*' + [regex]::Escape($Distro) + '\s+\S(?:.*\S)?\s+2\s*$')
    } | Select-Object -First 1
    if (-not $selected) { throw "Distribution '$Distro' is not WSL 2. No settings were changed." }
}

$stage = Join-Path ([IO.Path]::GetTempPath()) ('NextSetup-' + [guid]::NewGuid().ToString('N'))
$null = [IO.Directory]::CreateDirectory($stage)
$oldTls = [Net.ServicePointManager]::SecurityProtocol
try {
    $archive = Join-Path $stage $archiveName
    if ($PSVersionTable.PSVersion.Major -le 5) {
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    }
    $previousProgress = $ProgressPreference
    $ProgressPreference = 'SilentlyContinue'
    try { Invoke-WebRequest -Uri $url -OutFile $archive -UseBasicParsing -MaximumRedirection 5 }
    finally { $ProgressPreference = $previousProgress }
    if ((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ine $sha256) {
        throw 'The NextSetup archive SHA256 did not match. Nothing was executed.'
    }
    Write-Host "Verified NextSetup $release SHA256."
    if ($VerifyOnly) {
        $tar = (Get-Command tar.exe -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
        $contents = & $tar -tzf $archive
        if ($LASTEXITCODE -ne 0 -or -not ($contents -match '^(\./)?NextSetup/bootstrap/guided[.]py$')) {
            throw 'The verified archive does not contain the expected guided installer entry point.'
        }
        Write-Host 'Verified archive layout. No WSL or Docker command was run.'
        return
    }

    $entry = Join-Path $stage 'start-verified-wsl.sh'
    $bash = @'
set -euo pipefail
archive=$1
expected=$2
for command in bash docker python3 curl git openssl sha256sum tar; do
  command -v "$command" >/dev/null || { printf 'Missing WSL command: %s\n' "$command" >&2; exit 1; }
done
unset DOCKER_HOST DOCKER_CONTEXT DOCKER_API_VERSION
arch=$(docker version --format '{{.Server.Os}}/{{.Server.Arch}}') || {
  echo 'Start Docker Desktop and enable WSL integration for this distribution.' >&2
  exit 1
}
case "$arch" in linux/amd64|linux/x86_64) ;; *) echo 'This release requires an amd64 Linux Docker server.' >&2; exit 1;; esac
docker compose version >/dev/null
printf '%s  %s\n' "$expected" "$archive" | sha256sum -c --status || {
  echo 'Archive SHA256 failed after conversion to the WSL path.' >&2
  exit 1
}
umask 077
work=$(mktemp -d "$HOME/nextsetup-windows.XXXXXXXX")
tar -xzf "$archive" -C "$work"
cd "$work/NextSetup"
printf '%s\n' 'Keep PowerShell open. Open the printed private wizard address in your Windows browser.'
printf '%s\n' 'Harran is review-only on Windows. Windows HTTPS browser acceptance has not been verified.'
exec python3 bootstrap/guided.py
'@
    [IO.File]::WriteAllText($entry, ($bash -replace '\r\n', [string][char]10), [Text.UTF8Encoding]::new($false))
    $archiveWsl = & $wsl --distribution $Distro --exec wslpath -a -u $archive
    if ($LASTEXITCODE -ne 0) { throw 'Could not locate the verified archive from WSL.' }
    $entryWsl = & $wsl --distribution $Distro --exec wslpath -a -u $entry
    if ($LASTEXITCODE -ne 0) { throw 'Could not locate the launcher from WSL.' }
    $archiveWsl = (Convert-WslOutput $archiveWsl).Trim()
    $entryWsl = (Convert-WslOutput $entryWsl).Trim()
    if (-not $archiveWsl.StartsWith('/') -or -not $entryWsl.StartsWith('/')) {
        throw 'WSL did not return absolute paths to the verified files.'
    }
    & $wsl --distribution $Distro --exec bash $entryWsl $archiveWsl $sha256
    if ($LASTEXITCODE -ne 0) { throw "The WSL wizard stopped with exit code $LASTEXITCODE." }
} finally {
    [Net.ServicePointManager]::SecurityProtocol = $oldTls
    Remove-Item -LiteralPath $stage -Recurse -Force -ErrorAction SilentlyContinue
}
)]
    [string] $ArchiveSha256 = '29bac8efd7ba0be77a51fb0e3cbef11de98a1b09db1eda3d3592e6287db6bd9b',
    [switch] $VerifyOnly
)
Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'
if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) {
    throw 'Use this launcher in PowerShell on Windows.'
}

$release = 'hc-nextsetup-v0.2.5'
$archiveName = 'hc-nextsetup-0.2.5-guided.tar.gz'
$sha256 = '29bac8efd7ba0be77a51fb0e3cbef11de98a1b09db1eda3d3592e6287db6bd9b'
$url = "https://github.com/human-centered-computing/NextSetup/releases/download/$release/$archiveName"

function Convert-WslOutput($Output) {
    return (($Output | ForEach-Object { "$_" }) -join [Environment]::NewLine).Replace([string][char]0, '')
}

if (-not $VerifyOnly) {
    $wsl = (Get-Command wsl.exe -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
    $registered = & $wsl --list --quiet
    if ($LASTEXITCODE -ne 0) { throw 'WSL is not ready. No settings were changed.' }
    $names = (Convert-WslOutput $registered) -split '\r?\n' | ForEach-Object { $_.Trim() }
    if ($names -notcontains $Distro) {
        throw "WSL distribution '$Distro' is not installed. Run 'wsl --list --verbose' and select a registered WSL 2 distribution with -Distro."
    }
    $versions = & $wsl --list --verbose
    if ($LASTEXITCODE -ne 0) { throw 'Could not read installed WSL versions.' }
    $selected = (Convert-WslOutput $versions) -split '\r?\n' | Where-Object {
        $_ -match ('^\s*\*?\s*' + [regex]::Escape($Distro) + '\s+\S(?:.*\S)?\s+2\s*$')
    } | Select-Object -First 1
    if (-not $selected) { throw "Distribution '$Distro' is not WSL 2. No settings were changed." }
}

$stage = Join-Path ([IO.Path]::GetTempPath()) ('NextSetup-' + [guid]::NewGuid().ToString('N'))
$null = [IO.Directory]::CreateDirectory($stage)
$oldTls = [Net.ServicePointManager]::SecurityProtocol
try {
    $archive = Join-Path $stage $archiveName
    if ($PSVersionTable.PSVersion.Major -le 5) {
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    }
    $previousProgress = $ProgressPreference
    $ProgressPreference = 'SilentlyContinue'
    try { Invoke-WebRequest -Uri $url -OutFile $archive -UseBasicParsing -MaximumRedirection 5 }
    finally { $ProgressPreference = $previousProgress }
    if ((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ine $sha256) {
        throw 'The NextSetup archive SHA256 did not match. Nothing was executed.'
    }
    Write-Host "Verified NextSetup $release SHA256."
    if ($VerifyOnly) {
        $tar = (Get-Command tar.exe -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
        $contents = & $tar -tzf $archive
        if ($LASTEXITCODE -ne 0 -or -not ($contents -match '^(\./)?NextSetup/bootstrap/guided[.]py$')) {
            throw 'The verified archive does not contain the expected guided installer entry point.'
        }
        Write-Host 'Verified archive layout. No WSL or Docker command was run.'
        return
    }

    $entry = Join-Path $stage 'start-verified-wsl.sh'
    $bash = @'
set -euo pipefail
archive=$1
expected=$2
for command in bash docker python3 curl git openssl sha256sum tar; do
  command -v "$command" >/dev/null || { printf 'Missing WSL command: %s\n' "$command" >&2; exit 1; }
done
unset DOCKER_HOST DOCKER_CONTEXT DOCKER_API_VERSION
arch=$(docker version --format '{{.Server.Os}}/{{.Server.Arch}}') || {
  echo 'Start Docker Desktop and enable WSL integration for this distribution.' >&2
  exit 1
}
case "$arch" in linux/amd64|linux/x86_64) ;; *) echo 'This release requires an amd64 Linux Docker server.' >&2; exit 1;; esac
docker compose version >/dev/null
printf '%s  %s\n' "$expected" "$archive" | sha256sum -c --status || {
  echo 'Archive SHA256 failed after conversion to the WSL path.' >&2
  exit 1
}
umask 077
work=$(mktemp -d "$HOME/nextsetup-windows.XXXXXXXX")
tar -xzf "$archive" -C "$work"
cd "$work/NextSetup"
printf '%s\n' 'Keep PowerShell open. Open the printed private wizard address in your Windows browser.'
printf '%s\n' 'Harran is review-only on Windows. Windows HTTPS browser acceptance has not been verified.'
exec python3 bootstrap/guided.py
'@
    [IO.File]::WriteAllText($entry, ($bash -replace '\r\n', [string][char]10), [Text.UTF8Encoding]::new($false))
    $archiveWsl = & $wsl --distribution $Distro --exec wslpath -a -u $archive
    if ($LASTEXITCODE -ne 0) { throw 'Could not locate the verified archive from WSL.' }
    $entryWsl = & $wsl --distribution $Distro --exec wslpath -a -u $entry
    if ($LASTEXITCODE -ne 0) { throw 'Could not locate the launcher from WSL.' }
    $archiveWsl = (Convert-WslOutput $archiveWsl).Trim()
    $entryWsl = (Convert-WslOutput $entryWsl).Trim()
    if (-not $archiveWsl.StartsWith('/') -or -not $entryWsl.StartsWith('/')) {
        throw 'WSL did not return absolute paths to the verified files.'
    }
    & $wsl --distribution $Distro --exec bash $entryWsl $archiveWsl $sha256
    if ($LASTEXITCODE -ne 0) { throw "The WSL wizard stopped with exit code $LASTEXITCODE." }
} finally {
    [Net.ServicePointManager]::SecurityProtocol = $oldTls
    Remove-Item -LiteralPath $stage -Recurse -Force -ErrorAction SilentlyContinue
}
