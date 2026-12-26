#!/usr/bin/env python3
"""vpkg — VeyrionOS switchable package sources.

Backends: veyrion (apk), flatpak (Flathub user), nix (nix profile),
debian (Distrobox/podman apt container), android (Waydroid).
Installed apps are recorded with a source badge in
~/.config/veyrion/installed.json; installing a second copy of the same
app from another source warns first. Incremental size = catalog size
minus parts already present (shared runtime/library estimate)."""
import json, os, subprocess, sys, shutil

HOME = os.path.expanduser('~')
REG = os.path.join(HOME, '.config/veyrion/installed.json')
CATALOG = os.environ.get('VEYRION_CATALOG', '/usr/share/veyrionos/store/catalog.json')
SOURCES = ('veyrion', 'flatpak', 'nix', 'debian', 'android')

def load_reg():
    try: return json.load(open(REG))
    except Exception: return {}
def save_reg(reg):
    os.makedirs(os.path.dirname(REG), exist_ok=True)
    json.dump(reg, open(REG, 'w'), ensure_ascii=False, indent=1)
def catalog():
    try: return json.load(open(CATALOG))
    except Exception: return []
def run(cmd, check=False):
    print('+', ' '.join(cmd), flush=True)
    return subprocess.run(cmd).returncode
def out(cmd, timeout=30):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return (r.stdout + r.stderr).strip()
    except Exception as e:
        return str(e)

def app_by_id(aid):
    for a in catalog():
        if a['id'] == aid or a['package'] == aid:
            return a
    return None

def already_present_mb(app):
    """Estimate bytes already on disk that this install would reuse."""
    src = app['source']
    if src == 'veyrion':
        # apk: if package already installed, incremental is 0
        if not shutil.which('apk'):
            return 0
        r = subprocess.run(['apk', 'info', '-e', app['package']],
                           capture_output=True)
        return app['size_mb'] if r.returncode == 0 else 0
    if src == 'flatpak':
        lst = out(['flatpak', 'list', '--user', '--app'], 20)
        if app['package'] in lst:
            return app['size_mb']
        # shared GNOME runtime already present saves most of a small app
        rt = out(['flatpak', 'list', '--user', '--runtime'], 20)
        return round(app['size_mb'] * 0.6) if 'org.gnome.Platform' in rt else 0
    if src == 'nix':
        return 0
    if src == 'debian':
        return 0
    return 0

def incremental_mb(app):
    return max(0, app['size_mb'] - already_present_mb(app))

def duplicate_warning(app, reg):
    for aid, info in reg.items():
        if aid == app['id'] and info.get('source') != app['source']:
            return (f"WARNING: {app['name']} is already installed from "
                    f"'{info.get('source')}'. Installing a second copy from "
                    f"'{app['source']}' duplicates libraries on disk.")
    return None

def snapshot():
    import time
    stamp = time.strftime('%Y%m%d-%H%M%S')
    dest = os.path.join(HOME, 'Snapshots', f'pre-update-{stamp}')
    os.makedirs(dest, exist_ok=True)
    subprocess.run(['rsync', '-a', os.path.join(HOME, 'Documents') + '/',
                    os.path.join(dest, 'Documents')], capture_output=True)
    print(f'vpkg: pre-update snapshot at {dest}')

def ensure_flatpak():
    if 'flathub' not in out(['flatpak', 'remote-list', '--user'], 20):
        return run(['flatpak', 'remote-add', '--user', '--if-not-exists',
                    'flathub', 'https://dl.flathub.org/repo/flathub.flatpakrepo'])
    return 0

def ensure_debian():
    lst = out(['distrobox', 'list'], 30) if shutil.which('distrobox') else ''
    if 'veyrion-debian' not in lst:
        return run(['distrobox', 'create', '--name', 'veyrion-debian',
                    '--image', 'docker.io/library/debian:bookworm-slim', '-Y'])
    return 0

