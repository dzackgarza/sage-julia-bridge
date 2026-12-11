# Sage–Julia bridge architecture

Source revision: [`c01bfc8d647ffdb291bfb5d326abc4938c3fd830`](https://github.com/dzackgarza/sage-julia-bridge/tree/c01bfc8d647ffdb291bfb5d326abc4938c3fd830) · inspected 2026-12-11. This describes the implemented source at that revision.

[Browse diagrams](docs/architecture/README.md) · [Machine-readable model](docs/architecture/model.json) · [Source ownership census](docs/architecture/source-files.csv)

## Implemented boundary

This is an importable Python/Sage library with an owned Julia worker program. `sage_julia_bridge.__init__` exports `Julia`, the shared `julia` instance, `JuliaHandle`, batch references, structured error types, realization maps and prime-localization constructors. Python operations cross a long-lived subprocess boundary; the bridge owns transport and object retention, while Julia/Oscar own backend computation. [Exports](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/__init__.py), [client](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/interface.py#L251), [worker entrypoint](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/julia_worker.jl).

## Subsystems

| Model owner | Implemented responsibility | Source evidence |
|---|---|---|
| `project.client` | `Julia` chooses the executable, starts and negotiates a worker, serializes requests under a reentrant lock, drains stderr, translates responses/errors and exposes eval, call, retained-object and batch APIs. `JuliaHandle` forwards object operations and tracks session/generation/release identity. | [`Julia`](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/interface.py#L251), [`JuliaHandle`](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/interface.py#L98), [errors](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/errors.py) |
| `project.supervisor` | A separate Python subprocess holds the Julia process group under a POSIX owner lock. It observes worker exit or lock release, kills the group during cleanup, and reaps the leader. | [`_supervise`](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/_worker_supervisor.py#L47), [client launch](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/interface.py#L305) |
| `project.worker` | Loads the Julia kernel in a dedicated module, includes `*_backend.jl` adapters, dispatches protocol operations, captures output, maintains retained handles/reference counts, and executes sequential batches with local bindings. | [kernel loader](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/julia_worker.jl), [dispatch](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/julia_bridge.jl#L473), [batch execution](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/julia_bridge.jl#L389) |
| `project.conversion` | Predicate-based outbound encoders and target-based materializers extend the default codec. The MRDI implementation validates allowed document types and reconstructs Sage rings, fields, polynomial/matrix parents and values; outbound reference IDs derive from canonical serialized parent specifications. | [registry](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/conversion.py#L24), [MRDI decoder](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/mrdi.py#L134), [reference IDs](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/mrdi.py#L272) |
| `project.realization` | Sage `RingHomomorphism` wrappers retain Oscar maps and a materializer. Calls check the input's parent compatibility, coerce through the declared domain, call the retained backend map and materialize the result. | [`coerce_compatible_parent`](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/realization.py#L31), [`SageOscarRealizationMap`](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/realization.py#L65) |
| `project.localization` | Prime-local Sage parents/elements/ideals and residue-field/map facades compose retained Oscar objects with Sage-side defining data. Construction selects the integer-ring or general-ideal Oscar route. The backend adapter supplies localized-ideal storage and a fraction residue map. | [`PrimeLocalizationParent`](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/localization.py#L141), [`prime_localization`](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/localization.py#L373), [Julia adapter](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/localization_backend.jl) |
| `project.tests` | Python/Sage/Julia tests exercise transport, worker ownership, retained objects, Oscar objects, coercion, MRDI and Julia dependency-artifact configuration. | [test tree](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/tests/test_bridge.py), [supervision tests](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/tests/test_worker_supervisor.py), [codec tests](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/tests/test_mrdi_codec.py) |
| `project.tooling` | Hatchling packages the source tree; the bundled Julia project declares JSON and Oscar 1.8.2. Recipes install into Sage, instantiate Julia dependencies, build distributions and delegate QC to shared infrastructure. | [Python packaging](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/pyproject.toml), [Julia project](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/julia_env/Project.toml), [recipes](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/justfile), [CI](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/.github/workflows/ambient.yml) |

## Execution and ownership flows

**Startup.** `Julia` selects `SAGE_JULIA_COMMAND`, then `JULIA_COMMAND`, then juliaup/PATH. `_ensure_process` creates a temporary owner-lock file, launches `_worker_supervisor.py`, starts the stderr reader, and negotiates protocol version/capabilities. The supervisor launches Julia using the packaged Julia project and worker script. [Selection/startup](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/interface.py#L279), [supervision](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/_worker_supervisor.py).

**Requests.** The wire message is an operation plus Base64 payload separated by a tab and terminated by a newline. Structured arguments/results are JSON inside that envelope. The Julia dispatch handles source evaluation, variable assignment, function/object calls, property/index operations, containment, iteration, identity/equality, introspection, materialization, batches and release. It returns distinct display, structured-value, stdout and stderr channels; the Python client maps error responses into its exception hierarchy. [Client transport](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/interface.py#L367), [worker dispatch and loop](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/julia_bridge.jl#L473).

**Values and retained identity.** Scalars/vectors/matrices use the structured codec; supported Oscar objects may use whitelisted MRDI serialization. Values that must retain backend identity use integer handle IDs. `HANDLES`, `HANDLE_IDS` and `HANDLE_REFS` implement worker-side retention; release decrements references and removes objects when the counter reaches zero. Conversion hooks and explicit realization maps sit above this transport. [Handle tables](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/julia_bridge.jl#L113), [encoding policy](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/julia_bridge.jl#L188), [Python decoding](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/interface.py#L551).

**Localization.** `prime_localization` checks the ideal and its parent, loads Oscar, invokes the selected backend construction, and returns a Sage parent plus map. The parent retains its base/prime, fraction field, maximal ideal and lazily cached residue-field pair. The implemented `quotient` path recognizes its maximal ideal and raises `NotImplementedError` for other ideals; the architecture does not extend that implemented dispatch by inference. [Constructor](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/localization.py#L373), [state and quotient/residue dispatch](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/localization.py#L146).

## State and persistence

The bridge owns process-local request locks, stderr tail, pending releases, client session/generation, conversion registries, worker object tables and batch bindings. The owner lock is a temporary file; no application database is implemented. Julia package/artifact state belongs to the external Julia package environment initialized by the recipes. `quit` requests termination and releases worker resources; the module registers cleanup with `atexit`. [Client state](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/interface.py#L254), [cleanup](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/src/sage_julia_bridge/interface.py#L660), [dependency initialization](https://github.com/dzackgarza/sage-julia-bridge/blob/c01bfc8d647ffdb291bfb5d326abc4938c3fd830/justfile).

## Source-tree coverage

The pinned Git tree contains **32 tracked entries**. The [source census](docs/architecture/source-files.csv) assigns **29 implementation, configuration, build, and test files** to model elements; **3 entries** are classified below. Git blob IDs and byte counts identify the inspected snapshot. File classification checks ownership coverage; it does not assert that every line of every file was semantically read.

| Source role | Files |
|---|---:|
| configuration | 7 |
| implementation | 12 |
| test | 10 |

| Owning model element | Census files |
|---|---:|
| `project.client` | 4 |
| `project.conversion` | 2 |
| `project.localization` | 2 |
| `project.realization` | 1 |
| `project.supervisor` | 1 |
| `project.tests` | 10 |
| `project.tooling` | 7 |
| `project.worker` | 2 |

The following counts concern excluded entries within the named prefixes or exact root paths. Implementation files under the same prefix remain in the census. These exclusions do not omit implementation based on a generic filename filter.

| Prefix or exact path | Excluded entries | Classification |
|---|---:|---|
| `AGENTS.md` | 1 | Repository instructions or narrative documentation |
| `README.md` | 1 | Repository instructions or narrative documentation |
| `docs/` | 1 | Narrative/reference text or stored data; implementation/configuration files are retained separately |

## Regenerating the standard model exports

The canonical model is [model.c4](docs/architecture/model.c4). [Rendered views](docs/architecture/README.md) and [native model JSON](docs/architecture/model.json) are generated by LikeC4 1.61.1. From the repository root, with Node >=22.23.3:

```sh
npx --yes likec4@1.61.1 validate --max-warnings 0 docs/architecture
npx --yes likec4@1.61.1 export markdown docs/architecture
npx --yes likec4@1.61.1 export json --pretty --skip-layout -o docs/architecture/model.json docs/architecture
```

The model was validated and both exports were regenerated. This documentation change does not execute mathematical workloads or claim runtime test results.
