# Feature Specification: Feedback loop for work on sage-julia-bridge

**Feature Branch**: `000-feedback-loop`

**Created**: 2026-12-12

**Status**: Baseline (describes the loop implemented at `fb0a0d8` and the shared Sage profile of
`dzackgarza/ai-review-ci` at `19ecd59`)

**Input**: Constitution E1 and the global constitution default "Feedback-loop specification":
one specification per Spec Kit setup states what the focused loop runs, its process bound, how
each run records its timing, and the triage of a loop that gets slow. This is the only
specification in this repository that states timing.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Run one test file or one case (Priority: P1)

A contributor changes the bridge and runs only the test file, or the single case, that covers the
change, through the repository's own recipe.

**Why this priority**: Every change to the client, worker, conversion or localization layers is
checked this way before a commit. Full suites run in CI.

**Independent Test**: In a prepared checkout, `just test-file tests/test_bridge.py
JuliaBridgeTest::test_call` runs that one case against a real Julia worker and exits with the
case's pytest status.

**Acceptance Scenarios**:

1. **Given** a prepared checkout, **When** the contributor runs `just test-file <file>` with
   `<file>` a `.py` or `.sage` file under the repository, **Then** pytest runs that file inside
   the Sage interpreter with the plugins `qc_sage_session`, `qc_xfail_issues` and
   `qc_test_history`, and reports the 20 slowest durations.
2. **Given** a case name, **When** the contributor runs `just test-file <file> <case>`, **Then**
   only `<file>::<case>` runs.
3. **Given** a path outside the repository, a `.sage.py` preparse product, or any other
   extension, **When** the contributor runs `just test-file`, **Then** the recipe exits with
   status 2 and runs nothing.
4. **Given** a run that has not finished 60 seconds after it started, **When** the bound expires,
   **Then** the run is interrupted and killed 5 seconds later. The 60 seconds include any wait
   for the machine-wide heavy-gate slot that the Sage pytest runner acquires before starting.

### User Story 2 - Read the timing of earlier runs (Priority: P1)

A contributor who suspects that a test or the loop got slower compares the recorded durations of
that test across commits.

**Why this priority**: A slow loop is found from the records, not from a hunch (global default
"Timing history").

**Independent Test**: After two focused runs of the same file at different commits, the shared
reader `just -f ~/ai-review-ci/justfiles/sage.just -d . sage-pytest-history <substring>` lists
the per-test durations of both runs, labelled by commit.

**Acceptance Scenarios**:

1. **Given** any run through `just test-file`, `just test-ci` or the shared Sage pytest recipes,
   **When** the run ends, **Then** a new JSONL file `<UTC start>-<commit>.jsonl` exists under
   `.ai-review-ci/sage/pytest-history/` holding the commit, whether the work tree was dirty, the
   pytest arguments, the exit status, and the outcome and setup + call + teardown duration of
   every test. Earlier files are never overwritten.
2. **Given** a CI run of the shared workflows, **When** its tests have run, **Then** the same
   records are published as a GitHub Actions artifact named
   `RUN_ID-RUN_ATTEMPT-TIER-sage-sage-pytest-history`, with a requested retention of 90 days.

### User Story 3 - Triage a slow loop (Priority: P2)

A contributor whose focused run approaches or hits the 60-second bound measures before changing
anything.

**Independent Test**: The triage table described in FR-007 exists in the owning issue before any
optimization commit for a slow loop.

**Acceptance Scenarios**:

1. **Given** a focused run that was killed at the bound, **When** the contributor investigates,
   **Then** the recorded durations are read first, the cost of starting a Julia worker with
   Oscar loaded is measured separately from the test bodies, and the triage table is filled
   before a remedy is chosen.

### Edge Cases

- A focused run that waits for the heavy-gate slot held by another repository's gate can be
  killed by the 60-second bound without having started pytest. The record then holds no test
  entries; the run is a wait, not a slow test.
- `just setup` (toolchain preflight, installation into Sage's Python, `Pkg.instantiate` and
  `Pkg.precompile` of the worker project with Oscar 1.8.2) is preparation, not part of the
  focused loop. It has no process bound and records no timing.
- The commit and push hooks run `just test-commit` and `just test-push`, which parse staged or
  outgoing Python, Sage, JSON and TOML blobs only. They run no tests and record no timing.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The focused loop is `just test-file <file> [case]`, delegated to the `test-file`
  recipe of the shared Sage profile. It accepts exactly one existing `.py` or `.sage` file inside
  the repository and an optional case name.
- **FR-002**: The process bound of the focused loop is 60 seconds, enforced by
  `timeout --kill-after=5s 60s`. The bound includes the heavy-gate slot wait and Julia worker
  startup.
- **FR-003**: Builds, installs, Julia package instantiation and precompilation, the full suites
  and the [I13] conformance corpus stay out of the focused loop and out of the commit and push
  hooks. Full suites run in `just test-ci` and the scheduled `just ambient` audit in CI.
- **FR-004**: Every pytest run through the shared Sage recipes records its timing with
  `qc_test_history` as described in User Story 2. The repository adds no second recorder.
- **FR-005**: Records written locally stay in the ignored `.ai-review-ci/sage/pytest-history/`
  directory of the checkout that ran them; CI records are GitHub Actions artifacts. The global
  constitution default says timing records ship with the repository, and central QC keeps them
  out of Git. Until dzackgarza/ai#84 decides the rule, this repository follows central QC and
  commits no timing records.
- **FR-006**: Worker startup, Julia/Oscar load and `just setup` steps are not recorded by any
  recorder. Their timing is measured by hand when a triage needs it, and the measurement is kept
  in the owning issue.
- **FR-007**: A slow loop is triaged with a table kept in the owning issue before any
  optimization: operation, cost per call, multiplicative factors, aggregate cost, priority,
  proposed remedy, remaining measured cost (global default "Timing triage").

### Key Entities

- **Focused run**: one `just test-file` invocation; one file, optionally one case.
- **Timing record**: one JSONL file per pytest run, written by `qc_test_history`.
- **Heavy-gate slot**: the machine-wide advisory lock that serializes heavy QC gates across
  repositories (`ai-review-ci/tool-artifacts/scripts/heavy-gate-lock.sh`).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every test file in `tests/` can be selected by `just test-file` without any other
  command.
- **SC-002**: Every focused run leaves one new timing record whose test entries name the commit
  and dirty state of the tree it ran on.
- **SC-003**: No number in this specification other than the 60-second bound, the 5-second kill
  grace and the 90-day artifact retention, each taken from the shared Sage profile.

## Assumptions

- The checkout has been prepared with `just setup` and the shared `ai-review-ci` checkout is at
  `~/ai-review-ci`, as the justfile's delegation lines require.
- Tests run in the shared math container `ghcr.io/dzackgarza/sage:develop` (constitution E2).
