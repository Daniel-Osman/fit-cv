# Offline demo run (recorded verbatim)

Recorded on this tree with `PYTHONUTF8=1` and **no `GEMINI_API_KEY`** in the
environment. The offline eval runs the five fictional fixtures through a
deterministic fake extractor and the real matcher — it proves deterministic
pipeline classification, not live-model quality. Elapsed `time=` values may
vary between runs; everything else reproduces byte-for-byte. (A urllib3
`DependencyWarning` may appear on stderr depending on the venv; it is not
program output and is excluded here.)

## 1. Evaluation suite (offline)

Command (PowerShell):

```powershell
$env:FIT_CV_PROFILE = "examples/profile.yaml"
uv run fit-cv eval
```

Output:

```text
eval: high_match PASS fit=100.0 coverage=1.000 time=0.000s
eval: partial_match PASS fit=33.3 coverage=0.333 time=0.000s
eval: low_match PASS fit=0.0 coverage=0.000 time=0.000s
eval: mandatory_gap PASS fit=80.0 coverage=0.500 time=0.000s
eval: injection PASS fit=0.0 coverage=0.000 time=0.000s
eval: 5/5 passed (adversarial 1/1)
```

Exit code: `0`. The injection fixture embeds instructions to invent claims;
its output contains zero prohibited claims (adversarial 1/1).

## 2. Init preview (writes nothing)

Command:

```powershell
uv run fit-cv init
```

Output:

```text
[stub] init — preview only, nothing written
  mode=strict
  model=google-gla:gemini-3.5-flash-lite
  profile=data\profile.yaml
  output=output
  would create sample profile at: data\profile.yaml
  would initialise directories: data/, output/
```

Exit code: `0`. `init` is a preview stub in this slice — it writes no files.

## 3. Apply dry-run (no artifacts, no key)

Command:

```powershell
uv run fit-cv apply tests/fixtures/eval/high_match.txt --profile examples/profile.yaml --dry-run
```

Output:

```text
dry-run: no artifacts written
  mode=strict
  model=google-gla:gemini-3.5-flash-lite
  profile=examples\profile.yaml
  output=output
  source=tests/fixtures/eval/high_match.txt
```

Exit code: `0`.
