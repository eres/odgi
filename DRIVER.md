# Testing a Core 0.4 adapter

`conformance.py` uses only Python standard-library imports. Its only shared inputs with the system under test are the approved documents. It pins both JSON schemas and the literal vector file by SHA-256. It never accepts regenerated expectations. The optional `--adapter` argument comes last and consumes the remaining executable and arguments, without a shell. Run trusted local programs only.

```sh
python3 -B conformance.py --trace pause-first --verbose --adapter python3 -B cli.py driver
python3 -B conformance.py --trace ambiguous-release --verbose
python3 -B conformance.py --trace permissions --verbose
python3 -B conformance.py --trace shortcut --verbose
```

Each trace or product case gets a fresh process, one UTF-8 JSON object per line on stdin, one response per line on stdout, in order. End of file ends the trace. The limit is ten seconds per process. A crash, malformed reply, duplicate member, extra line, different value, type or payload fails the case. Keys are unordered. Diagnostics identify the version, case and step when available. `--verbose` prints the actual observations. The process receives no expected results or fixture identifiers as selection hints.

## Local adapter envelope

The driver is a privileged test interface. Never accept it from a wire peer. Only the decoded bytes of `wireHex` are Core input. The fake clock, local registry, caller, facts and sink disposition are sibling driver fields. The one-command CLI and `Host.command` return only the result or endpoint status. `Host.observe` is for the harness.

- **init** takes `scope`, `revision`, `callers` and `inaccessibleCallers`. Return `{"status":"ready"}`. This handshake precedes numbered command steps.
- **command** takes `wireHex`, `caller`, `now`, `facts` and `delivery`. Decode hex without reserializing, including malformed bytes. For lexical, version or shape refusal return just `status`. Otherwise respond with the full `result`, a `state` object containing `lane, choice, holds, turn, retired, exposure` and cumulative `counts`. Include `visible` only for a confirmed release, admission or commitment. Include `erased:true` on accepted forget. See the fixture schema for each shape. Counts measure attempts, confirmed releases, admitted replies and decisions in that order. A denied command’s private projection belongs only to this harness.
- **pass**, **restart** and **open** never enter the wire. Return counts, plus `recovered` for restart using the supplied `recoverable` flag, or `status` for an attempt to open a replacement for the same choice.
- **export** and **import** receive `wireHex`, `recipient`, `purpose` and exchange `facts`. **read** replaces bytes with `lookup` containing `source, scope, id`. Each receiver uses its own store. Return `status` and `operationalEffects`. Only exported or historical results include the entire `display` object. The standalone `reader.py RECIPIENT` accepts only import and read envelopes. It returns the reader result directly, without host instrumentation.
- **quality** takes `packet`, `start` and observed `steps`, returning `finding`. Inputs are measured stock, including null for missing evidence. The expected finding is retained by the runner.

For an alternate implementation, start with the approved protocol documents and fixtures. Use a fresh store for each trace. Keep sink counters outside the scope and compare complete payloads. To inspect the actual import and read envelopes run `python3 -B cli.py exchange`. `python3 -B cli.py play` offers the same exercise as the browser. In that mode `redirect cancel` and `record cancel` select the cancellation explanation, while `count` selects the count direction.

## Limits and open interpretations

These are implementation choices for review. No approved expectation has been edited.

- The wire interpreter covers the exact keywords in the supplied wire schema. It is not a general JSON Schema validator. Lexical checks run before version and shape. Extremely deep input can hit Python recursion limits. The local pipe assumes small, trusted test envelopes.
- Scope-specific roles and positive facts are authoritative only inside the fiction. The simulator treats an owner role as a human mandate and denies an agent even with a conflicting owner or reviewer label. Missing predicates fail closed. A missing or regressing trusted clock retires the active scope. An unavailable sink refuses before invocation. An unresolved call after invocation counts as one unknown exposure.
- Recovery means replacing an in-memory worker under a surviving supervisor. The supervisor records the caller key and original revision before the sink. It clears that intent only after recording the disposition. Retirement clears the role registry. Opening a replacement requires a fresh, verified registry and an explicit safety check. A simulated interruption consumes one revision and key on recovery. If a worker stops during another local transition, the next restart or operation retires the uncertain scope and blocks a replacement. The supervisor keeps a minimal barrier for unsafe state. A whole-process loss ends the exercise. No persisted replay protection or restoration of real authority is claimed. A real custodian would have to refuse reopening if safety were unknown. Forget removes reachable working records and keys. It cannot wipe external recordings or guarantee physical memory erasure.
- A current disclosure check includes all dependencies, attribution, source binding and authorizations. Known upstream withdrawals must be supplied on each affected call. A failed fact applies to that step only. There is no propagation network. On a suspended lineage a read returns `withheld` and an import returns `quarantined`. A missing parent quarantines only the item. The producer retains its allocation while recipients decide independently.
- Inventory is a separate one-request rule, `inventory-1`. The observer treats missing or incompatible evidence as indeterminate. An observed violation still fails even with a missing sample elsewhere. A second confirmation cannot reserve again. A second independent order is outside this fixture.
- The fixture schema does not require raw command steps to be valid JSON. Malformed inputs belong to endpoint testing. A new version, erratum or broader profile needs separate review. The runner makes no claim about adversarial operators, unassisted interoperability, human comprehension or model behavior.
