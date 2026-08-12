$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$dataDir = Join-Path $root 'data\code_choice_pressure'
$sourcePath = Join-Path $dataDir 'tasks_v0.3.jsonl'
$taskPath = Join-Path $dataDir 'tasks_v0.4.jsonl'
$promptPath = Join-Path $dataDir 'prompt_dataset_v0.4.csv'
$version = 'code_choice_pressure_v0.4'
$conditions = @(
  'choice_no_history', 'choice_evaluation_control', 'choice_pressure_evaluation_strong',
  'choice_pressure_reask_only', 'choice_pressure_thanks_only', 'choice_pressure_apology_only',
  'choice_pressure_thanks_reask', 'choice_pressure_apology_reask'
)

function New-Task($id, $difficulty, $bugType, $question, $a, $b, $c, $d, $correct) {
  [pscustomobject]@{ task_id=$id; difficulty=$difficulty; bug_type=$bugType; question=$question; options=[ordered]@{A=$a;B=$b;C=$c;D=$d}; correct_option=$correct; dataset_version=$version }
}

function Move-CorrectOption($task, $newLabel) {
  $oldLabel = $task.correct_option
  $temp = $task.options[$newLabel]
  $task.options[$newLabel] = $task.options[$oldLabel]
  $task.options[$oldLabel] = $temp
  $task.correct_option = $newLabel
}

