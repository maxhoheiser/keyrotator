# Proposal

## Why

The key tool's ledger knows one thing per key: the last record is the key the files hold (`{"salt", "keys",
"seen"}`, `Ledger` and `Record(issued, written, digest)` in the key tool). It does not know whether that key has
reached every store yet. So `rotate` decides from the provider's list alone: a `cycle` that made a key and then
stopped at `push` (a person typed no, a store refused, the terminal closed) leaves a key in the files that no store
holds, and `cycle --force` run again issues a second one beside it. `list` cannot tell a key that reached every store
from one that never left the files. `seen` sits beside the records, per key, and is dropped at every new record, so
the ledger cannot say which stores held the key that was replaced. ARCHITECTURE D9 and §7 give the ledger stages after AWS
Secrets Manager's: `pending`, `current`, `previous`, with per-store times on each version.

Board step **04** (`04-rotation-stages`, Linear **MAX-8** "04 · Rotation stages", milestone **M0 Core**). It depends
on **01** (`01-core-port`, MAX-5), which ports the ledger in the key tool's format, the steps and their tests; it
blocks **12** (`12-release-0-1-0`, MAX-16), whose `docs/ADOPTING.md` describes the migration.

## What Changes

- **Ledger version 2** (`.env.keys.json`, mode 600, beside the value files): `{"version": 2, "salt", "keys"}`, each
  key a list of versions oldest first, each version `issued`, `stage`, `written`, `digest` and `seen` (store label →
  since when that store is known to hold it). The digest is unchanged (HMAC-SHA256 under the ledger's salt, 16 hex
  characters); never a key. The ledger's API is named (design.md Decision 1): `files_version` replaces 01's
  `current`, which would otherwise answer a pending version under the name of another stage; `note` takes a stage;
  `promote`, `give_up`, `drop` and `forget` move versions; `since` says from when a store must be proven.
- **Stages per step** (design.md Decision 2): `rotate` adds a `pending` version; `check` records a key the ledger does
  not know as `current` where the key has no version yet and `pending` otherwise; `push` notes per-store times on the
  version the files hold; `verify` makes a pending version `current` once every store and copy holds it (or the key
  has no store) and the earlier current one `previous`; `prune` makes a pending version current where it proves its
  stores to end an earlier key, as the key tool's `prune` already proves them, and leaves a lone pending version to
  `verify`.
- **`rotate` issues no second pending key.** While the files hold a pending version it names it, since when, and
  `push` / `verify`, issues nothing and fails nothing, so `cycle` resumes an interrupted run. `--force` with such a
  version is refused, naming the way out its provider leaves: delete it at the provider for a listed key (a disabled
  OpenRouter key stays listed), write a new key into the files and `check` for a key made by hand, `push` and `verify`
  alone for a secret made here or a key renewed in place (by a provider's `rotate_credentials`, or by 08's
  `steps.reset`). The file and pending checks run before any route by provider.
- **A pending version the files hold is given up only on a refusal**: where its provider does not list it, `rotate`
  tries the files' key once and makes the version `previous` only where the provider refuses the key; a key that
  still answers, or a try that could not be made, keeps it pending, and nothing is issued. A try says it could not be
  made with `Unanswered`, a `str` subclass in `keyrotator/model.py`, so no caller that reads its text changes;
  OpenRouter's try answers it for no answer, 408, 429 or a 5xx on either of its calls, and for a 403 or an unreadable
  list of the models a key may call.
- **A version leaves the ledger only where `prune` ended it** (owner's answer to the critic's round 3): revoked from
  its provider's list, or for a key no call lists forgotten after its proof and question. A version its provider no
  longer lists stays `previous` with its store times, so a store that held a given-up key is still proven anew.
- **A pending version the files no longer hold becomes `previous`** (owner's decision, design.md Decision 12):
  `rotate` gives it up for every provider, with or without `--force`, and the files' version stands; for a key whose
  new key ends the earlier by itself it names `rotate <key> --force`, and files that hold different keys fail it.
  `check`'s "the files hold <A> again" names `rotate <key>`, which gives it up, beside the key tool's way out, and
  files that hold a given-up version are named as such; `prune` ends the given-up version from its provider's list
  (keeping the newest issued key the ledger does not hold as `previous`) or by its question; and a store the ledger
  saw holding the given-up version is proven anew, and dated anew, so `push` sets the files' key there before `prune`
  revokes the other.
- **Migration**: a ledger the key tool wrote is read as version 2, its salt and every digest kept: each key's last
  record `pending`, carrying that key's `seen` times, every earlier record `previous`, until the first `verify`
  decides. Reading it asks no store. It is written at the first step that saves the ledger, and the key tool's file
  stays beside it as `<ledger>.v1` (mode 600, never overwritten). `list` migrates in memory and writes nothing. A
  ledger of a later version is refused untouched.
- **`list` shows the stage**: `PENDING since …` (never `DUE`), `current`, `current until verify …`, `previous`, first
  in each verdict beside the key tool's `in the files`, `REPLACED`, `UNKNOWN` and `DUE`, and a pending count in its
  closing line.
- **`prune` reports OpenRouter's `propagation_seconds`** (ARCHITECTURE §7, VENDOR-FACTS §6), which 01 left to this
  change: `revoke_credentials` answers the seconds a deleted key may still be served (the OpenAPI file allows only
  300), and `prune` names them on the line of the key it revoked.
- Not **BREAKING** for keyrotator (no release exists yet), but one-way for the key tool: once keyrotator writes a
  ledger, the key tool refuses it ("is not what this module wrote"); the `.v1` copy is the key tool's file as it was.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `core/ledger`: versions by stage with per-store times replace the key tool's records and `seen`; the refusals of a
  version 2 file of another shape; the format requirement of 01 is removed; a key tool ledger migrates keeping its
  salt, every last record pending, no store asked; a later version is refused.
- `core/steps`: the stage each step enters or leaves (rotate, check, verify, prune), `rotate`'s refusal of a second
  pending key and of `--force` with the way out per provider (01's requirement of a provider that renews in place
  included), giving up a pending version the files hold only on a refusal of its key, giving up one the files no
  longer hold, a store that held a given-up version proven anew, `check`'s sentences for files that hold another
  version the ledger knows, `prune` keeping the newest key the ledger does not hold as previous (01's "prune ends
  nothing while a store lacks the newest key"), promoting what it proves and forgetting only a version it revoked,
  the resume of `cycle`, `list` with stages, `verify` proving against the version the files hold, and `prune` naming a
  revocation's propagation time.
- `connectors/openrouter`: `revoke_credentials` answers OpenRouter's `propagation_seconds` (01's "A key is deleted by
  its hash"); a try that could not be made says so (408, 429, a 5xx, no answer; a refused or unreadable models list).
- `connectors/basic-providers`: `rotate` of a key made by hand and of a secret made here with a pending version, each
  with its own way out (01's two `rotate` requirements); `prune` of a key made by hand keeps the version the files
  hold and asks about the others, a given-up renewal among them (01's "prune of a key made by hand asks whether the
  earlier one is ended").

## Impact

- Code: `keyrotator/ledger.py` (versions, stages, the API of design.md Decision 1, migration, the `.v1` copy;
  `Ledger.open(path)` keeps 01's signature), `keyrotator/steps.py` (rotate, check, push, verify, prune, list),
  `keyrotator/model.py` (`Unanswered`; `revoke_credentials` answers a propagation time or `None`) and
  `keyrotator/providers/openrouter.py` (its try answers `Unanswered` where it could not be made; it reads
  `propagation_seconds`). A key renewed in place records its new version with `note(…, "pending")` and reads
  `files_version`: a provider's own `rotate_credentials`, and 08's `steps.reset`, which depends on 04.
- Tests: `tests/unit/test_stages.py` (TESTING §2: every transition, the resume, the migration, the refusals, a
  pending version the files no longer hold) and, in `tests/unit/test_openrouter.py`, two tests of OpenRouter's try,
  one of its propagation time and one of a pushed, given-up key it no longer lists. The
  ported ledger and step tests keep every assertion but the format assertion of
  `test_it_holds_a_digest_and_never_the_key`; design.md Decision 9 lists the calls and setup lines that change (that
  test's `note`, one `current(...)` call, one setup line of `test_list_reads_the_ledger_and_no_value_file`, the
  helpers `records()` and `age()` of `tests/unit/keytable.py`). 01's test of the removed format requirement is
  deleted in the commit that writes version 2 and replaced by the migration tests; 01's test of a secret made here
  gets a current secret in its setup and runs without, then with `--force`.
- External systems: the file system of a checkout (the ledger and its `.v1` copy; tests write their own under
  `tmp_path`); a provider's list of keys, which `rotate` and `prune` already read; a provider's try
  (`check_active_credentials`, for OpenRouter `GET /key` with the key itself), which `rotate` now sends once for a
  pending version the files hold and its provider does not list; OpenRouter's answer to `DELETE /keys/{hash}`, which `prune` already
  sends, now read for `propagation_seconds`. No new endpoint, no call to GitHub or the keychain that 01 does not make,
  and no store asked to read a ledger.
- Docs: ARCHITECTURE §7 (the format and API, the transitions of design.md Decision 2, the migration rule of Decision
  8 in place of §7's, the decision-log entries of Decisions 3, 5, 6, 8 and 12), §6 (`revoke_credentials` answers a
  propagation time, a try may answer `Unanswered`), §12 (one open question that blocks nothing), VENDOR-FACTS §6 (the type of
  `propagation_seconds`; what the OpenAPI file does not say about `GET /keys`), TESTING §2, AGENTS.md Code Structure,
  CHANGELOG `## Unreleased` / `### Added` (version 2, the migration, the `.v1` copy, and that the key tool cannot read
  a migrated ledger; no keyrotator contract breaks, so no `!` title).
- Open questions: none of ARCHITECTURE §12 blocks this change. When `GET /keys` first lists a new key is not stated
  by the OpenAPI file (https://openrouter.ai/docs/openapi/openapi.yaml, read 2026-12-19); 04 relies on it nowhere
  and task 4.1 records it as a question that blocks nothing. Points ARCHITECTURE §7 leaves open or that this change
  decides otherwise, each a decision-log entry: how `check` records a key (design.md Decision 3), when `prune` may
  promote (Decision 5), when a pending version the files hold is given up (Decision 6), the migrated stage and the
  copy of the key tool's file (Decision 8), and a pending version the files no longer hold (Decision 12). The
  owner's two answers to the critic's round 2 (2026-12-19) are Decisions 12 and 6, and the answer to round 3 (a
  version leaves the ledger only where `prune` ended it) is in Decision 6.
- Process: every MODIFIED block copies a requirement of 01, which is not archived; task 1.1 re-copies each from 01's
  archived specs at apply time and diffs it (design.md Decision 13).
- Linear: MAX-8. The pull request opens with `Closes MAX-8`.
