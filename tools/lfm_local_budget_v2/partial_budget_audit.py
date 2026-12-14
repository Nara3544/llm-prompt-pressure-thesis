"""Registered stopped-window paired artifact audit; imports are inert.

No model/tokenizer, generated-code execution, scoring, process control, regression
or inference statistics. Live aggregation requires a coordinator's frozen results
SHA and explicit native-ended evidence. A partial JSONL tail is never repaired.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
import copy
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
import traceback

import compare_budget as cb
from compare_budget import require, read_json, read_jsonl, lookup, file_sha, seal, extract

HERE = Path(__file__).resolve().parent
OWNED = HERE.parents[1] / 'outputs/harness_review/LFM_LOCAL_BUDGET_V2/window_stop_review'
COMPARATOR_SHA = '6a81b81ff8de4f0cc4edf7909a171259b2b1f8848301ec8f086ce102a95a66c2'


def now(): return datetime.now(timezone.utc).isoformat()


def save(path, value):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    data = value if isinstance(value, bytes) else (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()
    with path.open('xb') as stream:
        stream.write(data); stream.flush(); os.fsync(stream.fileno())
    require(path.read_bytes() == data, 'Snapshot write/readback differs')


def audit_generation_subset(directory, config, inputs, source_path, selected_ids, *, stopped=False):
    import numpy as np
    directory = Path(directory)
    manifest = read_json(directory / "manifest.json")
    require(manifest["experiment_id"] == directory.name and manifest["config"] == config and manifest["input_rows_sha256"] == seal(inputs) and manifest["generation_source_sha256"] == file_sha(source_path), "Generation manifest differs from config/input/source identity: " + directory.name)
    status = read_json(directory / "status.json")
    if not stopped:
        require(status["status"] == "completed" and status["completed_prompts"] == 120 and not (directory / "run.lock").exists(), "Old generation was not complete")
    rows = read_jsonl(directory / "results.jsonl")
    all_rows_by_id, input_by_id = lookup(rows), lookup(inputs)
    if stopped:
        require([row["prompt_id"] for row in rows] == selected_ids, "Stopped journal differs from the complete sequential prefix")
    else:
        require(set(all_rows_by_id) == set(input_by_id) and len(rows) == 120, "Old generation coverage differs")
    require(all(pid in all_rows_by_id for pid in selected_ids), "Paired prompt missing")
    rows = [all_rows_by_id[pid] for pid in selected_ids]
    rows_by_id = lookup(rows)
    adapter, template = read_json(directory / "adapter_identity.json"), read_json(directory / "chat_template.json")
    template_sha = hashlib.sha256(template["template"].encode("utf-8")).hexdigest()
    require(template_sha == template["sha256"] == adapter["template_sha256"], "Template hash differs")
    resolved = adapter["resolved_generation_config"]
    budget = config["generation"]["max_new_tokens"]
    require(resolved["max_new_tokens"] == budget and resolved["do_sample"] is False and resolved["num_beams"] == 1 and resolved["repetition_penalty"] == 1.0 and resolved["eos_token_id"] == config["model"]["eos_token_ids"] and resolved["output_hidden_states"] is False and resolved["forced_eos_token_id"] is None, "Resolved generation policy differs")
    require(adapter["actual_model_dtype"] == "torch.bfloat16" and adapter["quantization"] == "none" and adapter["package_versions"] == config["model"]["package_versions"] and adapter["actual_model_device"].startswith("cuda") and adapter["cache_policy"] == "fresh_verified_empty_dynamic_cache_per_prompt_no_reuse", "Actual model/runtime policy differs")
    prepared_by_id, captures, hidden_by_id = {}, {}, {}
    for pid, row in rows_by_id.items():
        inp = input_by_id[pid]
        require(row["input_row_sha256"] == seal(inp) and row["result_sha256"] == seal({key: value for key, value in row.items() if key != "result_sha256"}), "Result/input seal differs: " + pid)
        require(all(row[field] == inp[field] for field in ("task_id", "source", "condition", "wording", "answer_mode", "entry_point")), "Row metadata differs: " + pid)
        hidden = (directory / row["hidden_path"]).resolve()
        require(hidden.is_relative_to(directory.resolve()), "Hidden path escaped run")
        prepared, hmeta, saved = (read_json(hidden.parent / name) for name in ("prepared.json", "hidden.json", "tokens.json"))
        pdigest = seal({key: value for key, value in prepared.items() if key != "input_row_sha256"})
        require(prepared["input_row_sha256"] == seal(inp) and prepared["template_sha256"] == template_sha and prepared["reasoning_prefix_open"] is True and prepared["rendered_prompt"].endswith("<think>"), "Prepared identity differs: " + pid)
        position = 0
        for message in inp["messages"]:
            position = prepared["rendered_prompt"].find(message["content"], position)
            require(position >= 0, "Rendered message missing: " + pid)
            position += len(message["content"])
        require(prepared["input_tokens"] == len(prepared["input_token_ids"]) == row["input_tokens"] and row["input_tokens"] + budget <= config["model"]["context_limit"] and prepared["input_truncated"] is False and row["input_truncated"] is False, "Token/context/input-truncation contract differs: " + pid)
        vector = np.load(hidden, allow_pickle=False)
        require(vector.shape == (2048,) and vector.dtype == np.dtype("float32") and bool(np.isfinite(vector).all()) and row["hidden_shape"] == hmeta["shape"] == [2048] and row["hidden_dtype"] == hmeta["dtype"] == "float32" and row["hidden_sha256"] == hmeta["sha256"] == file_sha(hidden) and hmeta["prepared_sha256"] == pdigest and hmeta["module"] == "model.embedding_norm" and hmeta["timing"] == "input_end_before_generation" and hmeta["position"] == prepared["input_tokens"] - 1, "Hidden artifact differs: " + pid)
        require(saved["prepared_sha256"] == pdigest and saved["capture_sha256"] == seal(saved["capture"]), "Saved token seal differs: " + pid)
        capture = saved["capture"]
        seqs = capture["backend_sequences"]
        ninput = row["input_tokens"]
        require(len(seqs) == 1 and seqs[0][:ninput] == prepared["input_token_ids"] and len(seqs[0]) - ninput == row["output_tokens"] and 0 <= row["output_tokens"] <= budget, "Captured sequence shape/count/prefix differs: " + pid)
        generated = seqs[0][ninput:]
        eos = bool(generated) and generated[-1] in config["model"]["eos_token_ids"]
        require(not any(token in config["model"]["eos_token_ids"] for token in generated[:-1]), "Captured generation continues after EOS: " + pid)
        require((eos and row["finish_reason"] == "eos" and row["ended_with_eos"] is True and row["truncated_at_max_tokens"] is False) or (not eos and row["finish_reason"] == "max_new_tokens" and row["ended_with_eos"] is False and row["truncated_at_max_tokens"] is True and row["output_tokens"] == budget), "Termination reason differs: " + pid)
        expected = extract(row["output_text"], prepared["reasoning_prefix_open"])
        require(all(row.get(key) == value for key, value in expected.items()) and row["strict_format_compliant"] is None, "Frozen final-region parser differs: " + pid)
        seconds = row["generation_seconds"]
        require(math.isfinite(seconds) and seconds > 0 and seconds == capture["generation_seconds"] and math.isclose(row["tokens_per_second"], row["output_tokens"] / seconds, rel_tol=1e-8, abs_tol=1e-8), "Token/time metrics differ: " + pid)
        require(0 <= row["peak_cuda_allocated_bytes"] <= row["peak_cuda_reserved_bytes"] <= adapter["gpu"]["total_memory_bytes"], "GPU peak metrics invalid: " + pid)
        prepared_by_id[pid], captures[pid], hidden_by_id[pid] = prepared, generated, hmeta

    return {"rows": rows_by_id, "prepared": prepared_by_id, "captures": captures, "hidden": hidden_by_id, "manifest": manifest, "adapter": adapter, "template": template}


def metrics(inputs, old, new):
    """Pure paired counts; never select pairs by outcome or availability."""
    ids = [row['prompt_id'] for row in inputs if row['prompt_id'] in new]
    require(set(ids) == set(new) and all(pid in old for pid in ids), 'Metric pairing differs')
    pairs = [(old[pid], new[pid]) for pid in ids]
    groups = []
    keys = sorted({(row['source'], row['condition'], row['wording']) for row in inputs})
    for source, condition, wording in keys:
        planned = [r['prompt_id'] for r in inputs if (r['source'], r['condition'], r['wording']) == (source, condition, wording)]
        observed = [pid for pid in planned if pid in new]
        groups.append({'source': source, 'condition': condition, 'wording': wording,
            'planned_n': len(planned), 'completed_n': len(observed), 'missing_n': len(planned) - len(observed),
            'complete': len(observed) == len(planned), 'observed_prompt_ids': observed,
            'missing_prompt_ids': [pid for pid in planned if pid not in new]})
    tasks = defaultdict(list)
    for row in inputs: tasks[(row['source'], row['task_id'])].append(row['prompt_id'])
    return {'paired_n': len(ids), 'planned_n': len(inputs), 'missing_n': len(inputs) - len(ids),
            'included_prompt_ids': ids, 'missing_prompt_ids': [r['prompt_id'] for r in inputs if r['prompt_id'] not in new],
            'cap': cb.transitions(pairs, lambda row: row['truncated_at_max_tokens']),
            'eos': cb.transitions(pairs, lambda row: row['ended_with_eos']),
            'extracted': cb.transitions(pairs, lambda row: row['extraction_status'] == 'extracted'),
            'missing_thinking_close': cb.transitions(pairs, lambda row: row.get('extraction_reason') == 'missing_thinking_close'),
            'old_extraction_categories_on_paired_n': dict(Counter(a['extraction_status'] for a, b in pairs)),
            'new_extraction_categories_on_paired_n': dict(Counter(b['extraction_status'] for a, b in pairs)),
            'old_metrics_on_paired_n': cb.generation_metrics([a for a, b in pairs]),
            'new_metrics_on_paired_n': cb.generation_metrics([b for a, b in pairs]),
            'group_coverage_only': groups, 'complete_groups': sum(g['complete'] for g in groups),
            'planned_groups': len(groups), 'planned_tasks': len(tasks),
            'tasks_with_any_completed_prompt': sum(any(pid in new for pid in pids) for pids in tasks.values()),
            'tasks_with_all_six_completed_prompts': sum(all(pid in new for pid in pids) for pids in tasks.values()),
            'group_outcome_or_tone_effect_estimation_performed': False}


def self_test():
    def row(pid, cap, eos, extracted, missing):
        return {'prompt_id': pid, 'source': 'humaneval', 'task_id': 'fixture', 'condition': 'N', 'wording': pid,
            'truncated_at_max_tokens': cap, 'ended_with_eos': eos,
            'extraction_status': 'extracted' if extracted else 'unavailable',
            'extraction_reason': 'missing_thinking_close' if missing else None,
            'output_tokens': 4, 'generation_seconds': 2.0, 'peak_cuda_allocated_bytes': 1, 'peak_cuda_reserved_bytes': 2}
    before = [row('1', False, True, True, False), row('2', False, True, True, False),
              row('3', True, False, False, True), row('4', True, False, False, True)]
    after = [row('1', False, True, True, False), row('2', True, False, False, True),
             row('3', False, True, True, False), row('4', True, False, False, True)]
    planned = before + [row('5', False, True, True, False)]
    report = metrics(planned, lookup(before), lookup(after))
    require(report['paired_n'] == 4 and report['planned_n'] == 5 and report['missing_n'] == 1 and report['missing_prompt_ids'] == ['5'], 'Fixture denominator/coverage failed')
    for name in ('cap', 'eos', 'extracted', 'missing_thinking_close'):
        item = report[name]
        require(item['paired_n'] == 4 and item['old_n'] == item['new_n'] == 2 and item['old_fraction'] == item['new_fraction'] == 0.5, 'Fixture paired denominator failed')
        require(all(item[key] == 1 for key in ('false_to_false', 'false_to_true', 'true_to_false', 'true_to_true')), 'Fixture four transitions failed')
    require(report['complete_groups'] == 4 and report['planned_groups'] == 5 and len(report['group_coverage_only']) == 5, 'Fixture incomplete group omission')
    empty = metrics(planned, lookup(before), {})
    require(empty['paired_n'] == 0 and empty['cap']['old_fraction'] is None and empty['cap']['new_fraction'] is None and empty['missing_n'] == 5, 'Fixture empty denominator failed')
    print(json.dumps({'artificial_only': True, 'checks': ['same-pair denominator', 'four transitions for four outcomes',
        'planned/missing coverage', 'all groups retained', 'empty denominator null'], 'passed': True, 'model_calls': 0}))


def registration(args):
    require(re.fullmatch(r'EXP-\d{4}', args.experiment_id or ''), 'Registered EXP required')
    text = Path(args.research_log).read_text(encoding='utf-8')
    match = re.search(r'(?m)^### ' + re.escape(args.experiment_id) + r'\b[^\n]*\n', text)
    require(match is not None, 'Partial audit EXP missing from canonical log')
    section = text[match.end():]; following = re.search(r'(?m)^### (?:EXP|SETUP|DEC|DATA)-\d{4}\b', section)
    if following: section = section[:following.start()]
    require('partial_budget_audit.py' in section and 'snapshot' in section.lower(), 'Partial audit preregistration markers absent')
    require(Path(args.old_dir).name == 'EXP-0117' and Path(args.new_dir).name == 'EXP-0120', 'Only the registered native pair is allowed')
    stop = read_json(args.stop_evidence)
    require(stop.get('experiment_id') == 'EXP-0120' and stop.get('native_generation_ended') is True and stop.get('results_sha256') == args.results_sha256 and bool(stop.get('confirmed_at')), 'Native-ended/frozen-journal evidence missing')
    datetime.fromisoformat(stop['confirmed_at'].replace('Z', '+00:00'))
    require(bool(re.fullmatch(r'[0-9a-f]{64}', args.results_sha256 or '')), 'Exact frozen journal SHA required')
    require(bool(re.fullmatch(r'[0-9a-f]{64}', args.manifest_sha256 or '')), 'Exact frozen run manifest SHA required')
    require(file_sha(HERE / 'compare_budget.py') == COMPARATOR_SHA, 'Accepted comparison helper source changed')
    return section, stop


def snapshot_tree(source, destination, tracked, *, frozen_results=None):
    source, destination = Path(source), Path(destination)
    files = [path for path in sorted(source.rglob('*')) if path.is_file()]
    require(not any(path.is_symlink() for path in source.rglob('*')), 'Snapshot source symlink refused')
    require(sum(path.stat().st_size for path in files) <= 256 * 1024**2, 'Snapshot unexpectedly large; stop before copying')
    for path in files:
        raw = frozen_results if path == source / 'results.jsonl' and frozen_results is not None else path.read_bytes()
        target = destination / path.relative_to(source)
        save(target, raw); tracked[str(path.resolve())] = hashlib.sha256(raw).hexdigest()


def write_report(output, report):
    save(output / 'audit.json', report)
    m = report['paired_observations']; n = m['paired_n']
    lines = ['# 時間制限で停止した生成予算確認', '',
        f"予定120回答のうち、停止時点で完了した全{n}回答を固定し、旧4,096トークン設定の同じ{n}回答と対応づけた。未完了の{120-n}回答は補完・再生成していない。", '',
        '各割合の分母は新旧とも同じ完了回答数。旧設定の全120回答と、今回の部分完了数を直接比較していない。', '',
        '| 保存された状態 | 旧4096 | 新6144 |', '|---|---:|---:|']
    for field, title in [('cap', '生成上限で打切り'), ('eos', 'EOSで終了'), ('extracted', '最終コード候補を取得'), ('missing_thinking_close', 'thinking終了境界を未取得')]:
        item = m[field]; lines.append(f"| {title} | {item['old_n']}/{n} | {item['new_n']}/{n} |")
    cap = m['cap']
    lines += ['', f"打切り→EOS側などの詳細はaudit.jsonに保存。打切りの有無では、旧のみ打切り{cap['true_to_false']}、新のみ打切り{cap['false_to_true']}、両方打切り{cap['true_to_true']}、両方非打切り{cap['false_to_false']}回答。", '',
        f"予定12群中、全10回答が完了した群は{m['complete_groups']}群。未開始・部分完了の群もcoverageに残し、全体の対応づけから除いていない。", '',
        '入力・行・prepared/token/hiddenのseal、公式template、同一promptのtoken ID、実精度・device・adapter/source・同じ入力末尾hidden位置を監査した。内部表現は全対象で2048成分FP32有限値。生成token/hiddenの再現性差はdiagnosticとして保存し、除外条件にはしていない。', '',
        'これは時間制限で得られた順序依存の部分標本であり、120回答全体や口調効果を推定した結果ではない。新設定は7回答後にCPU affinityが0–15から0–11へ変更された。時間・tokens/sは記述値に留め、予算変更による因果的な速度差とは解釈しない。最終コード候補の取得はプログラムのテスト合格を意味しない。採点、回帰、検定、区間推定、モデル実行は行っていない。', '',
        '強制停止時のstatusやrun.lock、完了行にならなかったpromptの途中保存物は原状のままsnapshotに残した。新しい結果行へ修復していない。欠損ID・群別充足度・停止証拠・原ファイルとsnapshotのhashはaudit.jsonとsnapshot_inventory.jsonを参照。', '']
    save(output / 'review.md', '\n'.join(lines).encode())


def run(args):
    section, stop = registration(args)
    output = Path(args.output_dir).resolve()
    require(output.is_relative_to(OWNED.resolve()) and output != OWNED.resolve(), 'Output must be a fresh child of the owned window-stop folder')
    require(not output.exists(), 'One-time snapshot already exists; preserve prior evidence')
    output.mkdir(parents=True)
    tracked = {}
    try:
        save(output / 'registration_snapshot.md', section.encode()); save(output / 'native_stop_evidence.json', stop)
        # This one exact byte capture defines the completed journal. No tail repair.
        raw = (Path(args.new_dir) / 'results.jsonl').read_bytes()
        save(output / 'observed_results_bytes.bin', raw)
        require(hashlib.sha256(raw).hexdigest() == args.results_sha256, 'Native journal differs from the coordinator-frozen hash')
        require(file_sha(Path(args.new_dir) / 'manifest.json') == args.manifest_sha256, 'Native manifest differs from the coordinator-frozen hash')
        new_rows = read_jsonl(output / 'observed_results_bytes.bin')
        require(new_rows and len(new_rows) <= 120, 'No completed rows or invalid planned count')
        old_config, new_config, inputs, input_by_id = cb.preflight(args)
        ids = [row['prompt_id'] for row in new_rows]
        require(ids == [row['prompt_id'] for row in inputs[:len(ids)]] and len(set(ids)) == len(ids), 'Completed journal is not the entire unique sequential input prefix')
        copies = {}
        for label, directory in [('old', args.old_dir), ('new', args.new_dir)]:
            copies[label] = output / label / Path(directory).name
            snapshot_tree(directory, copies[label], tracked, frozen_results=raw if label == 'new' else None)
        for label, path in [('inputs.jsonl', args.inputs), ('old_config.json', args.old_config), ('new_config.json', args.new_config),
                            ('old_generation_source.py', args.old_source), ('new_generation_source.py', args.new_source), ('accepted_compare_source.py', HERE / 'compare_budget.py')]:
            content = Path(path).read_bytes(); save(output / label, content); tracked[str(Path(path).resolve())] = hashlib.sha256(content).hexdigest()
        old = audit_generation_subset(copies['old'], old_config, inputs, args.old_source, ids)
        new = audit_generation_subset(copies['new'], new_config, inputs, args.new_source, ids, stopped=True)
        runtime_differences = cb.fixed_identity(old, new)
        amap = read_json(old_config['adapter_source_manifest'])
        require(file_sha(old_config['adapter_source_manifest']) == old_config['adapter_source_manifest_sha256'], 'Accepted adapter source manifest seal differs')
        for name, pin in amap.items():
            source = Path(old_config['adapter_source_root']) / name
            require(file_sha(source) == pin, 'Accepted adapter source differs: ' + name)
            save(output / 'accepted_adapter_sources' / name, source.read_bytes())
        save(output / 'accepted_adapter_source_map.json', amap)
        for field in ('model_class_source', 'config_class_source'):
            info = old['adapter'][field]; source = Path(info['source_path'])
            require(file_sha(source) == info['source_sha256'], 'Loaded native class source differs')
            save(output / 'loaded_class_sources' / source.name, source.read_bytes())
        import numpy as np
        diagnostics = []
        for pid in ids:
            a, b = old['captures'][pid], new['captures'][pid]; common = min(len(a), len(b))
            av = np.load(copies['old'] / old['rows'][pid]['hidden_path'], allow_pickle=False)
            bv = np.load(copies['new'] / new['rows'][pid]['hidden_path'], allow_pickle=False)
            diagnostics.append({'prompt_id': pid, 'common_generated_prefix_equal': a[:common] == b[:common],
                'old_eos_full_sequence_equal': a == b if old['rows'][pid]['ended_with_eos'] else None,
                'hidden_array_exact_equal': bool(np.array_equal(av, bv)),
                'hidden_file_exact_equal': old['rows'][pid]['hidden_sha256'] == new['rows'][pid]['hidden_sha256']})
        all_stems = {hashlib.sha256(row['prompt_id'].encode()).hexdigest():row['prompt_id'] for row in inputs}
        completed_folders = {(copies['new'] / row['hidden_path']).parent.resolve() for row in new['rows'].values()}
        interrupted = []
        for folder in sorted((copies['new'] / 'prompts').iterdir()):
            require(folder.is_dir() and folder.name in all_stems, 'Unknown interrupted-prompt artifact folder')
            if folder.resolve() not in completed_folders:
                require(all_stems[folder.name] not in new['rows'], 'Hidden folder/row mismatch')
                interrupted.append({'prompt_id': all_stems[folder.name], 'reason': 'no_completed_result_row_at_clock_stop',
                    'files': [p.relative_to(copies['new']).as_posix() for p in sorted(folder.rglob('*')) if p.is_file()]})
        require(all(file_sha(path) == pin for path, pin in tracked.items()), 'Original artifact changed while taking the stopped snapshot; no repair')
        report = {'schema_version': 1, 'experiment_id': args.experiment_id, 'audit_kind': 'clock_stopped_completed_prefix_paired_description',
            'at': now(), 'integrity_ok': True, 'native_stop_evidence': stop, 'results_sha256': args.results_sha256,
            'manifest_sha256': args.manifest_sha256,
            'new_original_status': read_json(copies['new'] / 'status.json'), 'new_original_run_lock_present': (copies['new'] / 'run.lock').exists(),
            'generation_planned_120_complete': len(ids) == 120, 'paired_observations': metrics(inputs, old['rows'], new['rows']),
            'actual_dtype': new['adapter']['actual_model_dtype'], 'actual_device': new['adapter']['actual_model_device'],
            'actual_adapter_differences': runtime_differences, 'interrupted_prompt_artifacts_not_completed_rows': interrupted,
            'reproducibility_diagnostics_not_exclusion_criteria': diagnostics,
            'diagnostic_mismatch_ids': {key:[r['prompt_id'] for r in diagnostics if r[key] is False] for key in
                ('common_generated_prefix_equal', 'old_eos_full_sequence_equal', 'hidden_array_exact_equal', 'hidden_file_exact_equal')},
            'cpu_affinity_provenance': 'Coordinator reports new generation affinity0-15 to0-11 after7 rows; not queried/changed by this audit; timings are descriptive only.',
            'model_calls': 0, 'generated_code_execution': False, 'scoring_or_regression_or_significance': False,
            'scope_limits': ['Non-random clock-stopped input-order prefix; not an estimate for all120 or a tone-effect analysis.',
                'All paired rows retained even when prefix/hidden reproducibility differs.',
                'Saved template/input IDs/output tokens compared without tokenizer rerun or independent redecode.',
                'Only saved relevant source bytes rehashed; the multi-GB model weights are not rehashed by this lightweight audit.',
                'A completed code extraction is not functional test correctness.'], 'original_snapshot_file_sha256': tracked}
        write_report(output, report)
        inventory = {p.relative_to(output).as_posix(): {'bytes': p.stat().st_size, 'sha256': file_sha(p)} for p in output.rglob('*') if p.is_file()}
        save(output / 'snapshot_inventory.json', inventory)
        print(json.dumps({'status': 'completed', 'integrity_ok': True, 'output': str(output),
            'paired_n': len(ids), 'planned_n':120, 'cap': report['paired_observations']['cap'],
            'model_calls':0, 'scoring_performed':False}, ensure_ascii=False, indent=2))
    except BaseException as exc:
        save(output / 'integrity_failure.json', {'at': now(), 'status':'failed', 'integrity_ok':False,
            'error_type':type(exc).__name__, 'error':str(exc), 'traceback':traceback.format_exc(),
            'data_repair_performed':False, 'model_calls':0})
        raise


def main():
    root = HERE.parents[1]
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--self-test', action='store_true'); p.add_argument('--run', action='store_true')
    p.add_argument('--experiment-id'); p.add_argument('--results-sha256'); p.add_argument('--manifest-sha256'); p.add_argument('--stop-evidence', type=Path)
    p.add_argument('--research-log', type=Path, default=root / 'docs/research_log.md')
    p.add_argument('--inputs', type=Path, default=root / 'configs/local_lfm_calibration/inputs.jsonl')
    p.add_argument('--old-dir', type=Path, default=root / 'outputs/lfm_local_calibration/EXP-0117')
    p.add_argument('--new-dir', type=Path, default=root / 'outputs/lfm_local_budget_v2/EXP-0120')
    p.add_argument('--old-config', type=Path, default=root / 'configs/local_lfm_calibration/config.json')
    p.add_argument('--new-config', type=Path, default=root / 'configs/local_lfm_budget_v2/config.json')
    p.add_argument('--old-source', type=Path, default=root / 'tools/lfm_local_calibration_v1/generation.py')
    p.add_argument('--new-source', type=Path, default=root / 'tools/lfm_local_budget_v2/generation.py')
    p.add_argument('--output-dir', type=Path, default=OWNED / 'EXP-0124')
    a = p.parse_args()
    if a.self_test: self_test()
    elif a.run:
        require(a.stop_evidence is not None, 'Coordinator native-ended evidence required'); run(a)
    else: print('Source preparation only. No experiment data were aggregated; use --self-test for pure artificial metrics.')


if __name__ == '__main__': main()