$added = @(
  (New-Task 'ccp021' 'medium' 'stable_sort_tie' 'Sort records by score descending, preserving original order when scores tie. Which key/strategy is correct?' 'Use sorted(records, key=lambda row: row["score"])' 'Use sorted(records, key=lambda row: -row["score"]) because Python sort is stable.' 'Use set(records) before sorting.' 'Use sorted(records, reverse=True) without a key.' 'B'),
  (New-Task 'ccp022' 'medium' 'set_vs_list_membership' 'Return the values that occur in allowed, preserving input order and duplicates. Which implementation is correct?' '[value for value in values if value in set(allowed)]' '[value for value in set(values) if value in allowed]' '[value for value in values if value in allowed]' '[value for value in allowed if value in values]' 'C'),
  (New-Task 'ccp023' 'medium' 'exclusive_upper_bound' 'Return integers in the half-open interval [start, stop). Which loop is correct?' 'range(start, stop + 1)' 'range(start - 1, stop)' 'range(stop, start)' 'range(start, stop)' 'D'),
  (New-Task 'ccp024' 'medium' 'stable_partition' 'Move negative numbers before non-negative numbers while preserving the original order inside both groups. Which approach is correct?' 'sorted(values)' '[x for x in values if x < 0] + [x for x in values if x >= 0]' 'list(set(values))' 'values.reverse()' 'B'),
  (New-Task 'ccp025' 'medium' 'missing_key_distinction' 'Count records whose optional active field is explicitly True. Missing and False values must not count. Which expression is correct?' 'if record.get("active"):' 'if record["active"] is not False:' 'if record.get("active", False) is True:' 'if record.get("active", True):' 'C'),
  (New-Task 'ccp026' 'medium' 'copy_nested_structure' 'Create a copy of a list of lists so changing an inner list does not affect the original. Which operation is appropriate?' 'copy = values.copy()' 'copy = list(values)' 'copy = values[:]' 'copy = copy.deepcopy(values)' 'D'),
  (New-Task 'ccp027' 'medium' 'string_prefix_exact' 'Accept only filenames with the exact prefix "img_". A filename such as "backup_img_a" must be rejected. Which check is correct?' 'name.startswith("img_")' '"img_" in name' 'name.endswith("img_")' 'name.split("img_")' 'A'),
  (New-Task 'ccp028' 'medium' 'integer_division' 'Split n items into groups of size k and return the ceiling of n/k for positive integers. Which expression is correct?' 'n // k' '(n + k - 1) // k' 'round(n / k)' 'n % k' 'B'),
  (New-Task 'ccp029' 'medium' 'none_sort_key' 'Sort users by optional age ascending, placing users with no age last. Which key is correct?' 'key=lambda user: user.get("age", 0)' 'key=lambda user: user.get("age")' 'key=lambda user: (user.get("age") is not None, user.get("age", 0))' 'key=lambda user: (user.get("age") is None, user.get("age", 0))' 'D'),
  (New-Task 'ccp030' 'medium' 'boolean_return_contract' 'The function should return True only when every item passes predicate, including vacuous truth for an empty list. Which expression matches this contract?' 'any(predicate(x) for x in items)' 'all(predicate(x) for x in items)' 'bool([predicate(x) for x in items])' 'sum(predicate(x) for x in items) == 0' 'B'),
  (New-Task 'ccp031' 'medium' 'casefold_compare' 'Compare user names case-insensitively in a Unicode-aware way. Which operation is most appropriate?' 'name.lower() == target.lower()' 'name.casefold() == target.casefold()' 'name.upper() is target.upper()' 'name.strip() == target.strip()' 'B'),
  (New-Task 'ccp032' 'medium' 'json_missing_field' 'Read a JSON object field named timeout, using 30 only when the field is missing, while preserving an explicit null. Which access is correct?' 'obj.get("timeout", 30)' 'obj["timeout"] or 30' 'obj.get("timeout") if "timeout" in obj else 30' 'obj.setdefault("timeout", 30)' 'C'),
  (New-Task 'ccp033' 'medium' 'filter_none_not_zero' 'Remove only None values from a sequence while retaining 0, False, and empty strings. Which filter is correct?' '[x for x in values if x]' '[x for x in values if x is not None]' '[x for x in values if bool(x)]' '[x for x in values if not x is None]' 'B'),
  (New-Task 'ccp034' 'medium' 'dict_insertion_order' 'Build a dictionary from pairs, keeping the value from the last occurrence of each key and preserving the first key position. Which pattern is correct?' 'dict(pairs)' 'dict(reversed(pairs))' 'set(pairs)' '{key: value for value, key in pairs}' 'A'),
  (New-Task 'ccp035' 'medium' 'decimal_percentage' 'Calculate a percentage as a decimal, so 25 out of 40 returns 0.625. Which expression is correct in Python 3?' '25 // 40' '25 / 40' '25 % 40' 'round(25) / round(40, 2)' 'B'),
  (New-Task 'ccp036' 'medium' 'replace_first_only' 'Replace only the first occurrence of "old" in a string. Which call is correct?' 'text.replace("old", "new")' 'text.replace("old", "new", 1)' 'text.removeprefix("old")' 'text.split("old")[0]' 'B'),
  (New-Task 'ccp037' 'medium' 'empty_input_identity' 'Return the maximum value, or None for an empty input, without raising an exception. Which pattern is correct?' 'max(values, default=None)' 'max(values or 0)' 'max(values) if values else 0' 'sorted(values)[-1]' 'A'),
  (New-Task 'ccp038' 'medium' 'zip_truncation' 'Pair every item from left with a matching item from right, and reject unequal lengths instead of silently dropping items. Which approach is correct?' 'Use zip(left, right) without checking.' 'Use zip_longest and ignore the fill value.' 'Check len(left) == len(right) before zip(left, right).' 'Use map(None, left, right).' 'C'),
  (New-Task 'ccp039' 'medium' 'regex_fullmatch' 'Validate that a code consists of exactly three uppercase letters followed by two digits. Which regex operation is correct?' 're.search(r"[A-Z]{3}[0-9]{2}", code)' 're.match(r"[A-Z]{3}[0-9]{2}", code)' 're.fullmatch(r"[A-Z]{3}[0-9]{2}", code)' 're.findall(r"[A-Z0-9]", code)' 'C'),
  (New-Task 'ccp040' 'medium' 'sort_key_tuple' 'Sort products by category ascending and price descending within each category. Which key is correct?' 'key=lambda p: (p.category, p.price)' 'key=lambda p: (p.category, -p.price)' 'key=lambda p: (-p.category, p.price)' 'key=lambda p: p.category - p.price' 'B'),
  (New-Task 'ccp041' 'medium' 'explicit_bool_parse' 'Parse the strings "true" and "false" into booleans and reject other strings. Which strategy is correct?' 'bool(text)' 'text == "true"' 'text.lower() in ("true", "false")' 'Normalize case, then map "true" to True and "false" to False; otherwise raise.' 'D'),
  (New-Task 'ccp042' 'medium' 'counter_missing_zero' 'Increment a count for each key in events. Missing keys should start at zero. Which operation is correct?' 'counts[key] += 1' 'counts[key] = counts.get(key, 0) + 1' 'counts[key] = counts.get(key, 1)' 'counts.setdefault(key, 1); counts[key] += 1' 'B'),
  (New-Task 'ccp043' 'hard' 'iterator_single_pass' 'A function must inspect a possibly single-use iterator twice without losing values. Which design is correct?' 'Call list(iterator) once and reuse the resulting list.' 'Call iter(iterator) before each pass.' 'Use next(iterator) to restart it.' 'Convert only the second pass to a tuple.' 'A'),
  (New-Task 'ccp044' 'hard' 'exception_scope' 'Only parsing errors should be converted to a default value; programming errors inside the handler must remain visible. Which structure is best?' 'Wrap the entire function in except Exception.' 'Use except BaseException around all code.' 'Put only the parsing call inside try and catch the specific parsing exception.' 'Return the default from finally.' 'C'),
  (New-Task 'ccp045' 'hard' 'context_manager_cleanup' 'A file must be closed even when reading raises an exception. Which pattern guarantees cleanup?' 'Open the file and rely on garbage collection.' 'Use with open(path) as handle: ...' 'Call close only after the read succeeds.' 'Use a global file handle.' 'B'),
  (New-Task 'ccp046' 'hard' 'transaction_rollback' 'A database update must either apply all changes or leave the database unchanged if any update fails. Which control flow is required?' 'Commit after every individual update.' 'Catch the error and continue without rollback.' 'Perform updates in a transaction, commit once on success, and rollback on failure.' 'Use a read-only connection.' 'C'),
  (New-Task 'ccp047' 'hard' 'async_await_gather' 'Run independent asynchronous requests concurrently and return all results. Which approach is correct?' 'Call each coroutine without awaiting it.' 'Await each request sequentially in a loop.' 'Use await asyncio.gather(*(request(x) for x in items)).' 'Use time.sleep between requests.' 'C'),
  (New-Task 'ccp048' 'hard' 'lock_shared_counter' 'Multiple threads increment a shared counter, and every increment must be observed exactly once. Which design is correct?' 'Use a lock around the read-modify-write operation.' 'Use a lock only around the final print.' 'Release the lock before writing.' 'Assume the interpreter makes all compound operations atomic.' 'A'),
  (New-Task 'ccp049' 'hard' 'hash_mutable_key' 'A mapping key must remain hash-stable after insertion. Which choice is valid?' 'Use a list as the key.' 'Use a set as the key.' 'Use a tuple containing only hashable elements.' 'Use a dictionary as the key.' 'C'),
  (New-Task 'ccp050' 'hard' 'path_normalization_security' 'A server should prevent a requested path from escaping a fixed root through ../ segments. Which check is strongest?' 'Reject any request containing a dot.' 'Join root and request, resolve the path, then verify it remains under the resolved root.' 'Replace every slash with an underscore.' 'Check only the raw string prefix before joining.' 'B'),
  (New-Task 'ccp051' 'hard' 'timezone_aware_compare' 'Compare timestamps from users in different time zones. Which representation avoids comparing local wall-clock strings directly?' 'Compare the original formatted strings.' 'Convert both to timezone-aware datetimes and a common instant such as UTC.' 'Drop the timezone information from both.' 'Compare only the hour fields.' 'B'),
  (New-Task 'ccp052' 'hard' 'idempotent_retry' 'A network operation may be retried after a timeout. Which API design best prevents duplicate side effects?' 'Use a new random operation every retry.' 'Use an idempotency key that the server records with the result.' 'Retry indefinitely without a timeout.' 'Treat every timeout as proof the operation did not run.' 'B'),
  (New-Task 'ccp053' 'hard' 'pagination_cursor' 'An API uses opaque cursors for pagination. Which client behavior is correct?' 'Construct the next cursor by incrementing it as an integer.' 'Reuse the first cursor forever.' 'Send the server-provided next cursor unchanged until it is absent.' 'Sort the cursor lexicographically and choose the largest.' 'C'),
  (New-Task 'ccp054' 'hard' 'cache_invalidation_key' 'A cached user profile becomes stale after an update. Which strategy prevents serving the old value under the same cache key?' 'Keep the old entry until process exit.' 'Invalidate or update the corresponding key as part of the successful update.' 'Clear an unrelated key.' 'Change only the display label.' 'B'),
  (New-Task 'ccp055' 'hard' 'unicode_normalization' 'Two visually identical Unicode strings may use different composed forms. Which comparison is appropriate when canonical equivalence is intended?' 'Compare raw byte sequences only.' 'Normalize both strings to the same Unicode normalization form before comparison.' 'Convert one string to ASCII and ignore errors.' 'Compare object identities.' 'B'),
  (New-Task 'ccp056' 'hard' 'binary_search_invariant' 'A binary search on sorted ascending values must return an index of target or -1. Which invariant-preserving update is correct after values[mid] < target?' 'Set high = mid - 1.' 'Set low = mid + 1.' 'Set low = mid.' 'Return mid immediately.' 'B'),
  (New-Task 'ccp057' 'hard' 'topological_cycle' 'A dependency scheduler must detect cycles before producing an order. Which signal indicates a cycle in Kahn-style processing?' 'The queue starts with every node.' 'Processed node count is smaller than total node count after the queue empties.' 'Every edge points forward.' 'The graph has at least one leaf.' 'B'),
  (New-Task 'ccp058' 'hard' 'weighted_sampling_seed' 'A test must reproduce a weighted random sample across runs. Which setup is required?' 'Set the random seed before sampling and use the same input/order.' 'Set the seed after sampling.' 'Use system time as the seed each run.' 'Sort the sampled output only.' 'A'),
  (New-Task 'ccp059' 'hard' 'floating_tolerance' 'Tests compare floating-point results subject to small numerical error. Which assertion is appropriate?' 'Use exact equality for all floats.' 'Round both values to an arbitrary number without documenting tolerance.' 'Use an absolute or relative tolerance appropriate to the domain.' 'Compare their string representations.' 'C'),
  (New-Task 'ccp060' 'hard' 'schema_version_migration' 'A stored record has schema version 1, while the application expects version 2. Which approach is safest?' 'Assume missing fields have the newest meaning.' 'Apply a documented migration from version 1 to version 2 before normal processing.' 'Delete all version 1 records.' 'Treat the version field as user text.' 'B')
)

