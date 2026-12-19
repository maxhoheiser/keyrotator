# Design

## Context

See proposal.md, Why. The state this change builds on:

- **01 on `main`** (01's design, Decisions 1, 2, 4, 9 and 14). `keyrotator/ledger.py` holds `Record`, `Ledger`,
  `moment`, `stamp` and `age_days`: the key tool's `Ledger` in its format, opened with `Ledger.open(config.ledger_path)`:
  `{"salt": <64 hex>, "keys": {<key>: [{"issued", "written", "digest"}, …]}, "seen": {<key>: {<store label>: <time>}}}`.
  `Record(issued, written, digest)`; the field `records` holds a key's records; `current(key)` is the last record;
  `note(key, record)` appends one and drops the key's `seen`; `forget(key)` keeps only the last record;
  `saw(key, store, again)` dates a store; `digest(held)` is
  `hmac.new(bytes.fromhex(salt), f"{ident}\n{secret}", "sha256").hexdigest()[:16]`; `save()` writes mode 600 in one
  step. `keyrotator/steps.py` holds, each taking the `Config` first, `rotate(config, key, force, by_hand)` (with
  `renew` for a key made by hand, `remake` for a secret made here, which `steps.rotate` routes by `isinstance`, and a
  provider's own `rotate_credentials(key, config, force)`), `patient_probe`, `in_files`,
  `recorded` (how `check` and `push` match the files' key to a record, adopting one it does not know), `in_stores`,
  `still_held`, `needed`, `prune`, `end_by_hand`, `standing`, `show_recorded`, `show_issued` and `cycle`, each as the
  key tool has them, run through `steps.dispatch(config, words)`. A provider offers `issue_credentials`,
  `list_credentials`, `revoke_credentials` (answering nothing) and `check_active_credentials` (answering `str | None`:
  the problem, or nothing for a key it proves), and says with `listed = False` that no call lists its keys (a key made
  by hand, a secret made here, a password renewed in place). 01's tests sit in `tests/unit/test_ledger.py`
  (TestTheLedger and 01's own ledger tests), `tests/unit/test_steps.py` (TestCheck, TestRotate, TestVerify,
  TestPrune), `tests/unit/test_commands.py` (TestTheCommands, `Own`, `Listed`), `tests/unit/test_openrouter.py` and
  `tests/unit/test_basic_providers.py`; the helpers `records()` and `age()` in `tests/unit/keytable.py`.
- **01's spec deltas** hold every requirement this change modifies or removes, copied whole into MODIFIED blocks.
  They were re-read on 2026-12-19 while 01 was revised again, and every block still matches 01's text before 04's
  changes. 01 is not archived yet, so its texts may still change: task 1.1 re-copies every block from 01's archived
  specs at apply time and re-applies 04's changes, which Decision 13 lists block by block.
- **Where the key tool decides from what.** "The files hold the last record" everywhere; `rotate` of a key a
  provider lists decides by the newest issued key's age, of a key made by hand or here by the last record's
  `written`; `prune` of a listed key revokes every issued key of the base but the newest, once `needed` finds the
  files hold the newest, every store and copy holds it since the record (`in_stores`) and no run older than that is
  going (`still_held`); it never forgets a record. `prune` of a key no provider lists forgets the earlier records on a
  yes, or unasked where `ended` is empty. Both return early, before any proof, where there is nothing to end ("nothing
  to revoke (1 key issued)", "nothing to end (1 recorded)"). Files that hold an earlier record fail `recorded` with
  "the files hold <earlier> again, which <last> replaced; <again>", `<again>` being "`rotate <key> --force` makes one
  it knows", or for a key made by hand "a new one is made by hand: <where>".
- **ARCHITECTURE §7** fixes the three stages, their entries and exits, per-version store times, the unchanged
  digest, the resume rule, the refusal of `--force` with a pending version and the migration rule. It names `rotate`
  as the only way in to `pending`, `verify` as the only way to `current` and a promotion as the only way to
  `previous`; Decisions 3, 5, 6, 8 and 12 say where keyrotator needs more or other and are decision-log entries.

## Goals / Non-Goals

**Goals:**
- A `cycle` interrupted anywhere resumes with the key it made; no second pending key, no pending version given up
  on a guess, and no pending version that locks its key once the files no longer hold it.
- The ledger says per version which stores hold it, and `list` shows the stage.
- A key tool ledger keeps working: same salt, same digests, no `check` needed after the upgrade, no store asked to read
  it.
- Every ported assertion stays but the one format assertion of Decision 9; the calls and setup lines that change are
  listed there.

**Non-Goals:**
- No timer and no unattended step: every transition happens in a step a person runs (ARCHITECTURE §7).
- No `revoked` stage: a version leaves the ledger once `prune` ended it (revoked it from its provider's list, or
  forgot it after its proof and question, as the key tool's `forget` does), and only then (Decision 6).
- No change to what `check`, `push` or `verify` prove beyond Decision 12's store times, to the digest, or to who asks
  which question.
- The key tool cannot read version 2. No writer of the old format is kept (Decision 8 keeps its file).

## Decisions

### 1. The format and the ledger's API (ARCHITECTURE §7)

```json
{
  "version": 2,
  "salt": "<64 hex characters>",
  "keys": {
    "<key>": [
      {"issued": "<name at the provider>", "stage": "previous", "written": "<UTC time>", "digest": "<16 hex>", "seen": {}},
      {"issued": "<name>", "stage": "current", "written": "<UTC time>", "digest": "<16 hex>",
       "seen": {"<store label>": "<UTC time>"}}
    ]
  }
}
```

Versions are kept oldest first; at most one `pending`, always last, and at most one `current`; every other version is
`previous`. A previous version may follow the current one: a pending version that was never promoted keeps its
place when `rotate` gives it up (Decisions 6 and 12) or a later renewal by hand replaces it (Decision 3). `version` is new: it tells version 2 from the key tool's file at a glance and lets a later keyrotator
refuse an older reader (Decision 7). Times stay the key tool's `stamp` (`%Y-%m-%dT%H:%M:%SZ`), store labels its
`Store.label`. *Rejected:* keeping `seen` beside `keys` with one map per stage: a store's time belongs to the value
it proved, and a map per key loses it at every rotation, which is the defect of the key tool's format.

The API in `keyrotator/ledger.py`, which every step and 01's ported tests call, and so does a renewal in place
that records its new version (Decision 2):

```python
Stage = Literal["pending", "current", "previous"]

@dataclass(frozen=True)
class Record:                      # unchanged: what a step made or adopted
    issued: str
    written: str
    digest: str

@dataclass
class Version:                     # one entry of the ledger
    issued: str
    written: str
    digest: str
    stage: Stage
    seen: dict[str, str]           # store label -> since when it is known to hold this version
    @property
    def record(self) -> Record: ...

@dataclass
class Ledger:
    path: Path
    salt: str
    versions: dict[str, list[Version]]   # replaces 01's field `records`
    migrated: bytes | None = None        # the key tool's file as read, until the first save copies it (Decision 8)
    @classmethod
    def open(cls, path: Path) -> Ledger: ...                 # unchanged signature; reads no store
    def digest(self, held: Held) -> str: ...                 # unchanged
    def files_version(self, key: str) -> Version | None: ... # 01's `current(key)`, renamed
    def note(self, key: str, record: Record, stage: Stage) -> None: ...
    def promote(self, key: str) -> Version | None: ...
    def give_up(self, key: str) -> Version: ...
    def drop(self, key: str, issued: str) -> None: ...
    def forget(self, key: str) -> None: ...
    def saw(self, key: str, store: str, *, again: bool = False) -> str: ...   # unchanged signature
    def since(self, key: str, store: str) -> str: ...
    def save(self) -> None: ...
```

- `files_version(key)` is the version the files hold: the pending one where there is one, else the current one. 01's
  `current(key)` is renamed so that it no longer reads as the stage `current`, which it is not while a version is
  pending. A renewal in place reads it for its age check.
- `note(key, record, stage)` appends `record` with no store times. `"pending"` turns an earlier pending version
  `previous`; `"current"` is for a key with no version yet (Decision 3). The stage is required: every caller says
  which (`rotate` and a renewal in place `"pending"`, `recorded` per Decision 3).
- `promote(key)` makes the pending version `current` and the earlier current one `previous`, and answers that earlier
  one, or `None`, so the step names both. Called by `verify` and `prune`.
- `give_up(key)` makes the pending version `previous` where it is and answers it. Called by `rotate`, where the
  provider refuses the key of a pending version it does not list (Decision 6) and where the files no longer hold the
  pending version (Decision 12). The version keeps its store times.
- `drop(key, issued)` removes one previous version once `prune` revoked it (Decision 6). No other call removes a
  version of a key its provider lists.
- `forget(key)` removes every version but the one the files hold (01's: every record but the last, which the files
  held). `end_by_hand` calls it once its proof passed, after a promotion where there is a pending version.
- `saw(key, store, again)` dates the store on `files_version(key)` with now where `again` is set, where the store has
  no time on that version, or where that time is earlier than `since(key, store)` (Decision 12); otherwise it answers
  the time it holds.
- `since(key, store)` is the time a store must be proven from: the files' version's `written`, or where the ledger
  saw that store holding another version later than that, the second after the latest such time (Decision 12).
- Each method that changes the ledger saves it, as 01's do.

No step reads a version by its place: the version the files hold is `files_version`, the earlier ones are the
`previous` ones. In every ported test the two readings agree: only a version that was pending and never promoted
can follow the current one, and no ported test makes one. So `end_by_hand` names `files_version` as the one it keeps and the previous versions as
the ones it ends, where the key tool names the last record and the ones before it.

*Rejected:* a stage setter on `note` alone (`note(key, record, stage="current")` for a promotion): a promotion moves
two versions at once and must name both. *Rejected:* keeping the name `current(key)` and letting it answer a pending
version: the stage and the accessor would disagree in every caller that reads both.

### 2. The transitions per step (ARCHITECTURE §2, §7)

"The version the files hold" is `files_version`: the key tool's "last record", which a given-up version (Decisions 6
and 12) alone can differ from.

| Step | Finds | Does to the ledger |
|---|---|---|
| `validate` | anything | nothing |
| `rotate` | no pending version, key due or `--force` | issues as the key tool does; adds the new version `pending`, `seen` empty; the current one stays |
| `rotate` | a pending version the files hold, kept by Decision 6 | nothing; names it, `push` and `verify`; passes (Decision 4) |
| `rotate --force` | a pending version the files hold, kept by Decision 6 | nothing; fails naming the way out its provider gives (Decision 4) |
| `rotate`, `rotate --force` | a pending version the files hold, its provider does not list it, and the provider refuses its key | makes it `previous` (`give_up`), says so, then as without one (Decision 6) |
| `rotate`, `rotate --force` | a pending version the files do not hold | makes it `previous`, says so (for a key whose new key ends the earlier by itself, with `rotate <key> --force`), then as without one (Decision 12) |
| `rotate`, `rotate --force` | a pending version, and target files that hold different keys | nothing; names it and why; fails (Decision 12) |
| `check` | the files hold `files_version` | nothing (the key tool's `ok, the files hold …`) |
| `check` | the files hold a version the ledger knows other than `files_version`, written before it | nothing; fails "the files hold <name> again, which <files_version> replaced; <again>", adding ", or `rotate <key>` gives up <files_version>, which is pending" where `files_version` is pending (Decision 12) |
| `check` | the files hold a version the ledger knows other than `files_version`, written after it (one `rotate` gave up, or a pending one a later renewal replaced) | nothing; fails "the files hold <name>, given up for <files_version>; <again>" (Decision 12) |
| `check` | a key the ledger does not know, no version yet | adds it `current` (Decision 3) |
| `check` | a key the ledger does not know beside versions | adds it `pending`; an earlier pending version becomes `previous` (Decision 3) |
| `push`, `update`, `push <place>` | a store proven or set | dates that store on the version the files hold (`saw`, Decision 1) |
| `push`, `verify`, `prune` | a store the ledger saw holding another version after the files' version went into them | proves it only from `since` (Decision 12) |
| `verify` | every store and copy proven, or no store | a pending version becomes `current`, the current one `previous`; says both |
| `verify` | a store not proven | nothing; fails as before |
| `prune` | a pending version and an earlier key to end | proves its stores as `verify` does and promotes it, or ends nothing and fails (Decision 5) |
| `prune` | a pending version and nothing to end | nothing; says so as before and names `verify` (Decision 5) |
| `prune` of a listed key | issued keys of its base | keeps the newest one the ledger does not hold as `previous` and revokes the others (Decision 12) |
| `prune` of a listed key | a previous version it revoked | removes it, naming it as forgotten (Decision 6) |
| `prune` | a version its provider no longer lists | nothing: it stays with its stage and store times, the "nothing to revoke" run included (Decision 6) |
| `prune` of an unlisted key | a yes that the earlier key is ended, or ended by its successor | removes every version but the files' one (`forget`) |
| `prune` | a revocation whose provider answers how long it takes to reach every request | names that time on the key's line (Decision 11) |
| `list` | anything | nothing; reads a key tool ledger as version 2 in memory (Decision 8) |

A key renewed in place (a provider's own `rotate_credentials`, ARCHITECTURE §6, or a key a route of `steps` renews by
its type, as 08, which depends on 04, renews its role password through `steps.reset`) records its new version with
`note(key, record, "pending")`, as `rotate` does, and reads `files_version`; `rotate` hands no key whose files hold a
pending version to either (Decision 4).

### 3. How `check` records a key the ledger does not know (decision-log entry, ARCHITECTURE §7)

ARCHITECTURE §7 names `rotate` as the way into `pending` and says nothing of `check`, which records a key older than
the ledger and a key a person wrote. keyrotator records the **first** version of a key `current`: the key was in use
before the ledger knew it, and 01's ported tests (`TestRotate`, `TestPush`, `TestVerify`, `TestCheck`) run `rotate`,
`push` and `verify` on such a key as on a current one. A **later** version is `pending`: a person wrote a new key into
the files, which is a rotation by hand that no store holds yet, and an earlier pending version the files no longer
hold becomes `previous` (still valid at its provider until `prune`). `push`, where it records a key it proved as the
key tool does, follows the same rule. *Rejected:* every adopted version `pending`:
`rotate` of a first key, and `rotate --force` of a key made by hand (`test_force_names_a_key_that_is_not_due`), would be
refused until a `verify` nobody asked for. *Rejected:* a later version `current` at once: a person's renewal would skip
the proof every store holds it, and `list` would call a key current that no store has.

### 4. `rotate` with a pending version the files hold: pass without `--force`, fail with it (ARCHITECTURE §7)

Without `--force` it is the resume: `cycle` goes on to `check`, `push` and `verify` with the pending key, so the step
passes and its line names the version, since when it is in the files, `push <key>` and `verify <key>`. With `--force`
the person asked for a new key that would be a second pending one: refused. The refusal names `push <key>` and
`verify <key>`, which make the version current, and the way to give it up that its provider leaves:

| Provider | Way to give it up, named by the refusal |
|---|---|
| lists its keys (`listed` true: OpenRouter, 05 to 08's issuing providers) | delete it at the provider, then `rotate <key> --force` again: the files still hold it, the list no longer does, its try is refused, and Decision 6 gives it up. Delete, not disable: OpenRouter's list holds disabled keys (01 reads it with `include_disabled=true`), so a disabled key stays listed and is never tried |
| a key made by hand (`ByHand`) | write a new key into the files, then `check <key>`: it records the new one `pending` and the earlier one `previous` (Decision 3) |
| a secret made here (`MadeHere`); a key renewed in place (a `rotate_credentials` provider, or a key `steps.reset` renews: 08's role password, `listed` false, no `rotate_credentials`) | none: `push` and `verify` are the way out |

A secret made here gets no way to give it up: no service holds it before `push`, so there is nothing to revoke, and
any secret that replaced it (one `check` records from the files, or the next `rotate --force`) would need the same
`push` and `verify`; adopting it is the shortest way out. A renewal in place has already ended the earlier key at its
service, so the pending version is the only one that works: a new key written by hand would mean renewing again at
the service, which breaks every store that already holds the pending one, and its try refuses a value the service
did not set. The wording for a key made by hand is pinned by the scenario "A renewal by hand not yet
verified", that for a secret made here by "A pending secret", that for a key renewed in place by the scenario "A
pending version" of "rotate of a provider that renews in place is the provider's", that for a listed key by "Forced
while pending".

Each way out works: the refusal is only reached while the files hold the pending version, and once they no longer
do, `rotate` gives it up (Decision 12) instead of refusing. Target files that hold different keys fail `rotate`
before either, naming the pending version, until a person makes the files agree (Decision 12).

**Order** (one `rotate` run, per key): first what ends `rotate` today before it reads the ledger, unchanged and with
its exit code: a target file that does not exist (exit 1), a key that waits for a line beside it, a line of a key made
by hand never filled. Then the pending check (Decisions 4, 6 and 12), before an age is read and before any route by
provider does anything: `renew` (a key made by hand), `remake` (a secret made here), a provider's own
`rotate_credentials`, 08's `steps.reset`, and `issue_credentials`. A route a later change adds to `steps.rotate` comes
after both checks too. So a missing file beside a pending version exits 1 naming the file, as 01's requirement
"rotate of a provider that renews in place is the provider's" says, and no route sees a key whose files hold a
pending version.

### 5. `prune` promotes a pending version it proves (decision-log entry, ARCHITECTURE §7)

The key tool's `prune` already proves what `verify` proves before it ends anything (`needed` runs `in_stores`), and
01's ported prune tests end the earlier key of a renewal by hand with no `verify` between
(`test_once_every_store_holds_the_newest_a_yes_forgets_the_earlier_one`). So where `prune` reaches that proof, which it
does wherever it has an earlier key to end (two issued keys or more of a listed key, two versions or more of a key no
call lists), it promotes a pending version once every store and copy holds it, then goes on as before (older runs, the
question). Where the proof fails it ends nothing and fails, as today.

Where `prune` has nothing to end it returns before any proof, as the key tool does ("nothing to revoke (1 key
issued)", "nothing to end (1 recorded)"), and does **not** promote: it adds `` `verify <key>` makes <name> current `` to
that line and the version stays pending. A pending version with nothing to end is common (the first secret `rotate`
makes here, every key of a migrated ledger that has one record, Decision 8), and `verify` is the step that proves it;
`prune` asking every store to prove a key it has nothing to end for would add store calls to a step that today makes
none there. *Rejected:* `prune` refusing a pending version until `verify` ran: it repeats the same proof in a second
command and breaks those tests' assertions. *Rejected:* `prune` promoting a lone pending version: see above.

### 6. Giving up a pending version the files hold: only on a refusal; a version leaves only where `prune` ended it (decision-log entry, ARCHITECTURE §7)

ARCHITECTURE §7: "the person revokes or adopts it first". Adopting is `push` and `verify`. Revoking is done where the
key lives. For a key its provider lists, `rotate` reads that list already (the newest key's age). A pending version
whose name the list does not hold is **not** taken as revoked on that alone: no source says a key is listed right
after it is issued, and the list leaves out an expired key (Vendor facts below), so a short list proves nothing.
Where the files hold the pending version (Decision 12 decides where they do not), `rotate` tries the files' key once
with the provider's `check_active_credentials`:

- the provider refuses the key: `give_up` makes the version `previous`, with a line that names it, that its provider
  neither lists nor accepts it and the provider's refusal; `rotate` goes on as for a key without a pending version, so
  `rotate --force` issues the next key. The version keeps its place and its store times (below);
- the key answers: the version is kept and named as any pending version (Decision 4), and nothing is issued;
- the try could not be made (owner's decision of 2026-12-19): the version is kept, named with why the try could not
  be made, and nothing is issued; the next `rotate` tries again.

**A refusal and a try that could not be made** are told apart by the try's answer. `keyrotator/model.py` adds
`class Unanswered(str)`: a problem that says the try could not be made, its text the same words as before. Since it
is a `str`, every caller that prints or compares the answer (`check`, `push`, `patient_probe`, 01's tests) is
unchanged; only `rotate`'s step above asks `isinstance(problem, Unanswered)`. OpenRouter's try makes two calls,
`GET /key` and then `GET /models/user` (01's "A key is proven by its own budget" and "… by the models it may call"),
and answers `Unanswered`:

- on either call, for no answer ("OpenRouter did not answer"), a status of 408 or 429, or a status of 500 or above
  ("OpenRouter answers <status>"; on the models call 01's "OpenRouter, asked for the models the key may call, answers
  <status> and no list of them"). A timeout, a rate limit (every operation documents a 429, VENDOR-FACTS §6) and a
  fault of the service say nothing about the key;
- on `GET /models/user`, also for a 403 and for a 200 without a list. That call follows a `GET /key` that took the
  key under the guardrail's budget, so a list OpenRouter refuses or sends unreadable says nothing about whether it
  still holds the key, and 01 already lets such a list prove nothing.

Every other failure is a refusal of the key: any other status of `GET /key` (401, 403: OpenRouter's answer about the
key itself), a management key, no budget, a models list that names other models than the guardrail's, and any other
status of `GET /models/user`. A models list that stays refused keeps the version pending, and Decision 4's way out
still ends it: once a deletion has propagated, a request with the deleted key no longer succeeds (VENDOR-FACTS §6),
so `GET /key` refuses it. A try of another provider that answers a plain `str` counts as a refusal: such a version can
be given up during an outage. That costs no key: it stays `previous`, `check` names `rotate <key> --force`, and
`prune` revokes it once the list shows it and the files hold the key `prune` keeps (Decision 12). 02's `http` try and
05 to 08's tries may answer `Unanswered` where they can tell. *Rejected:* raising 01's `Skipped` for a try that could
not be made: `check` takes `Skipped` as "nothing recorded" and passes, so an outage would pass `check`. *Rejected:* a
second method on the provider protocol: every provider would need it for one caller. *Rejected:* any failed try gives
the version up: an outage of a few seconds would cost a key that still works a new one.

The try is one call with no wait, not `patient_probe`'s: `rotate` gave the key that wait when it issued it, and a
wait of `PROBE_SECONDS` per key would hold a terminal for minutes on evidence the next run has anyway. A key
deleted at OpenRouter may still answer for up to `propagation_seconds` (300): it is kept meanwhile, and a later
`rotate` gives it up. A version given up although the provider still holds it (refused by the table's own rule, as
OpenRouter's try refuses a key without the guardrail's budget) leaves no key behind: it stays `previous`, and
Decision 12's keep rule passes over a version the ledger holds as `previous`, so `prune` revokes it once the list
shows it and the files hold the key `prune` keeps.

A key no call lists (`listed` false) is never tried this way: nothing lists it, and its way out is Decision 4's.

**A version leaves the ledger only where `prune` ended it** (owner's answer to the critic's round 3, 2026-12-19,
option C): a previous version of a listed key once `prune` revoked it, which it does only after `needed` passed; a
previous version of a key no call lists once `end_by_hand` forgot it, which it does only after its proof passed.
Nothing leaves because a list lacks it, not even in the run that finds one key issued ("nothing to revoke"), and
`rotate` gives a version up instead of removing it. A version its provider no longer lists (deleted or expired
there, or not listed yet) stays `previous` with its store times. Those times are what `since` proves a store from
(Decision 12): a store `push` set with a given-up key is proven anew even after its provider stopped listing it, and
`verify` names that store until `push` set the files' key there again. Such versions are history, as every record of
a listed key is in the key tool's ledger (its `prune` never forgets one); `list` shows what the provider lists, so
they show nowhere. A current version never leaves: it becomes previous first.

*Rejected:* a previous version leaving on every `prune` run whose list no longer holds it (round 3's plan): it took
with it the store times `since` reads, so after the owner deleted a given-up key by hand, or while the list lagged,
`verify` and `push` called a store that still held the given-up key proven. *Rejected:* leaving on a run whose proof
passed (the critic's option A): the "nothing to revoke" run proves nothing, and a second condition buys nothing the
first does not. *Rejected:* carrying the latest store times onto the files' version as a floor for `since` (option
B): one version holding another's times is the key tool's defect this change removes. *Rejected:* giving up a pending
version whenever the list lacks it (round 1): a short list would end a valid key and issue a second one.
*Rejected:* giving it up after a typed yes: the question asks a person to judge what the try proves. *Rejected:*
never giving it up: a pending key deleted at its provider would block `rotate --force` for good. *Rejected:* a flag
to give up a pending version the files hold: the refusal of its key is the evidence, a flag would give up a valid
key on a guess, and `rotate <key>` already gives up one the files no longer hold (Decision 12).

### 7. Refusals (ARCHITECTURE §7)

A file that is neither the key tool's format nor a valid version 2 is refused with 01's sentence ("is not what this
module wrote … move it away"), the four ported cases included. Version 2 adds: a version missing one of its five
fields (`issued`, `stage`, `written`, `digest`, `seen`), a stage outside the three, a second pending version of one
key, a second current version of one key, and a pending version that is not the key's last. A file with `version`
above 2 is refused naming it: moving it away, as the general sentence says, would lose the history a later keyrotator
wrote, so nothing is moved or written. A refused file is never changed.

### 8. Migration: the last record pending until `verify` decides (decision-log entry, ARCHITECTURE §7, §11)

A file with exactly `salt`, `keys` and `seen` and records of exactly `issued`, `written`, `digest` is the key tool's.
`Ledger.open(path)` reads it as version 2: each key's last record `pending`, carrying the times of that key's `seen`;
every earlier record `previous` with no times. The salt and every name, time and digest are kept, so every digest
stays valid and no `check` is needed. The first `verify` of a key proves its stores against the last record's
`written`, as for any pending version, and makes it `current` (Decision 2); `cycle` runs `verify` before `prune`, so
an upgrade followed by a `cycle` settles every key it names.

`Ledger.open` keeps 01's signature and reads the file alone: it calls no `Store` method, not even `label`, and opens
no store's copies. *Why not ARCHITECTURE §7's rule* ("`current` where every store of its targets was seen"): it needs
the table's stores in `Ledger.open`, and a store's `copies()` is a call to its service (Scalingo's review apps, 06),
so every `list`, which never saves, would call it, and a store that cannot be asked would block every step, the `check`
that writes the migration included. `verify` asks the stores and their copies anyway, so it decides with the evidence
§7's rule only guessed from `seen`. Task 4.1 corrects §7 and logs the decision. *Rejected:* the stores of the targets
without their copies: still a read of the table and of `seen` in a reader that should need neither, and a key whose
copies lack the value would come up `current`.

`list` and any other step that only reads migrate in memory and write nothing: `list` writes nothing today, and needs
no terminal for a key whose provider reads no management credential (01's requirement, as revised in its round 1).
The first step that saves the ledger writes version 2 and, before it, writes `migrated` (the key tool's file byte for
byte) to `<ledger>.v1` beside it (mode 600), unless that file exists; it is never overwritten. The key tool refuses
version 2 ("is not what this module wrote"), so the copy is how an owner who still runs the key tool goes back.
*Rejected:* writing back in the key tool's format (01's "The ledger keeps the key tool's format"): it cannot hold a
stage. *Rejected:* migrating without a copy: a one-way rewrite of the one file that knows which key every store
holds. The copy is named after the ledger the settings give, so a ledger outside `.env*` has a copy outside the
consumers' ignore rule `.env.*`; ADOPTING.md (12) says so.

### 9. The ported tests

Every ported test keeps its name and every assertion but one. What changes, each named in the pull request:

- `test_it_holds_a_digest_and_never_the_key`: its format assertion reads version 2 instead of the key tool's JSON
  under `keys` (the MODIFIED requirement "The ledger holds a digest and never the key"), and its `note` call gives the
  stage `"current"`. Its other assertions stay. This is the one changed assertion.
- `test_rotate_writes_a_key_that_came_under_its_guardrail_and_prints_none`: its `current(...)` call becomes
  `files_version(...)` (a pending version after `rotate`); it reads the same `issued` and `written`.
- `test_list_reads_the_ledger_and_no_value_file`: it renews a key by hand and lists it as `DUE`; a renewal by hand is
  `pending` until `verify` (Decision 3), so one setup line promotes it as `verify` would (`promote`). Its assertions
  stay (Decision 10 keeps every substring it asserts).
- The helpers `records()` and `age()` of `tests/unit/keytable.py` read `versions` instead of `records`: `records()`
  answers each version's `record`, so what the tests compare is the same three fields; `age()` re-dates the version the
  files hold.

`Ledger.open(path)` keeps its signature (Decision 8), so no ported call that opens the ledger changes. Ported tests
that keep every line, named because 04 changes what they pass through:
- TestPrune's prune of a key made by hand (`test_once_every_store_holds_the_newest_a_yes_forgets_the_earlier_one`,
  `test_a_key_whose_successor_ended_it_is_forgotten_unasked`, `test_a_no_keeps_the_earlier_record_and_fails_nothing`):
  its renewal is pending (Decision 3), and `forget` removes every version but the files' one, so the ledger holds the
  renewal alone from task 2.1 on, before `prune` promotes it (task 3.3); on a no, `prune` has promoted the renewal
  and both versions stay, as the test asserts.
- `test_a_new_key_in_the_files_is_the_next_record_and_an_earlier_one_again_is_refused`: its renewal is pending when
  the first key is written back, so from task 3.4 on the line adds "or `rotate api` gives up <second>, which is
  pending" after the substring it asserts ("… a new one is made by hand: made there").

01's own new tests:
- `test_a_ledger_of_the_key_tool_is_read_and_written_back_in_its_format` (`tests/unit/test_ledger.py`) proves the
  requirement this change removes and fails once `save` writes version 2; task 2.1, which makes it so, deletes it in
  the same commit, and task 2.2's migration tests take its place.
- `test_a_secret_under_the_maximum_age_is_not_made_again_without_force` (`tests/unit/test_basic_providers.py`): a
  secret `rotate` records is `pending`, and a forced run leaves it pending, so task 3.2 makes the secret current in
  the setup with `promote` and runs `rotate` without and then with `--force` (swapping the two runs where 01 has them
  the other way), its assertions unchanged; the MODIFIED requirement "A secret is made here" states that order. So the
  run without `--force` makes nothing by the age rule, not because a version is pending.

### 10. What `list` prints (01's `standing`)

Beside the key tool's words, never instead of them, and always first in a version's verdict, right after the age
where the line names one:

- a pending version: `PENDING since <written>, in the files: \`push <key>\`, then \`verify <key>\``, never `DUE`;
- the current version where the files hold it: `current, in the files`, then the key tool's `, DUE: \`rotate <key>\``
  where it is due;
- the current version beside a pending one: `current until \`verify <key>\` makes <pending> current`;
- a previous version: `previous, REPLACED: \`prune <key>\` ends it`, by its stage and not by its place, so a version
  `rotate` gave up that is newer than the files' one (Decision 12) is `previous` too, never "UNKNOWN: newer than the
  key in the files";
- an issued key the ledger does not know: as the key tool says it (`UNKNOWN`, or `REPLACED` by its age).

The closing line adds `<n> pending (\`verify\` makes one current)` right after the due count. So every substring the
ported `list` test asserts (`REPLACED`, `DUE`, "the same value as review", "1 replaced ... 1 due") is still printed.

### 11. `prune` reports OpenRouter's `propagation_seconds` (ARCHITECTURE §7; VENDOR-FACTS §6)

`DELETE /keys/{hash}` answers 200 with `{ deleted, propagation_seconds }` (VENDOR-FACTS §6). The OpenAPI file
(https://openrouter.ai/docs/openapi/openapi.yaml, read 2026-12-19) types `propagation_seconds` `number`, lists it as
required, allows the one value `300` (`enum: [300]`) and gives `300` as its example; it is the time requests with the
deleted key may still succeed while the deletion propagates. 01 reads the status alone and leaves the report to 04
(01's design, "Facts held against the port"). So `revoke_credentials(issued)` answers `float | None`: the seconds a
provider says a revocation takes to reach every request, or `None`. OpenRouter's answers `propagation_seconds` where
the 200 body holds a number, `None` otherwise: the key is deleted by then, so a body without the number must not fail
`prune` (validation at the boundary, ARCHITECTURE §2). `prune` shows the time in whole seconds, rounded up; `ByHand`
and `MadeHere` raise as before, and every other built-in answers `None`. `prune` adds the time to the line of the key
it revoked ("revoked <name>; requests with it may still succeed for up to <n> seconds"). It does not wait: the stores
no longer hold the key, and the delay only means the provider may still serve a request a person already moved away
from. *Rejected:* the provider printing the delay itself: a provider prints nothing in 01 (one output path, its
steps); *rejected:* `prune` sleeping for it: a wait that proves nothing, at a terminal. ARCHITECTURE §6's table gets
the answer of `revoke_credentials` (task 4.1). The fake's body is the documented example
`{"deleted": true, "propagation_seconds": 300}`; the case without the number strips that field from it and says so.

### 12. A pending version the files no longer hold becomes `previous` (owner's decision of 2026-12-19; decision-log entry, ARCHITECTURE §7)

A pending version can lose the files without being given up anywhere: `rotate` wrote B and `push` was declined,
then a person copied the current key A back to repair files that differed after a partial write, or restored a file.
Round 2 kept B pending there and refused `rotate --force`, while `check`, `push` and `verify` failed with "the files
hold A again, which B replaced", so no named way out worked, and for a secret made here nothing could ever end B.

**`rotate`**, with or without `--force` and for every provider, reads the files' key as `check` does once a pending
version exists (after Decision 4's file checks):

- the files hold the pending version: Decisions 6 and 4 decide;
- the files hold another key (the current one, an earlier one, one the ledger does not know, or a line not filled,
  which reads as another key): `give_up` makes the pending version `previous`, `rotate` says so ("<key>: <B> is
  pending, but the files hold another key: given up; `prune <key>` ends it"), and goes on as for a key without a pending
  version: the files' version stands (the current version stays current), and the age or `--force` decides whether a
  new key is issued, renewed or made;
- the target files hold different keys (`in_files` fails): the version is kept, and `rotate` fails for that key with
  `in_files`'s failure and the pending version's name, with or without `--force`; once a person makes the files agree,
  the next `rotate` decides again. It fails rather than passing as a resume: neither keeping nor giving up the version
  can be decided, `check` and `push` fail on such files anyway, and the key tool's `renew` already fails on them
  (`in_files`), so `cycle` stops at the first step that cannot go on.

**A key whose new key ends the earlier by itself** (a key renewed in place, by a `rotate_credentials` provider or by
08's `steps.reset`, and a key made by hand whose provider names no way to end the earlier one, `ended` empty): B
ended A at its service when it was made, so the files may hold a key the service no longer accepts, and `prune`
cannot help. Its line reads "<key>: <B> is pending, but the files hold another key: given up. <B> ended the keys
before it at its service, so the files may hold one it no longer accepts: `rotate <key> --force` makes the next
one". `prune` of such a key forgets the given-up version unasked once its stores hold the files' key, as
`end_by_hand` forgets every earlier version of it ("ended by the one that replaced it"); that is harmless, because the
next key `rotate <key> --force` makes ends B at its service, and where the key has a try, `check` fails on a key the
service refuses before `push` sends it anywhere.

**`check`'s "again" sentence** keeps the key tool's way out, which now works: `rotate <key> --force` gives up the
pending version and issues the next key, and a new key made by hand is recorded by `check` (Decision 3). `recorded`
fails wherever the files hold a version the ledger knows other than `files_version`, and tells two cases apart by
`written`, not by place:
- a version written before `files_version` (an earlier one): "the files hold <name> again, which <files_version>
  replaced; <again>", and where `files_version` is pending it adds the way that keeps the files' key: ", or `rotate
  <key>` gives up <files_version>, which is pending";
- a version written after `files_version` (one `rotate` gave up, or a pending one a later renewal by hand made
  `previous`, Decision 3): "the files hold <name>, given up for <files_version>; <again>". The key tool's sentence
  would say <files_version> replaced it, which reverses the order.

`push` and `verify` reach the same sentences through `recorded`.

**`prune`** ends B as an earlier key. For a key no call lists that is `end_by_hand` unchanged but for Decision 1's
reading by stage: it keeps the files' version and asks whether the previous ones, B among them, are ended. For a
listed key the key tool keeps the newest issued key and refuses while the files do not hold it, so B, newer than A,
would block every `prune`. `prune` of a listed key therefore keeps the newest issued key the ledger does not hold as
`previous` and revokes every other issued key of its base. An issued key the ledger does not know stays the one to
keep where it is the newest, so a key another run made that no ledger here names still stops `prune`, as today. A
version given up on a refusal (Decision 6) is held as `previous` too, so it is revoked once listed. In every ledger
without a given-up version the key kept is the key tool's newest.

**A store that held B is proven anew.** `push` dated every store it set with B on B. A GitHub secret is proven by
its date alone (set since the files' version went into them), and A went into the files before B, so a store that
holds B would pass as holding A, and `prune` would revoke B while that store still serves it. `Ledger.since(key,
store)` therefore answers the later of the files' version's `written` and the second after the latest time the ledger
saw that store holding another version; `push`, `verify` and `prune` (`needed`, `in_stores`, `unsettled`) prove each
store from it, so `push` sets A again where it set B. In a ledger without a given-up version no other version holds a
time later than the files' version's `written` (a version is dated only while the files hold it, and the next one is
written after that), so `since` is the key tool's `written` and no ported test sees a difference. The second after is
how a store's own comparison ("set at or after `since`", GitHub's) needs no change. B keeps those times until
`prune` ended it (Decision 6), so `since` still holds where the provider stopped listing B or the owner deleted it by
hand.

**A store proven anew is dated anew.** `still_held` asks a store who started before the time `saw` answers (runs,
containers). A store that holds A again after it held B, set outside keyrotator or proven by the value it gives back
(Railway, Scalingo), would keep A's time from before B was pushed, and the runs started while it held B would be
missed. So `saw` without `again` dates the store on A with now where its time there is earlier than `since(key,
store)` (Decision 1). GitHub stores already are, since `push` sets them again with `again`. In a ledger without a
given-up version `since` is A's `written`, which no store time on A precedes, so `saw` answers as the key tool's.

*Rejected:* question 1 B of the critic's round 2 (only `rotate --force` gives up B, then issues): a person who wants
to keep A would have to issue a key first. *Rejected:* C (`check` adopts the files' older version): `check` would
change the ledger on a key it found wrong, and `push` and `verify`, which share `recorded`, would too. *Rejected:*
re-dating A's `written` to now instead of `since`: `written` is also the age that makes a key made by hand or here
due, and a 91-day-old key would read as new.

### 13. The copied requirements are re-copied at apply time (owner's rule of 2026-12-19)

A MODIFIED block copies a requirement of a sibling change that is not archived, so the copy can drift from the text
that is archived. Task 1.1, the first of the apply, re-copies every block below from `openspec/specs/` after 01's
archive, re-applies 04's changes listed here, and diffs the result against the block in this change; where 01's text
changed, the re-copy is committed before any code. The REMOVED requirement is held to its archived title.

| Capability: requirement | 04's change to 01's text |
|---|---|
| core/ledger: The ledger holds a digest and never the key | every version it knows, with its stage and per-store times; the scenario's version, `"version": 2`, stage and `seen` |
| core/ledger: A ledger of another shape is refused | the five version 2 refusals and the later version; two scenarios added |
| core/ledger: The ledger keeps the key tool's format | REMOVED, with its reason and migration |
| core/steps: list reads the ledger and no value file | the stage words, the pending count, never `DUE`, "SHALL write nothing"; "and its renewal verified" in 01's scenario; one scenario added |
| core/steps: rotate of a provider that renews in place is the provider's | "and the files hold no pending version of the key"; two scenarios added |
| core/steps: verify proves every store of a key without trying it | "since the version the files hold went into them" for "since the ledger's record"; "record no key" |
| core/steps: prune ends nothing while a store lacks the newest key | "the key it keeps" for "the newest key", and the sentence that defines it; two scenarios added |
| connectors/openrouter: A key is deleted by its hash | the answer of `propagation_seconds`; one scenario added |
| connectors/basic-providers: rotate of a key made by hand names what a person does | "Unless the files hold its pending version", and the sentence on naming it; one scenario added |
| connectors/basic-providers: A secret is made here | "and none while the files hold a pending one"; "is current" and "without and then with `--force`" in 01's scenario; one scenario added |
| connectors/basic-providers: prune of a key made by hand asks whether the earlier one is ended | "the key it keeps, the version the files hold" for "the newest", "the others" for "the earlier one" (and "them" for "it"); one scenario added |

*Rejected:* copying once at planning time only: 01 was revised three times while 04 was planned.

## Vendor facts used

Every call 04 adds or reads anew goes through a provider of 01; no new endpoint.

| Call | Where | Fact | Source |
|---|---|---|---|
| `list_credentials` (OpenRouter: `GET /keys`, every page by `offset`, `include_disabled=true`) | `rotate` (Decision 6), `prune` (Decision 12) | expired keys are left out unless `include_expired=true`, which 01 does not send; one page holds the 100 most recent keys; no total. **Not stated:** when a key `POST /keys` made is first listed, and in which order | VENDOR-FACTS §6; https://openrouter.ai/docs/openapi/openapi.yaml (read 2026-12-19) |
| `check_active_credentials` (OpenRouter: `GET /key` with the key itself, then `GET /models/user?limit=20`) | `rotate`, only for a pending version the files hold that its provider does not list (Decision 6) | answers the key's own info; a key without the guardrail's budget is refused by 01's try; every operation documents a 429. No answer, 408, 429 or a status of 500 or above on either call, and 403 or a 200 without a list on the models call, are a try that could not be made | VENDOR-FACTS §6; 01's "A key is proven by its own budget" and "A key is proven by the models it may call" |
| `revoke_credentials` (OpenRouter: `DELETE /keys/{hash}`) | `prune` (Decisions 11 and 12) | 200 `{ deleted, propagation_seconds }`; `propagation_seconds`: `number`, required, `enum: [300]`, example 300 | VENDOR-FACTS §6; https://openrouter.ai/docs/openapi/openapi.yaml (read 2026-12-19) |

Task 3.2 adds the "not stated" line of `GET /keys` to VENDOR-FACTS §6 and task 3.5 the type of `propagation_seconds`.
The listing providers of 05 to 08 state no freshness either; Decision 6 relies on none. No library is added: the
`.v1` copy and the version 2 file use the standard library and 01's `write_private`.

## Risks / Trade-offs

- [An owner runs the key tool after keyrotator migrated the ledger] → the key tool refuses the file; `.v1` is its
  file as it was, and ADOPTING.md (12) says to stop using the key tool once keyrotator saved the ledger.
- [After the upgrade every key is pending until `verify`] → `rotate` names them and issues nothing, and
  `rotate --force` and `cycle --force` stop at `rotate` until then; the Migration Plan says to run `verify all` (or a
  `cycle` without `--force`) once, which asks nothing and sets nothing.
- [A pending version is stuck: a store refuses for good] → `rotate` names it and its way out each time; nothing
  forgets it silently.
- [The files no longer hold a pending version] → `rotate` gives it up and `prune` ends it (Decision 12); no step
  refuses with a way out that fails.
- [A store still holds a key `rotate` gave up] → it is proven anew from `since`, so `push` sets the files' key there
  before `prune` revokes the given-up one, also where its provider no longer lists it: the version keeps its store
  times until `prune` ended it (Decisions 6 and 12).
- [A store holds the files' key again by a way that is not `push` after a give-up] → `saw` dates it anew, so
  `still_held` asks about the runs and containers started while it held the given-up key (Decision 12).
- [The files hold a key whose service a give-up left behind] → for a key whose new key ends the earlier by itself, the
  give-up line names `rotate <key> --force`, not `prune` (Decision 12).
- [A pending key deleted at its provider still answers for a while] → kept until its try is refused (Decision 6); for
  OpenRouter at most `propagation_seconds` (300) after the deletion.
- [A pending key disabled instead of deleted] → it stays listed and is never tried; the refusal says to delete it
  (Decision 4).
- [A provider cannot be reached while a pending version is not listed] → kept and named (Decision 6); a try of a
  provider that does not answer `Unanswered` counts as a refusal: the version is given up and stays `previous`,
  `check` names `rotate <key> --force`, and `prune` revokes it once it is listed.
- [A pending version given up although its provider still holds it] → only where the files hold it and the provider
  refuses it now; it stays `previous`, so `prune` revokes it from the provider's list once the files hold the key
  `prune` keeps (Decision 6).
- [Versions a provider no longer lists stay in the ledger] → history, as every record of a listed key stays in the
  key tool's ledger; `list` shows what the provider lists, so they show nowhere; one entry per version ended outside
  `prune` (Decision 6).
- [Two keyrotator versions write one ledger] → a newer format than 2 is refused untouched by this one (Decision 7).
- [01's texts change again before 04 applies] → task 1.1 re-copies every MODIFIED block from 01's archive (Decision
  13).

## Migration Plan

1. Nothing to do by hand: the first step that saves the ledger after the upgrade writes version 2 and keeps
   `<ledger>.v1`.
2. Every key comes up `pending`: `verify all` (or `cycle`) makes each current whose stores hold it; `rotate` names
   them meanwhile.
3. Rollback: **move** `<ledger>.v1` back over the ledger (`mv`, so no `.v1` is left behind: a `.v1` that stays would
   keep the next migration from writing a fresh copy, and that migration would then overwrite the ledger with no copy
   of it), and run the key tool or a keyrotator before this change. Whatever happened after the migration (a rotation,
   a store dated) is not in the copy, and `check` records the files' key again.

## Open Questions

None that blocks: ARCHITECTURE §12 holds no question for this change, and the points §7 leaves open or that this
change decides otherwise are Decisions 3, 5, 6, 8 and 12, each a decision-log entry of task 4.1.

- **When does `GET /keys` first list a key `POST /keys` made?** The OpenAPI file does not say (Vendor facts). 04 does
  not depend on it: a pending version is given up only on a refusal of its key (Decision 6). Task 4.1 adds it to
  ARCHITECTURE §12 as the next free number, "Blocks: none", answered by a probe of the live suite (10) if a later
  change ever relies on it.
- Whether a provider other than OpenRouter answers a propagation time, or tells a try that could not be made, is each
  connector's (02's `http` try, 05 to 08); the protocol answers `None` for one that says no time, and a plain `str`
  counts as a refusal.
