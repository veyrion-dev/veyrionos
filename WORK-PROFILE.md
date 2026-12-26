# VeyrionOS Work profile vs Daily use (2026-12-26)

Same base system; the installer offers profiles instead of separate distros.

## Daily profile priorities
Browser, media, office, photos, battery life, automatic updates,
app store ease, Arabic UI. Lightweight and forgiving.

## Work profile (Ahmed: Flutter/Android developer + TableMargin business)
- Preinstalled: Git + GitHub CLI, VS Code-class editor, Flutter/Dart,
  Android command-line tools, Java, Node, Python, Docker/Podman,
  QEMU/KVM, SSH, powerful terminal, screenshot/screen recording.
- Stability first: LTS update channel, snapshots before updates,
  automatic backups, conservative updates (never break a workday).
- Security stricter: LUKS encryption, firewall, password manager,
  2FA, separate work/personal browser profiles and containers.
- Meetings and clients: camera/mic reliability, external monitor/projector,
  printer/scanner, VPN, file sync.
- On the E6540 (8 GB RAM): zram swap, lightweight desktop, test Android
  apps on the real phone instead of a heavy emulator.
- Trade-off: bigger install, more RAM/disk, stricter prompts; in return
  the machine is ready to work from first boot.

## Office work profile (Ahmed's choice, 2026-12-26)
General office work, not developer-specific:
- LibreOffice with strong Microsoft format compatibility (docx/xlsx/pptx)
  and Arabic fonts/spellcheck; PDF viewer/editor/signing.
- Browser, mail + calendar + contacts, Zoom/Teams/Meet in browser or app.
- Printer/scanner setup that just works (CUPS, driverless printing).
- File sync (Google Drive / OneDrive options), backups automatic.
- Templates: letters, invoices, CVs in Arabic and English.
- Stability and ease for non-technical users: automatic updates with
  rollback, simple settings, remote-help option, accessibility.
- Security: encryption, firewall, password manager, 2FA.

## If "work" meant a company fleet (later, optional)
Central management, policies, SSO, remote wipe, audit logs, long support
lifecycle — a separate management layer, not needed for Ahmed's own use.
