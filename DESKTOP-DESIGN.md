# VeyrionOS Desktop — Design Direction (approved by Ahmed, 2026-12-26)

Ahmed's decision: the GUI should be **as close to macOS as possible** in look,
layout, and behaviour. This is our own implementation with our own icons,
wallpaper, name, and assets — no Apple logos, artwork, fonts, or trademarks.

## Target experience (v0.2)

- **Top menu bar**: translucent glass, Veyrion mark + active app name and its
  menus on the left; Wi-Fi, battery, control center, Spotlight, clock right.
- **Dock**: bottom-center floating glass dock, magnification on hover,
  running-app indicator dots, separator before trash/minimized windows,
  auto-hide option, bounce on launch.
- **Windows**: rounded corners, traffic-light buttons top-left
  (close/minimize/zoom with symbols on hover), soft shadows, glass sidebars,
  genie-like minimize if the compositor allows, full-screen and split view.
- **Spotlight-like search**: centered glass panel, apps/files/settings,
  keyboard-first (Cmd/Ctrl+Space equivalent).
- **Launchpad-like app grid**, **Mission Control-like window overview**,
  **Control Center-like panel**, notification center from the clock.
- **Finder-like Files app**: sidebar (Recents, Applications, Documents,
  Downloads, Desktop), icon/grid/list views, preview pane.
- **System Settings-like app**: sidebar categories, search on top.
- **Login screen**: blurred wallpaper, round avatar, clock, glass password field.
- **Look**: light + dark mode, accent colors, our own gradient wallpapers,
  Arabic + English UI with correct RTL, Arabic fonts bundled.
- **Motion**: springy, short animations everywhere (dock, windows, search),
  matching Ahmed's iPhone-glass taste.

## Technical route

- Wayland compositor (wlroots-based, stacking — e.g. labwc) for windows.
- Our own shell written by us: menu bar, dock, Spotlight, Launchpad,
  control center (GTK4 + layer-shell or equivalent).
- Mesa/DRM graphics; kernel must ship virtio-gpu/Bochs/QXL/simpledrm,
  evdev, HID/USB input built-in (requested for the v0.1 kernel build).
- Existing open-source graphics libraries (Wayland, Mesa, GTK) are used as
  libraries, like the Linux kernel and BusyBox; the desktop itself is ours.

## Phasing

- v0.1: terminal-only foundation (kernel + BusyBox/musl + our init), bootable ISO.
- v0.2: desktop above with Files, Terminal, Settings, Arabic fonts.
- Later: persistent install, package manager, Wi-Fi, more apps.
