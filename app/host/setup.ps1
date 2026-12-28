# Puts FAITH on this Windows computer and gives it an address on the internet, through the Cloudflare account that owns the domain.
# In PowerShell:   $env:FAITH_ADDRESS='faith.example.com'; irm https://raw.githubusercontent.com/vitalnoteai/FAITH/main/app/host/setup.ps1 | iex
# Run it again any time. It picks up where it stopped, and it also updates FAITH. It never deletes anything.
# FAITH_KEY is optional: the founder's first password, at least 16 letters and numbers. Without one it makes its own.
& {
  $ErrorActionPreference = 'Stop'
  function Say($t) { Write-Host ''; Write-Host $t -ForegroundColor Cyan }
  function Stop-Here($t) { Write-Host ''; Write-Host $t -ForegroundColor Yellow; throw 'FAITH setup stopped. Nothing was deleted.' }
  function New-Key($n) { $b = New-Object byte[] $n; $r = [Security.Cryptography.RandomNumberGenerator]::Create(); $r.GetBytes($b); -join ($b | ForEach-Object { 'abcdefghijkmnpqrstuvwxyz23456789'[$_ % 32] }) }
  function Test-Docker { cmd /c "docker version >nul 2>&1"; return $LASTEXITCODE -eq 0 }
  function Save($s) { [IO.File]::WriteAllLines($envFile, [string[]]($s.GetEnumerator() | ForEach-Object { "$($_.Key)=$($_.Value)" })) }
  function Read-Site($u) { try { return [int](Invoke-WebRequest $u -UseBasicParsing -TimeoutSec 15).StatusCode } catch { return 0 } }

  $home_ = if ($env:FAITH_FOLDER) { $env:FAITH_FOLDER } else { Join-Path $HOME 'FAITH-review' }
  $source = if ($env:FAITH_SOURCE) { $env:FAITH_SOURCE } else { 'https://raw.githubusercontent.com/vitalnoteai/FAITH/main/app/host' }
  $null = New-Item -ItemType Directory -Force $home_; $envFile = Join-Path $home_ '.env'

  Say '1 of 5. Looking for Docker, the program FAITH runs inside.'
  if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    if ((Get-Command winget -ErrorAction SilentlyContinue) -and (Read-Host 'Docker Desktop is not on this computer. It is free for a business under 250 people and 10 million dollars a year. Install it now? (y/n)') -eq 'y') { winget install --exact --id Docker.DockerDesktop }
    else { Start-Process 'https://www.docker.com/products/docker-desktop/' }
    Stop-Here 'When Docker Desktop is installed, restart the computer, open Docker Desktop once and accept its terms. Then paste the same line here again.'
  }
  if (-not (Test-Docker)) {
    $app = Join-Path $env:ProgramFiles 'Docker/Docker/Docker Desktop.exe'; if (Test-Path $app) { Start-Process $app }
    Write-Host 'Waiting for Docker Desktop to start. If it asks you to accept its terms, do that.'
    for ($i = 0; $i -lt 40 -and -not (Test-Docker); $i++) { Start-Sleep 5 }
    if (-not (Test-Docker)) { Stop-Here 'Docker Desktop did not start. Open it yourself, wait until it says it is running, then paste the same line here again.' }
  }

  $s = [ordered]@{}; if (Test-Path $envFile) { Get-Content $envFile | Where-Object { $_ -match '^([A-Z_]+)=(.*)$' } | ForEach-Object { $s[$Matches[1]] = $Matches[2] } }
  if (-not $s['FAITH_DB_PASSWORD']) {
    if (docker volume ls --quiet --filter 'name=^faith_db$') { Stop-Here "There is already a FAITH on this computer, and its settings are not in $home_. Put the .env file back there and try again." }
    $s['FAITH_DB_PASSWORD'] = New-Key 40
  }
  if ($env:FAITH_KEY) { $s['FAITH_FIRST_PASSWORD'] = $env:FAITH_KEY } elseif (-not $s['FAITH_FIRST_PASSWORD']) { $s['FAITH_FIRST_PASSWORD'] = New-Key 28 }
  if ($env:FAITH_ADDRESS) { if ($s['FAITH_TUNNEL'] -and $s['FAITH_ADDRESS'] -ne $env:FAITH_ADDRESS) { Stop-Here "This copy is already at $($s['FAITH_ADDRESS'])." }; $s['FAITH_ADDRESS'] = $env:FAITH_ADDRESS }
  if ($s['FAITH_ADDRESS'] -notmatch '^[a-z0-9-]+(\.[a-z0-9-]+)+$') { Stop-Here 'Say which address first, like $env:FAITH_ADDRESS=''faith.example.com''' }
  if ($env:FAITH_FROM) { $s['FAITH_FROM'] = $env:FAITH_FROM }
  Save $s
  if (Test-Path $source) { Copy-Item (Join-Path $source 'compose.yaml') $home_ } else { Invoke-WebRequest "$source/compose.yaml" -UseBasicParsing -OutFile (Join-Path $home_ 'compose.yaml') }
  $c = @('compose', '--project-directory', $home_, '--file', (Join-Path $home_ 'compose.yaml'))

  Say '2 of 5. Building FAITH and the made-up agency. The first time takes a few minutes.'
  docker @c build app; if ($LASTEXITCODE) { Stop-Here 'FAITH did not build. Check the internet connection and paste the same line again.' }
  docker @c up --detach --wait --wait-timeout 900 app; if ($LASTEXITCODE) { docker @c logs --tail 15 app; Stop-Here 'FAITH did not start. The lines above say why.' }
  Write-Host 'FAITH is running on this computer.'

  $door = $c + @('--profile', 'door', 'run', '--rm', '--no-deps', '--no-TTY', 'door', 'tunnel'); $look = @('run', '--rm', '--user', '0', '--volume', 'faith_door:/cf', 'faith:host')
  if (-not $s['FAITH_TUNNEL']) {
    Say "3 of 5. Asking Cloudflare for $($s['FAITH_ADDRESS'])."
    docker @c --profile door create door; if ($LASTEXITCODE) { Stop-Here 'The Cloudflare program did not download. Paste the same line again.' }
    docker @look test -f /cf/.cloudflared/cert.pem
    if ($LASTEXITCODE) {
      $id = "$(docker @c --profile door run --detach --no-deps door tunnel login)".Trim().Split()[-1]; $link = $null
      for ($i = 0; $i -lt 30 -and -not $link; $i++) { Start-Sleep 1; $link = [regex]::Match("$(cmd /c "docker logs $id 2>&1")", 'https://dash\.cloudflare\.com/argotunnel\S+').Value }
      if ($link) {
        try { Start-Process chrome $link } catch { try { Start-Process $link } catch { } }
        Write-Host "A Cloudflare page is opening in Chrome. Pick the domain that $($s['FAITH_ADDRESS']) is under and press Authorize. If no page opens, copy this into the tab where you are signed in:"; Write-Host $link
        for ($i = 0; $i -lt 300 -and (docker inspect --format '{{.State.Running}}' $id) -eq 'true'; $i++) { Start-Sleep 2 }
      }
      $null = docker rm --force $id; docker @look test -f /cf/.cloudflared/cert.pem
      if ($LASTEXITCODE) { Stop-Here 'Cloudflare did not say yes in time. Paste the same line to try again.' }
    }
    docker @look test -f /cf/faith.json
    if ($LASTEXITCODE) { docker @door create --credentials-file /cf/faith.json "faith-$(New-Key 6)"; if ($LASTEXITCODE) { Stop-Here 'Cloudflare did not make the connection. The lines above say why.' } }
    $tunnel = [regex]::Match("$(docker @look cat /cf/faith.json)", '"TunnelID"\s*:\s*"([0-9a-f-]{36})"').Groups[1].Value; if (-not $tunnel) { Stop-Here 'Cloudflare made the connection and its file does not read right. Send Claude this message.' }
    docker @door route dns $tunnel $s['FAITH_ADDRESS']; if ($LASTEXITCODE) { Stop-Here "Cloudflare would not point $($s['FAITH_ADDRESS']) here. The lines above say why. If the address is already used for something else, nothing about it was changed." }
    $s['FAITH_TUNNEL'] = $tunnel; Save $s
    docker @look rm --force /cf/.cloudflared/cert.pem          # the key to the whole domain isn't left lying around. The door only needs its own
  }

  Say '4 of 5. Opening the door.'
  docker @c --profile door up --detach; if ($LASTEXITCODE) { Stop-Here 'The door did not open. The lines above say why.' }
  $site = "https://$($s['FAITH_ADDRESS'])"; for ($i = 0; $i -lt 60 -and (Read-Site "$site/sign-in") -ne 200; $i++) { Start-Sleep 3 }
  if ((Read-Site "$site/sign-in") -ne 200) { docker @c --profile door logs --tail 15 door; Stop-Here "FAITH is running here, and $site is not answering yet. A new address can take a few minutes. Try it in a browser, and if it still does not open, send Claude the lines above." }

  Say "5 of 5. $site is up."
  $start = "$site/start?who=cody&key=$($s['FAITH_FIRST_PASSWORD'])"; if ((Read-Site $start) -eq 200) { try { Start-Process chrome $start } catch { Start-Process $start }; Write-Host 'The page where you pick your password is opening. Your sign-in name is cody.' } else { Write-Host 'Sign in as cody with the password you picked.' }
  Write-Host 'It stays up while this computer is on, awake and online, and it starts again with Docker Desktop. In Docker Desktop, Settings, General, turn on "Start Docker Desktop when you sign in".'
}
