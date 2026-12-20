# D4: pipeline runs

| Run | Commit | Result | Screenshot |
| --- | --- | --- | --- |
| [#2](https://github.com/Vinoryz/fp-cc-kel-1/actions/runs/50618371716) | ebac1de "demo D4: test sengaja gagal" | stopped at test (assertion /ready == 201); build and deploy skipped | d4-pipeline-gagal.png |
| [#5](https://github.com/Vinoryz/fp-cc-kel-1/actions/runs/50618920962) | e610b88 "demo D4: perubahan satu baris ke produksi" | test, build, staging, production green (2m 41s) | d4-pipeline-produksi.png |

Runs #3 and #4 also stopped at test, on a lint error (ruff I001), before the fix in #5.
