# Feature Specification: Sage interface to retained Julia/Oscar objects

**Feature Branch**: `001-foreign-object-bridge`

**Created**: 2026-12-12

**Status**: Baseline (specifies the behaviour implemented at `fb0a0d8`)

**Input**: Recovered from `README.md`, `docs/wire-format.md`, `ARCHITECTURE.md` (source revision
`c01bfc8`), the governing grouping issue #10, the closed kernel work unit #11 and parent-identity
repair #15, the conformance work unit #13, and the tests in `tests/`. Constitution principles
B1–B8 govern this specification; `docs/wire-format.md` is its wire and object protocol contract.

## User Scenarios & Testing *(mandatory)*

Tier 1 (constitution E1) is the set of tests named in the Independent Test of the P1 stories
below. Paths are relative to the repository root; `Class::case` names a single pytest case.

### User Story 1 - Use any Julia or Oscar result as a live foreign object (Priority: P1)

A Sage user computes with Oscar through the bridge and keeps working with every result, including
package-defined types the bridge has never seen, without converting it.

**Why this priority**: This is the product (#10 Purpose; constitution B1). Conversion and
facades are layers above it.

**Independent Test**: `tests/test_bridge_oscar_objects.py` and these cases of
`tests/test_bridge_objects.py` (class `Issue11KernelCutoverRedProof`):
`test_fresh_runtime_callable_object_is_directly_invokable`,
`test_fresh_runtime_type_supports_properties_indexing_iteration_and_mutation`,
`test_fresh_runtime_type_supports_length_setindex_equality_and_introspection`,
`test_nested_results_preserve_repeated_foreign_reference_identity`,
`test_release_reference_accounting_preserves_other_live_proxy`,
`test_conversion_refusal_leaves_foreign_object_usable`,
`test_backend_failures_are_structured_and_do_not_poison_worker`,
`test_free_module_element_composes_without_codec`,
`test_matrix_algebra_element_composes_without_codec`,
`test_affine_scheme_subobject_and_morphism_preserve_graph`,
`test_indefinite_lattice_ambient_space_and_invariants`,
`test_group_subgroup_homomorphism_and_heterogeneous_graph`.

**Acceptance Scenarios**:

1. **Given** a Julia value with no native conversion, **When** it is returned by `eval`, `call`,
   `resolve` or an object operation, **Then** the user receives a `JuliaHandle` that reports
   `julia_type()`, can be called with native, foreign and mixed arguments and keyword arguments,
   supports `getproperty`/`setproperty`, `[]` reads and writes, `in`, `len`, iteration,
   `backend_identical`, `backend_equals`, `==` and `introspect()`, and can be passed back as an
   argument.
2. **Given** a nested result in which one Julia object occurs several times, **When** it is
   decoded, **Then** every occurrence is a proxy for the same backend ID.
3. **Given** two live proxies of one backend object, **When** one is released, **Then** the
   other remains usable; `release()` is idempotent and a released proxy raises
   `JuliaReleasedObjectError`.
4. **Given** a backend method error, **When** it reaches Sage, **Then** it is a typed
   `JuliaError` subclass carrying the Julia exception type, message and backend stack, and the
   same worker serves the next request.
5. **Given** Oscar free modules, matrix algebras, affine schemes with subobjects and morphisms,
   indefinite lattices, and groups with subgroups and homomorphisms, **When** they are built and
   composed through the bridge, **Then** they work through the generic runtime with no
   domain-specific codec or kernel branch.

---

### User Story 2 - Exchange values with native Sage (Priority: P1)

A Sage user passes Sage integers, rationals, finite-field elements, polynomials, vectors and
matrices into Julia and gets native Sage values back where the conversion policy says so.

**Why this priority**: Native arithmetic on returned values is the reason to use Sage on the
results (README; constitution B2, B3).

**Independent Test**: `tests/test_mrdi_codec.py`, `tests/test_oscar_coercion.py`,
`tests/test_preparse_bridge.sage`, and these cases of `tests/test_bridge.py`:
`JuliaBridgeTest::test_eval_and_scalar_coercion`, `::test_vector_and_matrix_roundtrip`,
`::test_set_and_get`, `::test_call`, `::test_bool_roundtrip`, `::test_string_roundtrip`,
`::test_vector_from_integers`, `::test_matrix_from_integers`, `::test_list_roundtrip`,
`::test_tuple_becomes_container`, `::test_bool_false`, `::test_nothing_roundtrip`,
`::test_unsupported_type_raises`, and every case of `ProtocolTest` except
`test_stale_handle_rejected_after_restart`.

**Acceptance Scenarios**:

1. **Given** a value of a node type in `docs/wire-format.md` "Bridge nodes", **When** it is sent
   with `set` or as a call argument and read back, **Then** it round-trips with the parent stated
   there; Julia `Vector` and `Tuple` decode to Python `list` and `tuple`, never to Sage vectors.
2. **Given** a value in the pinned MRDI subset (Oscar 1.8.2; `docs/wire-format.md` "mrdi
   subset"), **When** it crosses the boundary, **Then** its Sage parent is constructed through
   the canonical constructor of the "Parent identifications" table, so equal presentations give
   the identical Sage parent.
3. **Given** a polynomial returned by a backend call or object operation, **When** its parent
   reference did not originate in Sage, **Then** it stays retained, and two foreign parents with
   identical presentations stay distinct; **When** its parent originated in Sage, **Then** it
   converts to an element of that same Sage parent.
4. **Given** `JuliaHandle.sage()` or `julia.sage(expression)`, **When** the value is outside the
   conversion subset, **Then** `JuliaConversionError` is raised and the handle remains usable.
5. **Given** a Sage multivariate ring with a term order other than `degrevlex`, a Python float,
   or a dict, **When** it is sent to Julia, **Then** it is rejected with a typed error before any
   backend call.
6. **Given** a string assigned with `set`, **When** it contains Julia syntax, **Then** it is
   stored as data and never executed; a dotted call path is resolved, not evaluated.

---

### User Story 3 - Own the Julia worker for the life of the Sage process (Priority: P1)

A Sage user starts a session, uses it, and exits or crashes without leaving Julia processes
behind; a dead worker is reported and replaced without aliasing old objects.

**Why this priority**: The worker runs out of process because of the libgap conflict between
Sage and Oscar (#23; constitution B5). Orphaned Julia processes and aliased handles would make
every other story unreliable.

**Independent Test**: `tests/test_worker_supervisor.py`;
`tests/test_bridge.py` cases `JuliaBridgeTest::test_context_manager`,
`::test_quit_reaps_supervisor_after_delayed_cleanup`, `::test_version`,
`::test_protocol_negotiation_reports_version_and_capabilities`, `::test_env_var_command`,
`::test_julia_not_found_raises`, `::test_default_command_from_path`,
`::test_error_response_from_julia`, `::test_worker_death_mid_request_raises`,
`::test_worker_dies_with_owner`, `::test_launcher_worker_dies_with_owner`,
`::test_protocol_violations_raise`, `::test_unknown_structured_node_raises`,
`::test_worker_names_do_not_shadow_user_exports`,
`::test_conflicts_between_user_modules_retain_julia_semantics`,
`ProtocolTest::test_stale_handle_rejected_after_restart`; and
`tests/test_bridge_objects.py` case `test_half_dead_worker_exit_restarts_and_stales_old_objects`.

**Acceptance Scenarios**:

1. **Given** no explicit command, **When** a `Julia()` session starts, **Then** the executable is
   taken from `SAGE_JULIA_COMMAND`, then `JULIA_COMMAND`, then juliaup or `PATH`; if none is
   found the error says so.
2. **Given** a started worker, **When** the first request is made, **Then** `hello` negotiates
   protocol version 1 and `protocol_version()` and `capabilities()` report the result.
3. **Given** a live session, **When** the owning Python process exits for any reason, **Then**
   the supervisor kills the entire backend process group, including launcher descendants, and
   reaps it, without signalling processes in the client's own group.
4. **Given** a worker that dies during a request, **When** the request fails, **Then**
   `JuliaWorkerError` is raised with the stderr tail; the next request starts a new worker
   generation, and handles from the old generation raise `JuliaStaleObjectError`.
5. **Given** user code in `Main`, **When** it defines names, **Then** the bridge kernel's own
   names neither shadow nor are shadowed by them (#18).
6. **Given** malformed replies or unknown structured nodes, **When** the client reads them,
   **Then** `JuliaProtocolError` is raised.

---

### User Story 4 - Work with prime localizations as native Sage objects (Priority: P2)

A Sage user localizes a polynomial ring over `QQ`, or `ZZ`, at a prime ideal and uses the local
ring, its elements, ideals, maximal ideal and residue field as native Sage objects.

**Why this priority**: The first native facade (README), built on Stories 1–3.

**Independent Test**: `tests/test_bridge_objects.py` cases
`test_prime_localization_returns_native_sage_facade_objects`,
`test_noncoordinate_prime_localization_residue_and_ideal_workflow`,
`test_integer_prime_localization_uses_retained_oscar_local_ring`,
`test_localization_invalid_paths_are_typed_and_leave_worker_usable`; `tests/test_oscar_coercion.py`
case `test_localization_map_requires_exact_oscar_source_parent`.

**Acceptance Scenarios**:

1. **Given** `R = PolynomialRing(QQ, ("x", "y"), order="degrevlex")` and a prime ideal `P`,
   **When** `L, iota = prime_localization(R, P)`, **Then** `L` is a Sage parent in the category
   `PrimeLocalRings`, `iota` is a ring homomorphism `R -> L`, and units of `L` are exactly the
   images of elements outside `P`.
2. **Given** `L`, **When** `L.maximal_ideal()` and `L.residue_field()` are called, **Then** they
   return the maximal ideal and a pair `(k, rho)` of a Sage field and the residue map, with
   `rho(iota(x)) == k.zero()` for `x` in `P`.
3. **Given** any facade object, **When** `.oscar()` is called, **Then** it returns the retained
   Oscar realization.
4. **Given** `L.quotient(I)` for `I` other than the maximal ideal, **When** it is called,
   **Then** `NotImplementedError` is raised; for the maximal ideal it returns the residue field.
5. **Given** an ideal that is not prime, **When** `prime_localization` is called, **Then**
   `ValueError` is raised; an ideal of another ring raises `TypeError`; a prime of `ZZ` given
   by more than one generator raises `ValueError`. In each case the worker remains usable.
6. **Given** a released or stale Oscar realization obtained through `.oscar()`, **When** it is
   used, **Then** the error kind is `released-object` or `stale-object` respectively.

---

### User Story 5 - Compose several backend operations in one request (Priority: P2)

A Sage user who builds a computation graph sends it as one structured batch instead of one
request per step.

**Independent Test**: `tests/test_bridge_objects.py` case
`test_structured_batch_preserves_intermediate_identity_in_one_request`.

**Acceptance Scenarios**:

1. **Given** steps of the `JuliaBatchStep` shape (`op`, optional `bind`, `name`, `function`,
   `args`, `kwargs`, `object`, `other`, `value`, `index`) with `batch_ref(name)` references to
   earlier bound results, **When** `batch(steps)` runs, **Then** all steps execute in one
   subprocess request and intermediate values keep their backend identity.
2. **Given** `result="retained"`, **When** the batch ends, **Then** the final value is a handle
   regardless of the conversion policy; with the default `result="automatic"`, the conversion
   policy of Story 2 applies.

---

### User Story 6 - Extend conversion in either direction (Priority: P3)

A package author registers a Sage-to-Julia encoder for a new Sage type, or a Julia-to-Sage
materializer for a named target, without changing the object runtime.

**Independent Test**: `tests/test_bridge_objects.py` cases
`test_target_directed_sage_conversion_registry` and
`test_outbound_conversion_registry_is_recursive`.

**Acceptance Scenarios**:

1. **Given** `bridge.conversions.register_to_julia(predicate, encoder)`, **When** a matching
   value is sent, including nested inside containers, **Then** the encoder output is sent.
2. **Given** `bridge.conversions.register_to_sage(target, materializer)`, **When**
   `handle.sage(target)` is called, **Then** the materializer runs; an unregistered target raises
   `JuliaConversionError` and the handle stays usable.

### Edge Cases

- A Julia `Vector` of integers decodes to a Python `list`, not a Sage vector; Sage vectors are
  sent with container semantics.
- Integers beyond machine precision round-trip as Sage `ZZ` through `BigInt`.
- Garbage collection of a proxy during an in-flight request queues the release; stale proxies
  never enqueue releases.
- Display text never establishes identity or conversion (`docs/wire-format.md`).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The wire protocol is protocol version 1 as specified in `docs/wire-format.md`
  "Protocol framing": one request per line `op \t base64(payload)`, the `ok` and `err` reply
  forms, and the operations `exec`, `value`, `resolve`, `set`, `call`, `call_object`, `object`,
  `batch`, `materialize`, `release`, `ping` and `quit`. A replacement transport (#23) preserves
  every user-visible requirement of this specification (constitution B8).
- **FR-002**: The public Python API is the `__all__` of `sage_julia_bridge`: `Julia`,
  `JuliaBatchRef`, `JuliaHandle`, `PrimeLocalRings`, `SageOscarRealizationMap`, `batch_ref`,
  `julia`, `prime_localization`, and the errors `JuliaError`, `JuliaProtocolError`,
  `JuliaWorkerError`, `JuliaDispatchError`, `JuliaStaleObjectError`,
  `JuliaReleasedObjectError`, `JuliaConversionError` (also a `TypeError`).
- **FR-003**: `Julia` exposes `eval`, `sage`, `resolve`, `set`, `get`, `get_sage`, `call`,
  `batch`, `version`, `protocol_version`, `capabilities`, `quit`, context-manager use and the
  `conversions` registry; the module-level `julia` session is quit at interpreter exit.
- **FR-004**: `eval` is the only operation that evaluates Julia source text; no other operation
  interpolates values into source (constitution B7).
- **FR-005**: Dependencies point downward through the five layers of `docs/wire-format.md`
  "Layer boundaries"; the Python and Julia kernel files import no domain facade and dispatch on
  no Oscar domain type; Julia domain adapters live in `*_backend.jl` files
  (`tests/test_architecture.py`; constitution B4).
- **FR-006**: The worker's Julia project pins Oscar 1.8.2, the MRDI namespace version the
  decoder accepts, and every Julia artifact has a reliable source
  (`tests/test_julia_env_artifacts.py`; #17).
- **FR-007**: The MRDI decoder hard-rejects other namespaces or versions, `_type` names outside
  the whitelist, dangling `_refs` and malformed dimensions; mathematical errors are raised by the
  target constructors and propagate unmodified; nothing falls back to display text.
- **FR-008**: Values listed in `docs/wire-format.md` "Conversion limits" have no built-in native
  conversion; Julia results of those kinds remain retained objects.

### Key Entities

- **Session** (`Julia`): one owned worker at a time, identified by session and worker
  generation.
- **Foreign object** (`JuliaHandle`): a proxy for one worker-held value, with session, generation
  and backend ID.
- **Conversion registry**: outbound encoders by predicate and inbound materializers by target.
- **Realization map** (`SageOscarRealizationMap`): a Sage ring homomorphism backed by a retained
  Oscar map.
- **Prime localization**: `PrimeLocalizationParent`, its elements, ideals, residue field and
  maps.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every tier 1 test named above passes against the pinned Julia/Oscar environment in
  the shared math container, with no mocks, skips or xfails.
- **SC-002**: The Oscar-wide conformance campaign of #13 is the acceptance for breadth beyond the
  named domains; its corpus, report and any performance budgets are owned by #13 and are not
  restated here.

## Assumptions

- POSIX host only (constitution E4).
- `prime_localization` takes the `ZZ` route for `base is ZZ` and otherwise forwards the base ring
  and the prime's generators to Oscar `ideal`, `complement_of_prime_ideal` and `localization`.
  Tests exercise `ZZ` and polynomial rings over `QQ` in `degrevlex`; other base rings are not
  covered by any test and their behaviour is whatever that forwarding yields.
- Native conversion beyond the current subset (fraction fields, quotient rings, number fields;
  #1 tranche 2) is future work and not part of this baseline.
