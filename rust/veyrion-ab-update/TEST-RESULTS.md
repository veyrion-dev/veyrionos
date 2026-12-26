# Test results — veyrion-ab-update 0.5.0 (2026-12-26)

Environment: Alpine minirootfs 3.25.1 chroot, rust/cargo 1.100.1
(same toolchain that built the v0.3/v0.4 Rust binaries), OpenSSL 3.5.10.
Host has no cargo; the musl binary does not run on the glibc host
(missing libgcc_s.so.1), so all runs below are inside the chroot,
i.e. the same userland as VeyrionOS.

## cargo test --offline — 6 passed, 0 failed

```
running 6 tests
test json::tests::roundtrip ... ok
test tests::boot_fail_rolls_back_after_max_attempts ... ok
test tests::boot_ok_promotes_pending ... ok
test tests::manifest_validation_rejects_tampering ... ok
test tests::plan_only_changed_and_deduped ... ok
test sha256::tests::vectors ... ok
test result: ok. 6 passed; 0 failed
```

(SHA-256 vectors: empty, "abc", 56-byte FIPS vector, 1,000,000×"a",
odd-sized streaming vs one-shot.)

## tests/run_tests.sh — 59 passed, 0 failed

Scenario: slot A = 1 MiB random (16×64 KiB chunks); slot B = A with
2 chunks edited + 1000 bytes appended (17 chunks). Expected delta:
3 chunks / 132,072 bytes. The apply mirror contained ONLY those
3 chunks, proving nothing else is fetched; rebuilt image compared
byte-for-byte with `cmp`. Also covered: manifest/image hash
cross-checked against `openssl dgst -sha256`; tampered manifest,
corrupt signature, and wrong key all rejected; apply with tampered
manifest / corrupt chunk / missing chunk all rejected with no
partial output; rollback after 3 simulated boot failures
(active A, pending cleared, version stays 0.4.0); boot-ok promotion
to B; empty image; identical-image plan = 0 changed chunks.

Full output:

```
binary: /root/build/./bin/veyrion-ab-update
veyrion-ab-update 0.5.0
PASS: make-manifest A
PASS: make-manifest B
PASS: manifest B has 17 chunks
PASS: image_sha256 matches openssl dgst -sha256
PASS: plan A->B
PASS: plan changed_chunks=3
PASS: plan changed_bytes=132072
PASS: plan total_chunks=17
PASS: export-chunks B (full mirror)
PASS: delta mirror holds exactly 3 chunks
PASS: keygen (test key)
PASS: sign manifest B
PASS: verify manifest B
PASS: verify manifest B + image
PASS: verify B manifest against A image rejected
PASS: tampered manifest rejected
PASS: corrupt signature rejected
PASS: keygen second test key
PASS: wrong public key rejected
PASS: apply A->B (signed, delta mirror)
PASS: apply fetched_chunks=3
PASS: apply fetched_bytes=132072
PASS: apply reused_chunks=14
PASS: rebuilt image is byte-for-byte identical (cmp)
PASS: apply with tampered manifest rejected
PASS: failed apply leaves no partial image
PASS: apply with corrupt mirror chunk rejected
PASS: apply with missing chunks rejected
PASS: init state (active A, 0.4.0)
PASS: set-pending B (0.5.0)
PASS: pending is B
PASS: boot-fail #1
PASS: after fail #1 still pending B, 2 attempts left
PASS: attempts_left=2
PASS: not rolled back yet
PASS: boot-fail #2
PASS: attempts_left=1
PASS: boot-fail #3 (exhausts attempts)
PASS: rolled_back=true
PASS: active slot back to A
PASS: pending cleared
PASS: active version still 0.4.0
PASS: status after rollback
PASS: status confirms active A
PASS: boot-fail with nothing pending is an error
PASS: init state2
PASS: set-pending B on state2
PASS: set-pending to active slot rejected
PASS: boot-ok promotes B
PASS: promoted=true
PASS: active is B
PASS: previous is A
PASS: active version 0.5.0
PASS: boot-ok again is a no-op
PASS: promoted=false on normal boot
PASS: make-manifest empty image
PASS: empty image has 0 chunks
PASS: plan A->A (no changes)
PASS: identical images: changed_chunks=0
----------------------------------------
integration: 59 passed, 0 failed
```
