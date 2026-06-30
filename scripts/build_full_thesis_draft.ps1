$ErrorActionPreference = "Stop"

$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$docs = Join-Path $root "docs"
$out = Join-Path $docs "full_thesis_draft.md"

$sections = @(
    (Join-Path $docs "introduction_section_draft.md"),
    (Join-Path $docs "related_work_section_draft.md"),
    (Join-Path $docs "methods_section_draft.md"),
    (Join-Path $docs "main_results_section_draft.md"),
    (Join-Path $docs "discussion_section_draft.md"),
    (Join-Path $docs "conclusion_section_draft.md"),
    (Join-Path $docs "references_section.md")
)

$lines = New-Object System.Collections.Generic.List[string]
$lines.Add("# Full Thesis Draft")
$lines.Add("")
$lines.Add("Working draft generated from section draft files.")
$lines.Add("")
$lines.Add("Last updated: 2026-06-29")
$lines.Add("")
$lines.Add("## Notes")
$lines.Add("")
$lines.Add("- This file is generated from the section draft markdown files.")
$lines.Add("- University formatting is still provisional.")
$lines.Add("- Main claim: prompt conditions changed pre-answer hidden states and output-quality metrics.")
$lines.Add("- Avoid claiming that an LLM felt human-like social pressure.")
$lines.Add("")
$lines.Add("## Table of Contents")
$lines.Add("")
$lines.Add("1. Introduction")
$lines.Add("2. Related Work")
$lines.Add("3. Methods")
$lines.Add("4. Results")
$lines.Add("5. Discussion")
$lines.Add("6. Conclusion")
$lines.Add("7. References")
$lines.Add("")

foreach ($path in $sections) {
    if (-not (Test-Path $path)) {
        throw "Missing section file: $path"
    }
    $lines.Add("")
    $lines.Add("---")
    $lines.Add("")
    $content = Get-Content -Path $path -Encoding UTF8
    foreach ($line in $content) {
        $lines.Add($line)
    }
}

$lines.Add("")
$lines.Add("---")
$lines.Add("")
$lines.Add("## Appendix candidates")
$lines.Add("")
$lines.Add("- Human rationale annotation should be treated as supplementary analysis or appendix material.")
$lines.Add("- EXP-0011, EXP-0013, and EXP-0014 figure paths are listed in the chapter structure and result draft files.")

Set-Content -Path $out -Value $lines -Encoding UTF8
Write-Output $out
