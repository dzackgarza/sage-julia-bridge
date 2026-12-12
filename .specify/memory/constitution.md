# sage-julia-bridge Constitution

This repository makes Julia and Oscar objects usable from Sage through a retained-object session
in a separate Julia process, and adds native Sage facades for concrete Sage workflows. This
document is the permanent authority of the repository. The README, `docs/wire-format.md`,
`ARCHITECTURE.md` and `AGENTS.md` describe the product and the review standard and point here for
rules. Where one of them disagrees with an article, the article holds and the document is
corrected.

The shared policy in [dzackgarza/ai `AGENTS.global.md`](https://github.com/dzackgarza/ai/blob/main/AGENTS.global.md)
and the [constitution defaults of the shared Spec Kit runbook](https://github.com/dzackgarza/ai/blob/main/spec-kit/workflows/README.md#constitution-defaults)
apply here and are not repeated. The engineering defaults below state only how they bind in this
repository.

Sources cited by identifier:

| ID | Source |
| --- | --- |
| [WF] | `docs/wire-format.md` on `main` |
| [AR] | `ARCHITECTURE.md` on `main` (source revision `c01bfc8`) |
| [G10] | issue #10, "Backlog: Generic Julia and Oscar foreign-object interoperability" (governing rules) |
| [L9] | issue #9, repository ledger (ordered work) |
| [I13] | issue #13, Oscar-wide conformance certification |
| [I23] | issue #23, replacement of the bespoke wire and object-lifetime protocol |

## Core Principles

### B1. Generic foreign-object usability precedes native conversion

Every Julia result is usable from Sage as a retained foreign object (`JuliaHandle`), whether or
not any conversion knows its type. A new Julia or Oscar type needs no bridge change to be
returned, retained, composed, passed back to backend operations, called, indexed, iterated,
compared and released ([G10] "Governing rules"; README; [WF] "Retained-object runtime").
Usability never depends on an enumeration of types: the MRDI whitelist governs value conversion,
not admission ([WF] "mrdi subset").

### B2. Conversion is separate, explicit where identity matters, and refusal is harmless

Native conversion is a layer above the object runtime. Value-like integers, rationals,
finite-field elements, vectors and matrices convert automatically only where the pinned MRDI
conversion supports them. Identity-bearing parents and maps stay retained by default. Polynomial
elements returned by backend calls stay retained unless their exact parent reference originated in
Sage ([WF] "mrdi subset"; README). `resolve(path)` and `batch(..., result="retained")` retain the
exact backend value regardless of type. A refused conversion raises `JuliaConversionError` and
never releases or invalidates the foreign object ([WF] "Conversion limits"). Display text never
establishes identity or conversion ([WF] preamble). Native conversion work names a Sage-side
workflow that needs copied native semantics; the existence of an Oscar type is not a reason to add
one ([G10] "Governing rules").

### B3. Parent identity is preserved, never inferred

A decoded parent is constructed through the canonical constructor of the target system, so
identity is discharged by Sage `UniqueRepresentation`/factory caching and Nemo constructor
caching ([WF] "Parent identifications"). No parent is inferred from container entries, except the
canonical ZZ/QQ choice of the primitive `matrix` node ([WF] "Bridge nodes"). Foreign parents with
identical presentations remain distinct objects; Sage-originating parents keep one deterministic
reference across round trips (issue #15, PR #22). Sage multivariate rings are reconstructed with
`degrevlex`; any other term order is refused loudly on input ([WF] "Ordering resolution").

### B4. Layer boundaries point downward

The layers, from top to bottom, are: native Sage facades and optional domain adapters;
Sage–Oscar realization maps; the explicit conversion registry and MRDI conversion; the generic
retained-object runtime; the versioned subprocess transport ([WF] "Layer boundaries"). The Python
and Julia kernel files do not import domain facades or dispatch on Oscar domain types. A Julia
domain adapter lives in its own `*_backend.jl` file and loads through generic adapter discovery.
Native Sage facades retain and expose their foreign object through `.oscar()` instead of
reimplementing the backend domain ([G10]).

### B5. The Julia backend runs in an owned, isolated process

Julia runs in a separate process because in-process approaches conflict with Sage's `libgap`
([I23], citing the initial implementation). The client owns each worker through a
process-associated POSIX record lock held by the client, and a separate supervisor kills the whole
backend process group when that ownership ends, including during a request that cannot read
protocol EOF ([WF] "Protocol framing"). Bridge internals live in a kernel module with no binding in
the user evaluation module `Main` (issue #18). The package installs as a standalone Sage package
and does not patch Sage (README).

### B6. Failures stay distinguishable and typed

Protocol violations, conversion refusal, parent incompatibility, released objects, stale objects,
backend dispatch failure and worker death are distinct outcomes with distinct exception types
(`JuliaProtocolError`, `JuliaConversionError`, `JuliaReleasedObjectError`,
`JuliaStaleObjectError`, `JuliaDispatchError`, `JuliaWorkerError`, all under `JuliaError`) and
carry the Julia exception type, message and backend stack where the backend supplies them
([WF] "Protocol framing"). A handle of an earlier worker generation never aliases a new object
([WF] "Retained-object runtime").

### B7. Source evaluation is an expert escape hatch

`eval` stays available, but normal object composition, conversion and localization never
interpolate values into Julia source (README "Use"). Names are obtained with `resolve`, calls with
`call`/`call_object`, and compound computations with structured `batch` graphs.

### B8. The transport is replaceable; the contract is not

The external contract of this repository is the Sage-facing behaviour in
`specs/001-foreign-object-bridge/spec.md`. The private framing, retained-ID tables and release
messages are an implementation of that contract, and [I23] records an open proposal to replace
them with JuliaCall inside the worker and RPyC for the connection. Any replacement preserves every
requirement of that specification, the supervisor ownership of B5, structured batches and output
capture, and the conversion policy of B2.

## Engineering defaults

### E1. Test tiers

The focused loop runs one test file or one case through `just test-file <file> [case]`, which
delegates to the shared Sage profile of ai-review-ci and kills the run at 60 seconds. The shared
gates are: `just test-commit`, which parses the staged Python, Sage, JSON and TOML blobs;
`just test` / `just test-push`, which parses the blobs a push publishes; and `just test-ci` and
the scheduled `just ambient` audit, which run the test suites and whole-tree scans in CI.
Tier 1 is the required core behavioural acceptance: the tests named as the Independent Test of
each P1 user story in `specs/001-foreign-object-bridge/spec.md`. Every other test in `tests/` is
a higher tier. The feedback loop, its process bound and its timing records are specified in
`specs/000-feedback-loop/spec.md`; where the timing records live is an open conflict between the
global constitution defaults and central QC, recorded as dzackgarza/ai#84. The [I13] conformance corpus is
a higher tier that runs against the pinned Julia/Oscar environment, never in the focused loop.

### E2. Test design

Tests drive the public Sage-facing API through a real Julia worker with the pinned Oscar
environment: no mocks, no masked tests and no source-string substitutes (issue #8; [I13]). Worker
ownership is tested by killing the real owner process. Conversion is tested through round trips at
the public boundary. Tests run in the shared math container image `ghcr.io/dzackgarza/sage:develop`
named in `AGENTS.md`.

### E3. Contribution lessons

`CONTRIBUTING.md` records lessons from past mistakes as policies with stable alphanumeric IDs,
grouped by category, each with a defective contribution beside its replacement.

### E4. Platform scope

Worker ownership is specified for POSIX hosts: Linux in the shared math container, and macOS,
where process exit is observed through `kqueue` ([WF] "Protocol framing"). Behaviour on other
platforms is not specified, and another platform is added only on explicit request.

### E5. Pinned backend

The bundled Julia project `src/sage_julia_bridge/julia_env` pins Oscar 1.8.2, the MRDI namespace
version that the Sage decoder accepts ([WF] "mrdi subset"; commits `f85758d`, `f504d73`). A change
of the Oscar pin changes the decoder's accepted version in the same commit.

## Work order

Repository work is selected from the ledger issue [L9] with itree. The owning issue holds the
plan, tasks, progress and evidence. [I13] is the next executable unit; issue #16 is a deferred
grouping and not an executable unit ([L9]).

## Governance

This constitution supersedes the other documents of the repository. An amendment is a commit that
changes this file through the `speckit-constitution` skill and then brings the specifications into
agreement. Versions follow semantic versioning: MAJOR for a removed or redefined article, MINOR
for a new article or a material expansion, PATCH for wording.

**Version**: 1.0.0 | **Ratified**: 2026-12-12 | **Last Amended**: 2026-12-12
