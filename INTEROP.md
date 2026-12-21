# Writing a second tool

Read [Core](protocol/ODGI-CORE-v0.4.md), then translate the snapshot definition
and entry conditions literally. Check raw tokens before version before shape.
Keep actual recipient, purpose and verified permission outside the bytes.
Separate producer allocation from each receiver's store. Keep duplicate and
fork checks behind current authorization. No display means no standing either.
Never dispatch commands from this path.

Run `python3 -B test_exchange.py -v` and
`python3 -B conformance.py --trace permissions --verbose --adapter python3 -B exchange_driver.py`.
Substitute your own trusted driver per [the envelope](DRIVER.md).
The adapter's zero denotes no operational host. The archive test also probes a real
reference host before and after the isolated read. Its product is a fictional page observation.

The new snapshot module implements recursive descent, explicit shape rules and its
own authorization and lineage from the public contract. Written in this same mission,
it shares Python, UTF-8 support, test envelopes, standard JSON serialization, the
harness and oracle with Bicycle. Neither side implements transport authentication.
The 8 exchange traces (59 steps) agreed against the fixed expectations. The new
archive crosses from Bicycle producer to independent reader, then returns a separately
cleared interpretation the other way. No authorized field loss observed. Whitespace,
escape spelling and member order are not preserved. Roles and omitted material
never travel. Commands, results and product checks are outside the second codec.
Use small bounded inputs. Deep nesting may hit interpreter limits.

## Proposals for owner review, outside v0.4

Clarify whether localStanding is mandatory at the reader as well as producer.
Both paths conservatively require it. Specify future transport bounds and a way
to convey fresh withdrawal checks outside the snapshot. Today the custodian must
supply all known dependencies and withdrawals on every call. An unreachable
copy cannot be recalled. No schema, vector or normative change proposed in code.
