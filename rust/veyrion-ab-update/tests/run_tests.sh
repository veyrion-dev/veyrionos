#!/bin/sh
# Integration tests for veyrion-ab-update.
# Usage: tests/run_tests.sh [path-to-binary]
# Default binary: ./bin/veyrion-ab-update, else ./target/release/veyrion-ab-update
# Requires: openssl, dd, cmp, grep, sed (all in the VeyrionOS rootfs / Alpine).
set -u
cd "$(dirname "$0")/.." || exit 1

BIN="${1:-}"
if [ -z "$BIN" ]; then
    if [ -x ./bin/veyrion-ab-update ]; then BIN=./bin/veyrion-ab-update;
    elif [ -x ./target/release/veyrion-ab-update ]; then BIN=./target/release/veyrion-ab-update;
    else echo "FAIL: no binary found (build first or pass a path)"; exit 1; fi
fi
case "$BIN" in /*) ;; *) BIN="$(pwd)/$BIN" ;; esac
echo "binary: $BIN"
"$BIN" version || exit 1

WORK="$(mktemp -d)"
if [ "${KEEP:-0}" = "1" ]; then echo "work dir kept: $WORK"; else trap 'rm -rf "$WORK"' EXIT; fi
cd "$WORK" || exit 1

PASS=0; FAIL=0
ok()   { PASS=$((PASS+1)); echo "PASS: $1"; }
bad()  { FAIL=$((FAIL+1)); echo "FAIL: $1"; }
# expect_ok <name> <cmd...>
expect_ok()   { name="$1"; shift; if "$@" >last.out 2>last.err; then ok "$name"; else bad "$name (exit $?)"; cat last.out last.err; fi; }
# expect_fail <name> <cmd...>
expect_fail() { name="$1"; shift; if "$@" >last.out 2>last.err; then bad "$name (unexpectedly succeeded)"; cat last.out; else ok "$name"; fi; }
# assert_contains <name> <file> <fixed-string>
assert_contains() { if grep -qF "$3" "$2"; then ok "$1"; else bad "$1 (missing: $3)"; cat "$2"; fi; }

CHUNK=65536

# ---- images: A = 16 random chunks; B = A with 2 chunks edited + 1000B appended
# (openssl rand: exact size everywhere; busybox dd short-reads /dev/urandom)
openssl rand -out slotA.img $((16*CHUNK)) 2>/dev/null
cp slotA.img slotB.img
printf 'VEYRION-EDIT-ONE' | dd of=slotB.img bs=1 seek=$((2*CHUNK+100)) conv=notrunc 2>/dev/null
printf 'VEYRION-EDIT-TWO' | dd of=slotB.img bs=1 seek=$((9*CHUNK+5000)) conv=notrunc 2>/dev/null
openssl rand 1000 >> slotB.img 2>/dev/null
# Expected delta: chunk 2, chunk 9, new tail chunk = 3 chunks, 2*65536+1000 bytes.

expect_ok "make-manifest A" "$BIN" make-manifest slotA.img manifestA.json --version 0.4.0
expect_ok "make-manifest B" "$BIN" make-manifest slotB.img manifestB.json --version 0.5.0
assert_contains "manifest B has 17 chunks" last.out '"chunks":17'

# SHA-256 cross-check against openssl (independent implementation).
if command -v openssl >/dev/null 2>&1; then
    OSSL_HASH="$(openssl dgst -sha256 slotB.img | sed 's/.*= //')"
    if grep -qF "\"image_sha256\":\"$OSSL_HASH\"" manifestB.json; then
        ok "image_sha256 matches openssl dgst -sha256"
    else
        bad "image_sha256 matches openssl dgst -sha256 ($OSSL_HASH)"
    fi
fi

# ---- plan: only the changed chunks
expect_ok "plan A->B" "$BIN" plan manifestA.json manifestB.json
cp last.out plan.json
assert_contains "plan changed_chunks=3" plan.json '"changed_chunks":3'
assert_contains "plan changed_bytes=132072" plan.json '"changed_bytes":132072'
assert_contains "plan total_chunks=17" plan.json '"total_chunks":17'

# ---- mirror with ONLY the changed chunks (proves nothing else is fetched)
expect_ok "export-chunks B (full mirror)" "$BIN" export-chunks slotB.img mirror-full
mkdir mirror
for h in $(grep -o '"sha256":"[0-9a-f]*"' plan.json | sed 's/"sha256":"//;s/"//'); do
    cp "mirror-full/$h" "mirror/$h"
done
N_MIRROR="$(ls mirror | wc -l | tr -d ' ')"
if [ "$N_MIRROR" = "3" ]; then ok "delta mirror holds exactly 3 chunks"; else bad "delta mirror holds exactly 3 chunks (got $N_MIRROR)"; fi

# ---- ed25519 test key, sign, verify
expect_ok "keygen (test key)" "$BIN" keygen test-private.pem test-public.pem
expect_ok "sign manifest B" "$BIN" sign manifestB.json test-private.pem manifestB.sig
expect_ok "verify manifest B" "$BIN" verify manifestB.json test-public.pem manifestB.sig
expect_ok "verify manifest B + image" "$BIN" verify manifestB.json test-public.pem manifestB.sig --image slotB.img
expect_fail "verify B manifest against A image rejected" "$BIN" verify manifestB.json test-public.pem manifestB.sig --image slotA.img

# Tampered manifest (version edited after signing) must be rejected.
sed 's/"version":"0.5.0"/"version":"9.9.9"/' manifestB.json > manifestB-tampered.json
expect_fail "tampered manifest rejected" "$BIN" verify manifestB-tampered.json test-public.pem manifestB.sig

# Corrupt signature must be rejected.
cp manifestB.sig manifestB-bad.sig
printf 'X' >> manifestB-bad.sig
expect_fail "corrupt signature rejected" "$BIN" verify manifestB.json test-public.pem manifestB-bad.sig

# Wrong key must be rejected.
expect_ok "keygen second test key" "$BIN" keygen other-private.pem other-public.pem
expect_fail "wrong public key rejected" "$BIN" verify manifestB.json other-public.pem manifestB.sig

# ---- apply: reconstruct slot B from slot A + 3 mirror chunks, signed
expect_ok "apply A->B (signed, delta mirror)" "$BIN" apply \
    --current-image slotA.img --target-manifest manifestB.json \
    --mirror mirror --out rebuiltB.img \
    --public-key test-public.pem --sig manifestB.sig
assert_contains "apply fetched_chunks=3" last.out '"fetched_chunks":3'
assert_contains "apply fetched_bytes=132072" last.out '"fetched_bytes":132072'
assert_contains "apply reused_chunks=14" last.out '"reused_chunks":14'
if cmp -s slotB.img rebuiltB.img; then ok "rebuilt image is byte-for-byte identical (cmp)"; else bad "rebuilt image is byte-for-byte identical (cmp)"; fi

# Apply with a tampered manifest must fail and leave no output behind.
rm -f should-not-exist.img
expect_fail "apply with tampered manifest rejected" "$BIN" apply \
    --current-image slotA.img --target-manifest manifestB-tampered.json \
    --mirror mirror --out should-not-exist.img \
    --public-key test-public.pem --sig manifestB.sig
if [ ! -e should-not-exist.img ]; then ok "failed apply leaves no partial image"; else bad "failed apply leaves no partial image"; fi

# Corrupt mirror chunk must fail the per-chunk hash check.
mkdir mirror-corrupt
cp mirror/* mirror-corrupt/
FIRST_CHUNK="$(ls mirror-corrupt | head -n 1)"
printf 'Z' | dd of="mirror-corrupt/$FIRST_CHUNK" bs=1 seek=0 conv=notrunc 2>/dev/null
expect_fail "apply with corrupt mirror chunk rejected" "$BIN" apply \
    --current-image slotA.img --target-manifest manifestB.json \
    --mirror mirror-corrupt --out rebuilt-corrupt.img \
    --public-key test-public.pem --sig manifestB.sig

# Missing mirror chunk must fail cleanly.
mkdir mirror-empty
expect_fail "apply with missing chunks rejected" "$BIN" apply \
    --current-image slotA.img --target-manifest manifestB.json \
    --mirror mirror-empty --out rebuilt-empty.img \
    --public-key test-public.pem --sig manifestB.sig

# ---- A/B state: rollback after simulated boot failures
expect_ok "init state (active A, 0.4.0)" "$BIN" init state.json --slot A --version 0.4.0 --max-attempts 3
expect_ok "set-pending B (0.5.0)" "$BIN" set-pending state.json B --version 0.5.0
assert_contains "pending is B" last.out '"pending":"B"'
expect_ok "boot-fail #1" "$BIN" boot-fail state.json
assert_contains "after fail #1 still pending B, 2 attempts left" last.out '"pending":"B"'
assert_contains "attempts_left=2" last.out '"attempts_left":2'
assert_contains "not rolled back yet" last.out '"rolled_back":false'
expect_ok "boot-fail #2" "$BIN" boot-fail state.json
assert_contains "attempts_left=1" last.out '"attempts_left":1'
expect_ok "boot-fail #3 (exhausts attempts)" "$BIN" boot-fail state.json
assert_contains "rolled_back=true" last.out '"rolled_back":true'
assert_contains "active slot back to A" last.out '"active":"A"'
assert_contains "pending cleared" last.out '"pending":null'
assert_contains "active version still 0.4.0" last.out '"version_active":"0.4.0"'
expect_ok "status after rollback" "$BIN" status state.json
assert_contains "status confirms active A" last.out '"active":"A"'
expect_fail "boot-fail with nothing pending is an error" "$BIN" boot-fail state.json

# ---- A/B state: successful boot promotes the pending slot
expect_ok "init state2" "$BIN" init state2.json --slot A --version 0.4.0
expect_ok "set-pending B on state2" "$BIN" set-pending state2.json B --version 0.5.0
expect_fail "set-pending to active slot rejected" "$BIN" set-pending state2.json A
expect_ok "boot-ok promotes B" "$BIN" boot-ok state2.json
assert_contains "promoted=true" last.out '"promoted":true'
assert_contains "active is B" last.out '"active":"B"'
assert_contains "previous is A" last.out '"previous":"A"'
assert_contains "active version 0.5.0" last.out '"version_active":"0.5.0"'
expect_ok "boot-ok again is a no-op" "$BIN" boot-ok state2.json
assert_contains "promoted=false on normal boot" last.out '"promoted":false'

# ---- edge: empty image and identical images
: > empty.img
expect_ok "make-manifest empty image" "$BIN" make-manifest empty.img manifest-empty.json --version 0.5.0
assert_contains "empty image has 0 chunks" last.out '"chunks":0'
expect_ok "plan A->A (no changes)" "$BIN" plan manifestA.json manifestA.json
assert_contains "identical images: changed_chunks=0" last.out '"changed_chunks":0'

echo "----------------------------------------"
echo "integration: $PASS passed, $FAIL failed"
[ "$FAIL" = "0" ]