def install(pkgs, src, force=False):
    reg = load_reg(); rc = 0
    for p in pkgs:
        app = app_by_id(p) or {'id': p, 'name': p, 'package': p,
                               'source': src, 'size_mb': 0}
        if src != app['source'] and app_by_id(p):
            app = dict(app, source=src)
        warn = duplicate_warning(app, reg)
        if warn:
            print(warn)
            if not force and sys.stdin.isatty():
                if input('Install anyway? [y/N] ').strip().lower() != 'y':
                    print('vpkg: cancelled'); continue
        print(f"vpkg: {app['name']} from {src}: incremental download "
              f"~{incremental_mb(app)} MB (full {app['size_mb']} MB)")
        if src in ('veyrion', 'apk'):
            rc = run(['apk', 'add', app['package']])
        elif src == 'flatpak':
            ensure_flatpak()
            rc = run(['flatpak', 'install', '--user', '-y', 'flathub',
                      app['package']])
        elif src == 'nix':
            rc = run(['nix', 'profile', 'install',
                      f"nixpkgs#{app['package']}"])
        elif src == 'debian':
            ensure_debian()
            rc = run(['distrobox', 'enter', 'veyrion-debian', '--',
                      'sh', '-c',
                      f"sudo apt-get update && sudo apt-get install -y {app['package']}"])
            if rc == 0:
                run(['distrobox', 'export', '--app', app['package']])
        elif src == 'android':
            rc = run(['waydroid', 'app', 'install', app['package']])
        else:
            print(f"vpkg: unknown source '{src}'", file=sys.stderr); return 2
        if rc == 0:
            reg[app['id']] = {'source': src, 'package': app['package'],
                              'badge': src}
            save_reg(reg)
            print(f"vpkg: installed {app['name']} [{src}]")
    return rc

def remove(pkgs, src):
    reg = load_reg(); rc = 0
    for p in pkgs:
        app = app_by_id(p) or {'id': p, 'package': p}
        if src in ('veyrion', 'apk'):
            rc = run(['apk', 'del', app['package']])
        elif src == 'flatpak':
            rc = run(['flatpak', 'uninstall', '--user', '-y', app['package']])
        elif src == 'nix':
            rc = run(['nix', 'profile', 'remove', app['package']])
        elif src == 'debian':
            rc = run(['distrobox', 'enter', 'veyrion-debian', '--',
                      'sh', '-c', f"sudo apt-get remove -y {app['package']}"])
        elif src == 'android':
            rc = run(['waydroid', 'app', 'remove', app['package']])
        reg.pop(app['id'], None); save_reg(reg)
    return rc

def main(argv):
    if not argv:
        print(__doc__); return 0
    cmd, args = argv[0], argv[1:]
    src = 'veyrion'; force = '--force' in args
    pkgs = []
    for a in args:
        if a.startswith('--from='): src = a.split('=', 1)[1]
        elif a != '--force': pkgs.append(a)
    if cmd == 'search':
        q = pkgs[0].lower() if pkgs else ''
        for a in catalog():
            if q in a['name'].lower() or q in a['id']:
                print(f"{a['id']} [{a['source']}] {a['name']} — {a['desc']} "
                      f"(~{incremental_mb(a)} MB incremental)")
        if src == 'veyrion' and q:
            print(out(['apk', 'search', q], 20))
        return 0
    if cmd == 'featured':
        for a in catalog():
            print(f"{a['id']} [{a['source']}] {a['name']} ★{a['rating']}")
        return 0
    if cmd == 'install': return install(pkgs, src, force)
    if cmd == 'remove': return remove(pkgs, src)
    if cmd == 'update':
        snapshot()
        rc = run(['apk', 'update']); rc |= run(['apk', 'upgrade'])
        if shutil.which('flatpak'):
            run(['flatpak', 'update', '--user', '-y'])
        return rc
    if cmd == 'updates':
        print('apk upgradable:'); print(out(['apk', 'version', '-l', '<'], 30) or 'none')
        if shutil.which('flatpak'):
            print('flatpak updates:')
            print(out(['flatpak', 'remote-ls', '--user', '--updates'], 30) or 'none')
        return 0
    if cmd == 'list':
        reg = load_reg()
        for aid, info in sorted(reg.items()):
            print(f"{aid} [{info.get('badge', info.get('source'))}]")
        print('-- flatpak --'); print(out(['flatpak', 'list', '--user'], 20))
        return 0
    if cmd == 'sources':
        print('veyrion (apk)  flatpak (Flathub user)  nix (nix profile)  '
              'debian (Distrobox apt)  android (Waydroid)')
        return 0
    if cmd == 'info' and pkgs:
        a = app_by_id(pkgs[0])
        if not a: print('not in catalog'); return 1
        print(json.dumps(a, ensure_ascii=False, indent=1))
        print(f"incremental_mb: {incremental_mb(a)}")
        w = duplicate_warning(a, load_reg())
        if w: print(w)
        return 0
    print('usage: vpkg search|featured|install|remove|update|updates|list|sources|info '
          '[--from=SOURCE] [--force] [packages]')
    return 2

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