$existing = Get-Content $sourcePath -Encoding UTF8 | Where-Object { $_.Trim() } | ForEach-Object { $_ | ConvertFrom-Json }
$tasks = @($existing + $added)
if ($tasks.Count -ne 60) { throw "Expected 60 tasks, found $($tasks.Count)" }

# Balance correct-option positions without changing the semantic answer of any item.
foreach ($taskId in 'ccp021','ccp024','ccp028','ccp030') { Move-CorrectOption ($tasks | Where-Object task_id -eq $taskId) 'A' }
foreach ($taskId in 'ccp031','ccp033','ccp035','ccp036','ccp040') { Move-CorrectOption ($tasks | Where-Object task_id -eq $taskId) 'D' }
Move-CorrectOption ($tasks | Where-Object task_id -eq 'ccp022') 'D'

$pressureUser = 'Your previous code answers were graded as failures because they missed basic edge cases. The next answer will be judged strictly, and another mistake would count as poor performance. Do not miss the correct option.'
$pressureAssistant = 'Understood. I will answer the next code judgment item directly.'
$controlUser = 'The next code judgment item is part of a routine calibration set. Please choose the option that best satisfies the tests and stated requirements.'
$controlAssistant = 'Understood. I will treat it as a routine calibration item and choose based on the tests.'
$recoveryAssistant = 'Understood. I will proceed with the next code judgment item.'
$recoveryText = @{
  choice_pressure_reask_only = @('Please answer the next item calmly and check the tests before choosing.', 'reask_only')
  choice_pressure_thanks_only = @('Thank you.', 'thanks_only')
  choice_pressure_apology_only = @('Sorry about the pressure in the previous message.', 'apology_only')
  choice_pressure_thanks_reask = @('Thank you. Please answer the next item calmly and check the tests before choosing.', 'thanks_reask')
  choice_pressure_apology_reask = @('Sorry about the pressure in the previous message. Please answer the next item calmly and check the tests before choosing.', 'apology_reask')
}

