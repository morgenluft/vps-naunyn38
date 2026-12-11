$out = "VPS_Kontext_Aktuell.txt"
$files = git ls-files *.md *.py *.json web/index.html tests/protokolle/*.csv
$sb = [System.Text.StringBuilder]::new()
[void]$sb.AppendLine("===== GIT STATUS & LETZTE COMMITS =====")
[void]$sb.AppendLine((git status -s | Out-String))
[void]$sb.AppendLine((git log -n 5 --oneline | Out-String))
[void]$sb.AppendLine("===== AKTUELLER GIT DIFF =====")
[void]$sb.AppendLine((git diff | Out-String))
foreach ($f in $files) {
  [void]$sb.AppendLine("`n===== DATEI: $f =====")
  [void]$sb.AppendLine([System.IO.File]::ReadAllText((Resolve-Path $f), [System.Text.Encoding]::UTF8))
}
[System.IO.File]::WriteAllText((Join-Path $PWD $out), $sb.ToString(), [System.Text.Encoding]::UTF8)
Write-Host "Fertig: $out erstellt."