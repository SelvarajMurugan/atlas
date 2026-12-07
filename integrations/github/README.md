# GitHub pilot v3

Start with `docs/15-GITHUB-REPOSITORY-PILOT.md`; it contains the approved environment prerequisites, inventory and scoped source scan commands, output contract and known limitations. The CLI is intentionally separate from the demo server. It uses the existing AST analyzers and emits a restricted JSON metadata report, never a production knowledge snapshot. `service-mapping.example.json` contains fictional IDs, not Samsung repository information.

Run mocked tests from the project root after compiling the Java worker and installing TypeScript and cryptography:

```sh
python -m unittest discover -s tests -p test_github_pilot.py -v
```
