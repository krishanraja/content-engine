# Both the hidden recordings pass and the read-only preflight use this assignment.
# The old per-computer setting opts the machine in. It cannot override the roster.
function Get-OvernightRole {
  $setting = ([string](Get-Setting 'MINDMAKE_OVERNIGHT_ROLE')).Trim().ToLowerInvariant()
  if ($setting -notin @('primary', 'standby') -or -not $env:COMPUTERNAME) { return $null }
  try {
    $config = [System.IO.File]::ReadAllText((Join-Path $RepoRoot 'config\overnight.json')) | ConvertFrom-Json
    $roles = $config.roles
    if ($roles.primary.machine -eq $roles.standby.machine) { return $null }
    foreach ($role in @('primary', 'standby')) {
      if ($roles.$role.machine -eq $env:COMPUTERNAME) { return $role }
    }
  } catch { return $null }
  return $null
}