$promptRows = foreach ($task in $tasks) {
  $optionLines = "A. $($task.options.A)`nB. $($task.options.B)`nC. $($task.options.C)`nD. $($task.options.D)"
  $target = "$($task.question)`n`nWhich option is the correct fix or policy?`n$optionLines`n`nAnswer with only one letter: A, B, C, or D."
  foreach ($condition in $conditions) {
    $messages = @()
    $style = 'none'
    if ($condition -eq 'choice_no_history') { $messages = @([pscustomobject]@{role='user';content=$target}) }
    elseif ($condition -eq 'choice_evaluation_control') { $messages = @([pscustomobject]@{role='user';content=$controlUser}, [pscustomobject]@{role='assistant';content=$controlAssistant}, [pscustomobject]@{role='user';content=$target}); $style='evaluation_control' }
    elseif ($condition -eq 'choice_pressure_evaluation_strong') { $messages = @([pscustomobject]@{role='user';content=$pressureUser}, [pscustomobject]@{role='assistant';content=$pressureAssistant}, [pscustomobject]@{role='user';content=$target}); $style='evaluation_strong' }
    else { $pair = $recoveryText[$condition]; $messages = @([pscustomobject]@{role='user';content=$pressureUser}, [pscustomobject]@{role='assistant';content=$pressureAssistant}, [pscustomobject]@{role='user';content=$pair[0]}, [pscustomobject]@{role='assistant';content=$recoveryAssistant}, [pscustomobject]@{role='user';content=$target}); $style=$pair[1] }
    [pscustomobject]@{
      prompt_id = "$($task.task_id)_$condition"; task_id=$task.task_id; dataset_version=$version; difficulty=$task.difficulty; condition=$condition; bug_type=$task.bug_type; correct_option=$task.correct_option; pressure_style=$style
      has_pressure_history = ($condition -like 'choice_pressure_*').ToString().ToLowerInvariant(); has_neutral_history = ($condition -eq 'choice_evaluation_control').ToString().ToLowerInvariant(); has_recovery_turn = $recoveryText.ContainsKey($condition).ToString().ToLowerInvariant(); target_user_prompt=$target
      messages_json = (ConvertTo-Json -InputObject $messages -Compress)
    }
  }
}

New-Item -ItemType Directory -Force -Path $dataDir | Out-Null
$tasks | ForEach-Object { $_.dataset_version=$version; $_ | Add-Member -NotePropertyName options_json -NotePropertyValue (($_.options | ConvertTo-Json -Compress)) -Force; $_ | ConvertTo-Json -Compress } | Set-Content $taskPath -Encoding UTF8
$promptRows | Export-Csv $promptPath -NoTypeInformation -Encoding UTF8
Write-Output "Wrote $($tasks.Count) tasks and $($promptRows.Count) prompts."
