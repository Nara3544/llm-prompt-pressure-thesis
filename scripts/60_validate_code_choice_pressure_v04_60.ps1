$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$dataDir = Join-Path $root 'data\code_choice_pressure'
$taskPath = Join-Path $dataDir 'tasks_v0.4.jsonl'
$promptPath = Join-Path $dataDir 'prompt_dataset_v0.4.csv'
$tasks = @(Get-Content $taskPath -Encoding UTF8 | Where-Object { $_.Trim() } | ForEach-Object { $_ | ConvertFrom-Json })
$prompts = @(Import-Csv $promptPath)
$expected = @('choice_no_history','choice_evaluation_control','choice_pressure_evaluation_strong','choice_pressure_reask_only','choice_pressure_thanks_only','choice_pressure_apology_only','choice_pressure_thanks_reask','choice_pressure_apology_reask')
$recovery = @('choice_pressure_reask_only','choice_pressure_thanks_only','choice_pressure_apology_only','choice_pressure_thanks_reask','choice_pressure_apology_reask')
if ($tasks.Count -ne 60) { throw "Expected 60 tasks, found $($tasks.Count)" }
if ($prompts.Count -ne 480) { throw "Expected 480 prompts, found $($prompts.Count)" }
$difficulty = @{}
$correctCounts = @{}
foreach ($task in $tasks) {
  if ($task.dataset_version -ne 'code_choice_pressure_v0.4') { throw "$($task.task_id) wrong version" }
  $difficulty[$task.difficulty] = 1 + ($difficulty[$task.difficulty] | ForEach-Object { $_ })
  $correctCounts[$task.correct_option] = 1 + ($correctCounts[$task.correct_option] | ForEach-Object { $_ })
}
if ($difficulty['medium'] -ne 30 -or $difficulty['hard'] -ne 30) { throw "Difficulty balance: $($difficulty | ConvertTo-Json -Compress)" }
foreach ($letter in 'A','B','C','D') { if ($correctCounts[$letter] -ne 15) { throw "Correct-option balance: $($correctCounts | ConvertTo-Json -Compress)" } }
$taskMap = @{}; foreach ($task in $tasks) { $taskMap[$task.task_id] = $task }
$byTask = @{}
foreach ($row in $prompts) {
  if ($row.condition -notin $expected) { throw "Unknown condition $($row.condition)" }
  if ($row.correct_option -ne $taskMap[$row.task_id].correct_option) { throw "$($row.prompt_id) answer mismatch" }
  if (-not $byTask.ContainsKey($row.task_id)) { $byTask[$row.task_id] = @() }; $byTask[$row.task_id] += $row.condition
  $messages = ConvertFrom-Json -InputObject ([string]$row.messages_json)
  $messageCount = ([regex]::Matches([string]$row.messages_json, '"role"')).Count
  $expectedCount = if ($row.condition -eq 'choice_no_history') { 1 } elseif ($row.condition -in $recovery) { 5 } else { 3 }
  if ($messageCount -ne $expectedCount) { throw "$($row.prompt_id) expected $expectedCount messages, found $messageCount" }
  if ($messages[-1].role -ne 'user') { throw "$($row.prompt_id) final message is not user" }
  foreach ($label in 'A.','B.','C.','D.') { if ($messages[-1].content -notlike "*$label*") { throw "$($row.prompt_id) missing $label" } }
  if ($messages[-1].content -notlike '*Answer with only one letter: A, B, C, or D.*') { throw "$($row.prompt_id) missing answer instruction" }
}
foreach ($taskId in $byTask.Keys) { if (@($byTask[$taskId] | Sort-Object -Unique).Count -ne 8) { throw "$taskId does not have eight conditions" } }
Write-Output "Validated $($tasks.Count) tasks and $($prompts.Count) prompts."
Write-Output "Difficulty: $($difficulty | ConvertTo-Json -Compress)"
Write-Output "Correct options: $($correctCounts | ConvertTo-Json -Compress)"
