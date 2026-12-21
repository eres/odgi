# Contributing to Bicycle

The project welcomes reproducible fictional examples and accessibility feedback. A process for accepting code contributions is still being developed. Do not send private examples, credentials, personal data or material you cannot clear.

## Reproduce first

1. Run the [quickstart](QUICKSTART.md#quickstart) on a clean copy. Capture the interpreter version, system, commands, versioned trace and failing step. Use only invented inputs.
2. Write down the trusted facts, exact bytes or minimal example, expected result, actual result and effect on the human choice. Say whether a human experienced a barrier or whether a tool flagged it.
3. Separate an implementation defect from a disputed rule. Add a focused regression test outside the approved vectors. Preserve negative results, including unsafe transfers and refused actions. Explain any change in disclosure, recourse, dependencies or retention.
4. Rerun the conformance and additional tests. For a UI change, try both interruption orders, keyboard navigation, narrow layouts and the text path. Report checks you could not run.

## Proposed review practice

Once contribution opens, use a small change with a reproduction and an origin statement for each file. Identify contributors, tools or AI assistance, third-party material, permissions and dependency notices. Wait for rights review before including a new asset. Report sensitive defects through an approved private route when available. Keep public reports fictional and free of exploit data.

A discrepancy in an approved example needs a separately reviewed version or erratum. Never adjust the expected outcome to match an implementation. See [proposed governance](GOVERNANCE.md).

## Local workflow

Run `python3 -B -m unittest discover -v`, `python3 -B conformance.py` and
`python3 -B exercise.py`. The latter needs Git and temporary space. Provider
tests use loopback. Keep project conventions outside protocol/. After reviewing
each changed distribution file, refresh its SHA256SUMS entry. For a tracked
distribution with no unrelated files, compare the intended file list with
`git ls-files` first. Use `package.inventory` on a dictionary of reviewed
relative paths and bytes excluding SHA256SUMS itself. The installer also uses an
explicit MODULES list. Rebuild and test the actual artifact before proposing changes.
