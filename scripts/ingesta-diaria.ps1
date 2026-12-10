# Ingesta diaria (spec 014, D-161). La tarea programada de Windows despierta el PC y ejecuta este script, que
# levanta Docker, espera al fin de la pasada y deja que el PC vuelva a dormirse.
#
# Registrar (una vez, en una consola de administradora):  .\scripts\ingesta-diaria.ps1 -Registrar -Hora 04:00
# Ejecutar a mano:                                        .\scripts\ingesta-diaria.ps1
# Quitar:                     Unregister-ScheduledTask -TaskName 'Horma ingesta diaria' -Confirm:$false
param(
    [switch]$Registrar,
    [string]$Hora = '04:00',
    [int]$HorasMaximas = 6
)
$ErrorActionPreference = 'Stop'
$raiz = Split-Path -Parent $PSScriptRoot

if ($Registrar) {
    $accion = New-ScheduledTaskAction -Execute (Get-Command pwsh).Source `
        -Argument "-NoProfile -WindowStyle Minimized -ExecutionPolicy Bypass -File `"$PSCommandPath`"" -WorkingDirectory $raiz
    $cuando = New-ScheduledTaskTrigger -Daily -At $Hora
    $ajustes = New-ScheduledTaskSettingsSet -WakeToRun -StartWhenAvailable -AllowStartIfOnBatteries `
        -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours ($HorasMaximas + 1))
    Register-ScheduledTask -TaskName 'Horma ingesta diaria' -Action $accion -Trigger $cuando `
        -Settings $ajustes -Force | Out-Null
    Write-Output "Registrada a las $Hora. Revisa que el plan de energía permita los temporizadores de reactivación."
    return
}

$registro = Join-Path $raiz 'ingesta-diaria.log'
function Write-Registro($texto) { "$(Get-Date -Format 's') $texto" | Add-Content -Path $registro }

# Mientras dure la pasada, Windows no suspende el equipo.
$energia = Add-Type -Name Energia -Namespace Horma -PassThru -MemberDefinition `
    '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint estado);'
$continuo = [uint32]'0x80000000'
$energia::SetThreadExecutionState($continuo -bor 1) | Out-Null  # 1 = el sistema no se duerme

try {
    Set-Location $raiz
    docker info *> $null
    if ($LASTEXITCODE -ne 0) {
        Start-Process (Join-Path $env:ProgramFiles 'Docker\Docker\Docker Desktop.exe')
        $limite = (Get-Date).AddMinutes(10)
        do { Start-Sleep -Seconds 10; docker info *> $null } while ($LASTEXITCODE -ne 0 -and (Get-Date) -lt $limite)
        if ($LASTEXITCODE -ne 0) { throw 'Docker no arrancó en 10 minutos.' }
    }
    docker compose --profile ingesta --profile navegador up -d
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo levantar la aplicación.' }
    Write-Registro 'En marcha.'

    # El programador del worker mira cada 5 minutos: se espera a que cree las ejecuciones y a que no quede
    # ninguna, dos veces seguidas.
    # También a los lotes: dormido, el worker no los recoge ni manda el siguiente. Con el tope del día gastado no
    # queda ninguno en camino.
    # Y a las fuentes que vencen en la próxima media hora (con alguna pasada completa ya, es decir, aptas) o que
    # se cortaron por tiempo y el programador aún no ha relanzado (5b, D-279): sin esto, el «Pasada terminada.»
    # llegaba con fuentes a punto de empezar.
    $ultima = "(select u.creada_en from ejecuciones_ingesta u where u.fuente_id = f.id order by u.id desc limit 1)"
    $vencen = "(select count(*) from fuentes f where f.activa and exists (select 1 from ejecuciones_ingesta c " +
        "where c.fuente_id = f.id and c.completa) and $ultima + make_interval(mins => coalesce(f.cada_horas, 24) * 60 - 60) " +
        "<= now() + interval '30 minutes')"
    $consulta = "select (select count(*) from ejecuciones_ingesta where estado in ('pendiente', 'en_curso')) + " +
        "(select count(*) from ofertas where analisis = 'en_lote') + $vencen"
    $inicio = (Get-Date).ToUniversalTime().ToString('yyyy-MM-dd HH:mm:ss') + '+00'
    $fin = (Get-Date).AddHours($HorasMaximas)
    Start-Sleep -Seconds 420
    $vacias = 0
    while ($vacias -lt 2 -and (Get-Date) -lt $fin) {
        $n = docker compose exec -T postgres sh -c "psql -U `"`$POSTGRES_USER`" -d `"`$POSTGRES_DB`" -Atc `"$consulta`""
        if ($LASTEXITCODE -eq 0 -and "$n".Trim() -eq '0') { $vacias++ } else { $vacias = 0 }
        Start-Sleep -Seconds 360
    }
    # Por fuente (D-279): «Pasada terminada.» solo si cada fuente que corrió acabó su última ejecución completa.
    $abiertas = ''
    if ($vacias -ge 2) {
        $sinCerrar = "select string_agg(f.nombre, ', ' order by f.nombre) from fuentes f join lateral (select completa " +
            "from ejecuciones_ingesta e where e.fuente_id = f.id and e.creada_en >= '$inicio' order by e.id desc limit 1) u " +
            "on true where not u.completa"
        $abiertas = "$(docker compose exec -T postgres sh -c "psql -U `"`$POSTGRES_USER`" -d `"`$POSTGRES_DB`" -Atc `"$sinCerrar`"")".Trim()
    }
    Write-Registro ($(if ($vacias -lt 2) { "Sin terminar tras $HorasMaximas h." }
                      elseif ($abiertas) { "Pasada terminada, con fuentes sin cerrar completas: $abiertas." }
                      else { 'Pasada terminada.' }))
}
catch {
    Write-Registro "Error: $($_.Exception.Message)"
    exit 1
}
finally {
    $energia::SetThreadExecutionState($continuo) | Out-Null  # el PC vuelve a poder dormirse
}
