# Diagnóstico no Windows. Não instala nada e não chama modelo.
$ErrorActionPreference = "Continue"
Write-Output "=== autonomous-company-zero-cost inspect (windows) ==="
Write-Output (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")

try {
  $os = Get-CimInstance Win32_OperatingSystem
  $cs = Get-CimInstance Win32_ComputerSystem
  $cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
  Write-Output ("OS: {0} {1}" -f $os.Caption, $os.Version)
  Write-Output ("CPU: {0} / núcleos lógicos: {1}" -f $cpu.Name, $cpu.NumberOfLogicalProcessors)
  Write-Output ("RAM total GB: {0:N1}" -f ($cs.TotalPhysicalMemory / 1GB))
  Write-Output ("RAM livre GB: {0:N1}" -f ($os.FreePhysicalMemory / 1MB))
} catch {
  Write-Output "Não foi possível ler WMI: $($_.Exception.Message)"
}

Get-PSDrive -PSProvider FileSystem | ForEach-Object {
  Write-Output ("Disco {0}: livre {1:N1} GB de {2:N1} GB" -f $_.Name, ($_.Free/1GB), (($_.Used+$_.Free)/1GB))
}

function Probe($name, $cmd, $args) {
  $tool = Get-Command $cmd -ErrorAction SilentlyContinue
  if (-not $tool) {
    Write-Output "AUSENTE $name"
    return
  }
  try {
    $out = & $cmd @args 2>&1 | Select-Object -First 1
    Write-Output "PRESENTE $name`: $out"
  } catch {
    Write-Output "PRESENTE $name, mas a versão falhou: $($_.Exception.Message)"
  }
}

Probe "git" "git" @("--version")
Probe "docker" "docker" @("--version")
Probe "wsl" "wsl" @("-l","-v")
Probe "python" "python" @("--version")
Probe "node" "node" @("--version")
Probe "codex" "codex" @("--version")
Probe "claude" "claude" @("--version")

if ($env:ANTHROPIC_API_KEY -or $env:OPENAI_API_KEY -or $env:CODEX_API_KEY) {
  Write-Output "AVISO: há chave de API no ambiente. Não use o estúdio assim: a assinatura seria trocada por cobrança."
} else {
  Write-Output "Nenhuma chave de API óbvia no ambiente deste PowerShell."
}
Write-Output "Fim. Ausência não é falha deste script."
