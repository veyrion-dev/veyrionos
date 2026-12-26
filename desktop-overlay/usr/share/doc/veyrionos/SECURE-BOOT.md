# Secure Boot signing chain

Chain: PK -> KEK -> db -> shim -> GRUB -> kernel. Each EFI binary is
signed with `sbsign` and verified with `sbverify` before shipping.

## Production keys (Ahmed only)
1. Generate on an offline machine:
   `openssl req -new -x509 -newkey rsa:2048 -keyout PK.key -out PK.crt -days 3650 -nodes -subj "/CN=VeyrionOS PK/"`
   Repeat for KEK and db. Keep private keys offline, never in the repo or ISO.
2. Sign shim/GRUB/kernel with the db key:
   `sbsign --key db.key --cert db.crt --output grubx64.efi grubx64.efi`
3. Enroll PK/KEK/db in firmware setup (or via KeyTool / mokutil for MOK
   when using a Microsoft-signed shim).
4. Verify: `sbverify --cert db.crt grubx64.efi`.

## Development builds
v0.5 ships the signing scripts and a test-key-signed kernel/GRUB
proof (verified with sbverify). Test keys are generated locally,
never shipped in the ISO, and must not be enrolled on production
machines. Until production keys exist, real hardware must boot with
Secure Boot off.
