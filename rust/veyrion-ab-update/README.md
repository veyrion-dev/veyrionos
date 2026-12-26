# veyrion-ab-update — signed A/B delta update engine (v0.5)

Standalone Rust crate, **zero external crates**: SHA-256 and JSON are
implemented in-tree (`src/sha256.rs`, `src/json.rs`); ed25519
sign/verify is delegated to the `openssl` CLI already in the
VeyrionOS rootfs. Builds offline. Not yet wired into the ISO,
bootloader, or the parent `rust/` workspace — that integration is a
separate explicit step.

## Model

- A release image is split into fixed **64 KiB chunks** (`--chunk-size`
  to override). The JSON manifest (`veyrion-ab-manifest/1`) lists every
  chunk's offset/len/SHA-256 plus the whole-image SHA-256 and version.
- The manifest is signed with **ed25519** (exact file bytes). Clients
  verify the signature before trusting any hash in it.
- `plan` computes the download set: unique target chunks whose hash is
  not already present in the current slot. Nothing else is fetched.
- `apply` reconstructs the target image from reusable chunks of the
  current image + fetched chunks from a local mirror directory
  (`mirror/<sha256>` files, produced by `export-chunks`). Every chunk
  hash and the final whole-image hash are verified; output is written
  to a temp file, fsynced, and renamed into place only on success — a
  failed apply never leaves a partial slot image.
- A/B state (`veyrion-ab-state/1` JSON): `active`, `pending`,
  `previous`, `attempts_left`/`max_attempts`, versions. After apply,
  `set-pending` marks the new slot; `boot-ok` promotes it;
  `boot-fail` decrements attempts and, when they run out, rolls back
  automatically to the previous slot and clears pending.

## Key policy

The production signing key belongs to Ahmed, is kept offline, and its
private half **must never ship in an ISO** — only the public key ships
(e.g. `/etc/veyrion/update-public.pem`). `keygen` in this tool mints
throwaway **test keys only** and refuses to overwrite existing files.

## Commands

```
veyrion-ab-update make-manifest <image> <manifest.json> [--version V] [--chunk-size N]
veyrion-ab-update export-chunks <image> <mirror-dir> [--chunk-size N]
veyrion-ab-update keygen <private.pem> <public.pem>   # TEST KEYS ONLY
veyrion-ab-update sign <manifest.json> <private.pem> <sig>
veyrion-ab-update verify <manifest.json> <public.pem> <sig> [--image <image>]
veyrion-ab-update plan <current-manifest.json> <target-manifest.json>
veyrion-ab-update apply --current-image <img> --target-manifest <m.json> \
    --mirror <dir> --out <img> [--public-key <pub.pem> --sig <sig>]
veyrion-ab-update init <state.json> [--slot A|B] [--version V] [--max-attempts N]
veyrion-ab-update set-pending <state.json> <A|B> [--version V]
veyrion-ab-update boot-ok <state.json>
veyrion-ab-update boot-fail <state.json>
veyrion-ab-update status <state.json>
```

All commands print one line of JSON on success and exit non-zero with
`error: ...` on stderr on failure. `apply` without
`--public-key/--sig` works but warns loudly; production must always
pass them. `VEYRION_OPENSSL` overrides the openssl binary path.

## Build & test

Same way the v0.3/v0.4 Rust binaries were built: Alpine rust/cargo
1.100.1 in a chroot (musl binary). In an Alpine/VeyrionOS environment:

```
apk add rust cargo openssl
cargo test --offline
cargo build --release --offline
sh tests/run_tests.sh            # or: tests/run_tests.sh <binary>
```

Gotcha found while building: in a bare minirootfs chroot, cargo fails
with `could not execute process rustc -vV` if `/dev/null` does not
exist in the chroot — bind-mount `/dev/null` (and `/dev/urandom`)
plus mount `proc` first.

`bin/veyrion-ab-update` is the release binary built that way
(x86_64 musl, dynamically linked like the v0.4 `veyrion-update`,
658,808 bytes, not stripped). It needs `libgcc_s.so.1` + musl loader
at runtime, both present in the VeyrionOS rootfs; it does not run on
a plain glibc host.

## Known limits / next steps

- Mirror is a local directory; HTTP(S) chunk fetching is the next
  layer on top of `plan`'s download list.
- `apply --out` targets a regular file (atomic rename). Writing
  directly to a slot partition/block device needs a variant without
  rename; the hash verification logic is identical.
- Bootloader integration (reading state, choosing the slot, calling
  `boot-ok`/`boot-fail` from init) is not done yet.
- Fixed-size chunks only; content-defined chunking would shrink
  deltas when data shifts, at more complexity.
