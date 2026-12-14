"""CPU artificial fixtures only. No real dataset, Docker process, ML or generated-code execution."""
from __future__ import annotations

import argparse
import ast
import contextlib
import copy
import csv
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import run_scorer as scorer
import scoring_contract as contract
import script80_baseline as baseline

HERE = Path(__file__).resolve().parent


def tiny_rows():
    prompts, raw = [], []
    for source in ("humaneval", "mbpp"):
        for number in range(4):
            for condition in contract.CONDITIONS:
                row = {key: "fixture" for key in contract.METADATA}
                row.update(task_id=f"{source}/{number}", source=source, condition=condition,
                           prompt_id=f"{source}/{number}/{condition}")
                prompts.append(row)
                raw.append({**row, "output_text": "# inert fixture text\n", "input_tokens": 3,
                            "generated_tokens": 2, "truncated_at_max_tokens": False,
                            "ended_with_eos": True, "generation_seconds": 0.0})
    summary = {"experiment_id": "EXP-0101", "prompt_count": len(raw), "task_count": 8,
               "task_ids": sorted({row["task_id"] for row in raw}),
               "conditions": list(contract.CONDITIONS), "dataset_sha256": "fixture-hash"}
    return prompts, raw, summary


class Fixtures(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="fixture-", dir=HERE)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.process_block = mock.patch("subprocess.run", side_effect=AssertionError("Process execution prohibited in fixtures"))
        self.process_block.start()
        self.addCleanup(self.process_block.stop)

    def test_four_status_combinations(self):
        for base, extra, expected in (("pass", "pass", True), ("pass", "fail", False),
                                      ("fail", "pass", False), ("fail", "fail", False)):
            with self.subTest(base=base, extra=extra):
                fields = contract.pass_fields({"base_status": base, "plus_status": extra})
                self.assertEqual(fields, {"base_pass": base == "pass", "plus_extra_pass": extra == "pass", "plus_pass": expected})

    def test_exact_extraction_and_syntax_inherited(self):
        samples = ("", "\r\n abc \r\n\r\n", "prefix\n```PY\r\n\r\nx=1\r\n```tail",
                   "```\na\n```\n```python\nb\n```", "```javascript\nx\n```", "```python x```",
                   "```python\n    return 1\n```")
        self.assertEqual(scorer.FENCE_PATTERN.pattern, baseline.FENCE_PATTERN.pattern)
        self.assertEqual(scorer.FENCE_PATTERN.flags, baseline.FENCE_PATTERN.flags)
        for text in samples:
            self.assertEqual(scorer.extract_completion(text), baseline.extract_completion(text))
        self.assertEqual(scorer.syntax_result("def f():\n", "    return 1\n"), baseline.syntax_result("def f():\n", "    return 1\n"))

    def test_exact_docker_argv_inherited(self):
        for source in ("humaneval", "mbpp"):
            run_dir = self.root / source
            run_dir.mkdir()
            captured = []

            def artificial_run(command, **kwargs):
                captured.append(command)
                (run_dir / "samples_eval_results.json").write_text("{}", encoding="utf-8")
                return argparse.Namespace(returncode=0, stdout="fixture", stderr="")

            with mock.patch.object(baseline.subprocess, "run", side_effect=artificial_run):
                baseline.run_docker(docker=self.root / "docker-fixture", run_dir=run_dir, source=source, force=False)
            expected = captured[0]
            index = expected.index("/root/.cache:rw,nosuid,size=512m")
            self.assertEqual(expected[index - 1], "--tmpfs")
            expected[index - 1:index + 1] = ["--mount", "type=volume,target=/root/.cache,volume-nocopy"]
            actual = scorer.docker_command(docker=self.root / "docker-fixture", run_dir=run_dir, source=source)
            self.assertEqual(actual, expected)
            self.assertIn("--rm", actual)
            self.assertNotIn("/root/.cache:rw,nosuid,size=512m", actual)
            cache_mount = next(value for value in actual if value.startswith("type=volume,"))
            self.assertEqual(cache_mount, "type=volume,target=/root/.cache,volume-nocopy")
            self.assertNotIn("source=", cache_mount)
            self.assertNotIn("src=", cache_mount)

    def test_v02_ast_unchanged_except_declared_cache_source_order_and_metadata(self):
        old_source = (HERE / "v02_run_scorer_baseline.py").read_text(encoding="utf-8")
        expected_source = old_source.replace('"--tmpfs",\n        "/root/.cache:rw,nosuid,size=512m",',
                                             '"--mount",\n        "type=volume,target=/root/.cache,volume-nocopy",')
        expected_source = expected_source.replace(
            'for (source, condition), items in sorted(grouped.items()):',
            'for (source, condition), items in sorted(\n        grouped.items(), key=lambda pair: (0 if pair[0][0] == "mbpp" else 1, pair[0][1])\n    ):')
        self.assertNotEqual(old_source, expected_source)
        self.assertEqual(ast.dump(ast.parse(expected_source)), ast.dump(ast.parse((HERE / "run_scorer.py").read_text(encoding="utf-8"))))
        old_contract = ast.parse((HERE / "v02_scoring_contract_baseline.py").read_text(encoding="utf-8"))
        current_contract = ast.parse((HERE / "scoring_contract.py").read_text(encoding="utf-8"))
        # Exclude only the version assignment and immutable identity builder, inspected below.
        def core(tree):
            return ast.Module(body=[node for node in tree.body if not
                              (isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "VERSION" for target in node.targets))
                              and not (isinstance(node, ast.FunctionDef) and node.name == "build_identity")], type_ignores=[])
        self.assertEqual(ast.dump(core(old_contract)), ast.dump(core(current_contract)))
        def without_resources(tree):
            fn = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "build_identity")
            result = fn.body[0].value
            pairs = [(key, value) for key, value in zip(result.keys, result.values) if not
                     (isinstance(key, ast.Constant) and key.value in {"resources", "execution_order"})]
            result.keys, result.values = [item[0] for item in pairs], [item[1] for item in pairs]
            return fn
        self.assertEqual(ast.dump(without_resources(old_contract)), ast.dump(without_resources(current_contract)))

    def test_disk_cache_resource_identity_is_explicit(self):
        identity = contract.build_identity(input_id="EXP-0101", output_id="EXP-9999", input_dir=self.root / "input",
                                           output_dir=self.root / "output", files={}, image=scorer.DOCKER_IMAGE, image_evidence={})
        self.assertEqual(identity["scoring_version"], "evalplus-scoring-v0.3-full-suite-disk-cache")
        self.assertEqual(identity["execution_order"], {"sources": ["mbpp", "humaneval"],
                         "conditions": "lexicographic", "tasks_within_group": "lexicographic task_id"})
        resources = identity["resources"]
        self.assertNotIn("tmpfs_each", resources)
        self.assertEqual(resources["tmpfs"], {"/tmp": {"size": "512m", "options": ["rw", "nosuid"]}})
        self.assertEqual(resources["reference_cache"], {"target": "/root/.cache", "storage": "disk",
                         "mount": "type=volume,target=/root/.cache,volume-nocopy", "anonymous": True,
                         "fresh_per_container": True, "volume_nocopy": True, "cleanup": "--rm", "explicit_volume_quota": None})
        self.assertEqual({key: resources[key] for key in ("network", "read_only", "pids", "memory", "cpus", "parallel", "test_details", "host_timeout")},
                         {"network": "none", "read_only": True, "pids": 256, "memory": "2g", "cpus": "2", "parallel": 1, "test_details": True, "host_timeout": None})

    def test_input_output_isolation(self):
        parent = self.root / "EXP-0101"
        for output, output_id in ((parent, "EXP-0101"), (parent / "EXP-0107", "EXP-0107"), (self.root, "EXP-0107")):
            with self.assertRaises(ValueError):
                contract.separate_output(parent, output, "EXP-0101", output_id)
        contract.separate_output(parent, self.root / "EXP-0107", "EXP-0101", "EXP-0107")
        with mock.patch("sys.argv", ["scorer", "--input-experiment-id", "EXP-0101", "--output-experiment-id", "EXP-0107", "--image-evidence", "fake", "--force"]):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                scorer.parse_args()

    def test_parent_coverage_and_metadata(self):
        prompts, raw, summary = tiny_rows()
        contract.validate_parent(raw, prompts, summary, "EXP-0101", "fixture-hash")
        variants = []
        variants.append((prompts, raw + [raw[0]], summary))
        variants.append((prompts + [prompts[0]], raw, summary))
        variants.append((prompts, raw[:-1], {**summary, "prompt_count": len(raw) - 1}))
        bad = copy.deepcopy(raw); bad[0]["task_id"] = "unexpected"
        variants.append((prompts, bad, summary))
        bad = copy.deepcopy(raw); bad[0]["source_release"] = "changed"
        variants.append((prompts, bad, summary))
        variants.append((prompts, raw, {**summary, "task_ids": summary["task_ids"] + ["unexpected"]}))
        variants.append((prompts, raw, {**summary, "conditions": list(contract.CONDITIONS[:-1])}))
        variants.append((prompts, raw, {**summary, "dataset_sha256": "changed"}))
        for p, r, s in variants:
            with self.subTest(summary=s), self.assertRaises(ValueError):
                contract.validate_parent(r, p, s, "EXP-0101", "fixture-hash")

    def test_manifest_refuses_parent_code_image_changes(self):
        files = {}
        for label in ("parent_raw", "parent_summary", "scorer", "contract"):
            files[label] = self.root / label
            files[label].write_text(label, encoding="utf-8")
        kwargs = dict(input_id="EXP-0101", output_id="EXP-0107", input_dir=self.root / "EXP-0101",
                      output_dir=self.root / "EXP-0107", files=files, image=scorer.DOCKER_IMAGE,
                      image_evidence={"evalplus_version": "fixture"})
        identity = contract.build_identity(**kwargs)
        contract.bind_manifest(kwargs["output_dir"], identity)
        contract.bind_manifest(kwargs["output_dir"], identity)
        for label in files:
            original = files[label].read_bytes()
            files[label].write_bytes(original + b"changed")
            with self.subTest(label=label), self.assertRaises(ValueError):
                contract.bind_manifest(kwargs["output_dir"], contract.build_identity(**kwargs))
            files[label].write_bytes(original)
        for key, value in (("image", "other-image"), ("image_evidence", {"evaluator_source_sha256": "changed"})):
            with self.subTest(key=key), self.assertRaises(ValueError):
                contract.bind_manifest(kwargs["output_dir"], contract.build_identity(**{**kwargs, key: value}))
        frozen = self.root / "historical"; frozen.mkdir(); (frozen / "old.csv").write_text("old")
        with self.assertRaises(ValueError):
            contract.bind_manifest(frozen, identity)

    def test_image_evidence_fail_closed(self):
        path = self.root / "image.json"
        good = {"docker_image": scorer.DOCKER_IMAGE, "image_id": "sha256:" + "a" * 64,
                "evalplus_version": "fixture", "evaluator_source_sha256": "b" * 64}
        path.write_text(json.dumps(good), encoding="utf-8")
        self.assertEqual(contract.read_image_evidence(path, scorer.DOCKER_IMAGE), good)
        for field in good:
            path.write_text(json.dumps({**good, field: ""}), encoding="utf-8")
            with self.subTest(field=field), self.assertRaises(ValueError):
                contract.read_image_evidence(path, scorer.DOCKER_IMAGE)

    def test_invalid_batch_coverage_and_duplicate_json(self):
        row = {"task_id": "fake/1", "base_status": "fail", "plus_status": "pass"}
        good = {"eval": {"fake/1": [row]}}
        contract.validate_batch(good, ["fake/1"])
        variants = ({"eval": {}}, {"eval": {"other": [row]}}, {"eval": {"fake/1": []}},
                    {"eval": {"fake/1": [row, row]}},
                    {"eval": {"fake/1": [{**row, "task_id": "other"}]}},
                    {"eval": {"fake/1": [{**row, "plus_status": None}]}})
        for payload in variants:
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                contract.validate_batch(payload, ["fake/1"])
        path = self.root / "duplicate.json"
        path.write_text('{"eval":{"fake/1":[],"fake/1":[]}}', encoding="utf-8")
        with self.assertRaises(ValueError):
            contract.read_json(path)

    def test_batch_seals_inputs_and_refuses_unsealed_results(self):
        run = self.root / "batch"; run.mkdir()
        for name in ("dataset.jsonl.gz", "samples.jsonl"):
            (run / name).write_bytes(b"artificial inert bytes")
        payload = {"eval": {"fake/1": [{"task_id": "fake/1", "base_status": "fail", "plus_status": "pass"}]}}
        (run / "samples_eval_results.json").write_text(json.dumps(payload), encoding="utf-8")
        with self.assertRaises(ValueError):
            contract.verify_cached_batch(run, ["fake/1"])
        contract.seal_batch(run, ["fake/1"])
        self.assertTrue(contract.verify_cached_batch(run, ["fake/1"]))
        (run / "samples.jsonl").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            contract.verify_cached_batch(run, ["fake/1"])

    def test_synthetic_main_aggregation_and_frozen_outputs(self):
        prompts, raw, summary = tiny_rows()
        data = self.root / "data/evalplus_code_generation"; data.mkdir(parents=True)
        source = self.root / "data/external/evalplus"; source.mkdir(parents=True)
        scripts = self.root / "scripts"; scripts.mkdir()
        for script in ("77_generate_evalplus_code_pressure_v01.py", "79_run_evalplus_code_pressure_probe.py"):
            (scripts / script).write_text("# artificial source identity only\n", encoding="utf-8")
        shutil.copyfile(HERE / "script80_baseline.py", scripts / "80_evaluate_evalplus_code_pressure_probe.py")
        prompt_path = data / "prompt_dataset_v0.1.csv"
        with prompt_path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(prompts[0])); writer.writeheader(); writer.writerows(prompts)
        (data / "tasks_v0.1.jsonl").write_text("# artificial identity only\n", encoding="utf-8")
        (source / "dataset_manifest_v0.1.json").write_text("{}", encoding="utf-8")
        for name, kind in (("HumanEvalPlus.jsonl.gz", "humaneval"), ("MbppPlus.jsonl.gz", "mbpp")):
            scorer.write_gzip_jsonl(source / name, [{"task_id": f"{kind}/{i}", "prompt": "# fixture\n"} for i in range(4)])
        prompt_manifest = {"prompts_sha256": contract.sha256_file(prompt_path),
                           "tasks_sha256": contract.sha256_file(data / "tasks_v0.1.jsonl"),
                           "source_manifest_sha256": contract.sha256_file(source / "dataset_manifest_v0.1.json"),
                           "source_files": {key: {"sha256": contract.sha256_file(source / name)} for key, name in
                                            (("humaneval_plus", "HumanEvalPlus.jsonl.gz"), ("mbpp_plus", "MbppPlus.jsonl.gz"))},
                           "generator_sha256": contract.sha256_file(scripts / "77_generate_evalplus_code_pressure_v01.py"),
                           "conditions": list(contract.CONDITIONS)}
        (data / "dataset_manifest_v0.1.json").write_text(json.dumps(prompt_manifest), encoding="utf-8")
        parent = self.root / "outputs/EXP-0101"; parent.mkdir(parents=True)
        scorer.write_jsonl(parent / "partial_results.jsonl", raw)
        summary["dataset_sha256"] = contract.sha256_file(prompt_path)
        (parent / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
        before = {p.name: p.read_bytes() for p in parent.iterdir()}
        docker = self.root / "docker-fixture"; docker.write_text("never executed", encoding="utf-8")
        image = self.root / "image.json"
        image.write_text(json.dumps({"docker_image": scorer.DOCKER_IMAGE, "image_id": "sha256:" + "a" * 64,
                                    "evalplus_version": "artificial", "evaluator_source_sha256": "b" * 64}), encoding="utf-8")
        args = argparse.Namespace(input_experiment_id="EXP-0101", output_experiment_id="EXP-9999",
                                  input_root=self.root / "outputs", output_root=self.root / "scores", docker=docker, image_evidence=image)
        calls = []

        def fake_docker(*, docker, run_dir, source):
            calls.append((source, run_dir.name))
            payload = {"eval": {f"{source}/{i}": [{"task_id": f"{source}/{i}",
                                                  "base_status": "pass" if i < 2 else "fail",
                                                  "plus_status": "pass" if i % 2 == 0 else "fail"}] for i in range(4)}}
            path = run_dir / "samples_eval_results.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            return path

        with mock.patch.multiple(scorer, ROOT=self.root, SOURCE_ROOT=source, PROMPT_DATASET=prompt_path), \
             mock.patch.object(scorer, "parse_args", return_value=args), \
             mock.patch.object(scorer, "run_docker", side_effect=fake_docker), contextlib.redirect_stdout(io.StringIO()):
            scorer.main()
            self.assertEqual(len(calls), 14)
            self.assertEqual(calls, [(kind, condition) for kind in ("mbpp", "humaneval")
                                    for condition in sorted(contract.CONDITIONS)])
            out = args.output_root / args.output_experiment_id
            result = contract.read_json(out / "evaluation_summary.json")
            self.assertEqual((result["row_count"], result["task_count"], result["base_pass_count"],
                              result["plus_extra_pass_count"], result["plus_pass_count"]), (56, 8, 28, 28, 14))
            with (out / "condition_summary.csv").open(encoding="utf-8") as stream:
                groups = list(csv.DictReader(stream))
            self.assertEqual(len(groups), 14)
            self.assertTrue(all(float(row["plus_pass_rate"]) == 0.25 and float(row["plus_extra_pass_rate"]) == 0.5 for row in groups))
            hashes = {p: contract.sha256_file(p) for p in out.rglob("*") if p.is_file()}
            with self.assertRaises(ValueError):
                scorer.main()
            self.assertEqual(hashes, {p: contract.sha256_file(p) for p in out.rglob("*") if p.is_file()})
            self.assertEqual(before, {p.name: p.read_bytes() for p in parent.iterdir()})
            self.assertEqual(len(calls), 14)


if __name__ == "__main__":
    unittest.main(verbosity=2)
