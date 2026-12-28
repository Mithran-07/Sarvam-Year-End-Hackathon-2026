# CP31 synthetic account coordination

This is an offline exercise, isolated from all existing runner entry points. No production account directory, credentials, service, background worker or live transport is provided. Use only a disposable local filesystem. The tests use an empty owner-only directory and a synthetic opaque account digest.

## Protocol

1. A trusted test harness calls provision_fixture once with the root, account and four normalized native snapshots. Keep the immutable Binding outside the checkout. It pins the root and all file identities, account and native baselines. Never recreate a missing binding or infer one from a surviving journal.
2. execute_fixture opens the root and account.lock, attempts.sqlite3 and journal.seal without following links. Require the pinned device and inode, current owner, directory mode 0700, file mode 0600, regular single-link files and no unknown files or SQLite sidecars. Hold a nonblocking exclusive flock across the complete operation. Each checkout must use the same binding.
3. Verify the journal digest, SQLite integrity, schema and account binding. Check every native ledger, including historical consumption, active ceilings and unresolved state. Any missing ledger, ambiguous record, count drift or changed ceiling blocks dispatch. Check the requested runner's ceiling and the account-wide unique operation digest. A new manifest cannot make a previous operation eligible again.
4. Write and sync a DIRTY seal, commit the uncertain attempt in SQLite using FULL synchronization and fullfsync, sync the directory and replace the seal with the synced database digest. Recheck file identity before the synthetic callback. The journal contains only fixed runner labels, digests, sequence and status.
5. The callback must maintain its native ledger and return a definite receipt digest. Verify the native increments and only then confirm the shared attempt. An exception, bad receipt, missing increment or interrupted callback leaves an uncertain attempt. A failed transaction or incomplete seal blocks use even if SQLite rolled back. There is no automatic retry.
6. reconcile_fixture is a separate explicit synthetic review operation. Require an evidence digest and matching native counts with no remaining native uncertainty. A reviewed attempt stays consumed and its operation ID remains unavailable. A dirty seal or corrupt journal is outside this recovery path. Quarantine those artifacts for review.

## Trust and limitations

The tests exercise the real pilot, exploratory, Content Studio and Voice Agents ledger classes on temporary data. The harness supplies the native snapshot reader. The prototype checks the normalized counts and flags, not the provenance of an arbitrary callback. A caller can instantiate a different synthetic binding. A digest is not proof of owner approval. A local checksum detects accidental corruption but does not authenticate an attacker-writable database and seal.

The prototype assumes trusted, cooperative processes and an owner-controlled directory. The pinned paths and identity checks detect replacement at the checked boundaries. They cannot stop a privileged writer or eliminate races with a malicious same-user process between checks. The live design must isolate credentials, filesystem and network access from checkouts. A local lock cannot exclude other machines, dashboard sessions or external users. There is no exactly-once remote guarantee.

The full journal is sealed on each write. This is suitable for the bounded offline workloads. No change to the existing pilot 48-attempt cap, native phase limits, approval gates or scientific claims is included.
