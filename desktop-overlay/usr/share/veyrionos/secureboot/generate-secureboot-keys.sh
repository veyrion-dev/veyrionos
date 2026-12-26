#!/bin/bash
# Generate a VeyrionOS Secure Boot key hierarchy: PK -> KEK -> db.
# Usage: generate-secureboot-keys.sh <output-dir> [rsa-bits] [days] [label]
#   test:       ./generate-secureboot-keys.sh test-keys 2048 365 "VeyrionOS TEST"
#   production: ./generate-secureboot-keys.sh /secure/offline/veyrion-keys 4096 3650 "VeyrionOS"
# SECURITY: private keys (*.key) must NEVER ship in an ISO/repo. Keep production
# keys offline/encrypted, sign releases on a trusted machine, ship only *.crt/*.cer.
set -euo pipefail
OUT="${1:?output dir required}"; BITS="${2:-4096}"; DAYS="${3:-3650}"; LABEL="${4:-VeyrionOS}"
[ -e "$OUT/PK.key" ] && { echo "refusing to overwrite existing keys in $OUT" >&2; exit 1; }
mkdir -p "$OUT"; chmod 700 "$OUT"; cd "$OUT"; umask 077

mk() { # name signer-name(or self) cn
  openssl genrsa -out "$1.key" "$BITS" 2>/dev/null
  openssl req -new -key "$1.key" -subj "/CN=$3/" -out "$1.csr"
  if [ "$2" = self ]; then
    openssl x509 -req -in "$1.csr" -signkey "$1.key" -days "$DAYS" -sha256 \
      -extfile <(printf 'basicConstraints=critical,CA:TRUE\nkeyUsage=critical,digitalSignature,keyCertSign\n') \
      -out "$1.crt" 2>/dev/null
  else
    openssl x509 -req -in "$1.csr" -CA "$2.crt" -CAkey "$2.key" -CAcreateserial \
      -days "$DAYS" -sha256 \
      -extfile <(printf 'basicConstraints=critical,CA:TRUE\nkeyUsage=critical,digitalSignature,keyCertSign\n') \
      -out "$1.crt" 2>/dev/null
  fi
  openssl x509 -in "$1.crt" -outform DER -out "$1.cer"
  rm -f "$1.csr"
}
mk PK  self "$LABEL Platform Key"
mk KEK PK   "$LABEL Key Exchange Key"
mk db  KEK  "$LABEL Signature Database"
chmod 600 ./*.key; chmod 644 ./*.crt ./*.cer
echo "keys in $OUT (RSA-$BITS, $DAYS days):"; ls -l
echo "ship ONLY *.crt/*.cer; *.key stays offline, never in ISO/repo."
