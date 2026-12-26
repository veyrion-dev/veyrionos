# VeyrionOS Secure Boot — key generation, signing, firmware enrollment (v0.5 experiment)

## Hierarchy
`PK` (Platform Key, self-signed, owner of the machine) → signs `KEK` (Key Exchange Key)
→ signs `db` (signature database cert used to sign GRUB + kernel). `dbx` = revocation list.

## Generate keys
- Test (this experiment): `./generate-secureboot-keys.sh test-keys 2048 365 "VeyrionOS TEST"`
- Production: `./generate-secureboot-keys.sh /secure/offline/veyrion-keys 4096 3650 "VeyrionOS"`
  on an offline/trusted machine. **Private keys (`*.key`) never ship in an ISO, repo or
  release.** Ship only `PK.cer KEK.cer db.cer` (DER) for enrollment. Back up keys encrypted;
  losing PK means users must reset firmware keys to rotate.

## Sign release binaries
```sh
sbsign --key db.key --cert db.crt --output grubx64.efi grubx64.unsigned.efi
sbsign --key db.key --cert db.crt --output vmlinuz vmlinuz.unsigned   # kernel needs EFI stub
sbverify --cert db.crt grubx64.efi && sbverify --cert db.crt vmlinuz
```
Note: GRUB must then only load signed kernels/modules (lockdown): a signed GRUB that loads an
unsigned kernel defeats the chain. Shim is the alternative for machines where users won't
enroll custom keys (Microsoft-signed shim + our MOK); custom PK enrollment is for
Veyrion-controlled/enterprise installs.

## Enroll in firmware (per machine, physical presence)
1. Enter UEFI setup → Secure Boot → set mode **Custom** / clear existing keys
   (puts firmware in Setup Mode; some vendors: "Reset to Setup Mode" / "Clear Secure Boot keys").
2. Enroll in order: `db.cer` → `KEK.cer` → `PK.cer` last (enrolling PK exits Setup Mode and
   enables enforcement). Use "Enroll key from file" pointing at the ESP/USB copies of the `.cer` files.
3. Enable Secure Boot, save, reboot. Verify in OS: `mokutil --sb-state` (if present) or
   EFI variable `SecureBoot`=1; unsigned binaries must be refused by firmware.
4. Keep Microsoft KEK/db entries as well if the machine must still boot Windows / signed
   option ROMs (dual-boot): append our db cert instead of replacing the whole db.

## QEMU/OVMF test (this experiment)
`ovmf-boot-test.sh <efi> <OVMF_CODE.fd> <OVMF_VARS.fd> <label>` builds a 64 MiB ESP image with
`EFI/BOOT/BOOTX64.EFI`, copies the VARS template, boots q35+SMM with pflash, serial to log.
Embedded GRUB config prints `VEYRION_SECBOOT_GRUB_OK` on serial then halts — presence of the
line = firmware accepted the signature; absence = refused.
