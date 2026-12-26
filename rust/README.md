# VeyrionOS Rust core (skeleton, v0.3)

Security-critical engines per Ahmed's approved language architecture:
`veyrion-update` (signed A/B delta updates) and `veyrion-installer-core`
(partitioning). No external crates yet; builds offline.

Status 2026-12-26: skeleton compiled and unit-tested with Alpine
rust/cargo 1.100.1 in the build rootfs (cargo test: 2/2 passed);
binaries ship in the v0.3 ISO as /usr/bin/veyrion-update and
/usr/bin/veyrion-installer-core. The shipping installer engine is still
the shell script; updates are not enabled yet. Next: manifest parsing,
SHA-256 chunk store, ed25519 signature verification, slot management.
