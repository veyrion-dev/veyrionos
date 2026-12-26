#!/usr/bin/env python3
"""Calculator — Veyrion Utilities. Original VeyrionOS tool; Arabic/English GTK4 UI.
Logic is importable without GTK so it can be tested headlessly.
"""

import ast, math, operator
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
       ast.Mod: operator.mod, ast.Pow: operator.pow}
FUNCS = {'sqrt': math.sqrt, 'sin': math.sin, 'cos': math.cos, 'tan': math.tan,
         'log': math.log10, 'ln': math.log, 'abs': abs}
CONSTANTS = {'pi': math.pi, 'e': math.e}
def evaluate(expression):
    """Safely evaluate an arithmetic expression without eval()."""
    tree = ast.parse(expression.replace('×','*').replace('÷','/').replace('−','-'), mode='eval')
    def ev(node):
        if isinstance(node, ast.Expression): return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)): return float(node.value)
        if isinstance(node, ast.Name) and node.id in CONSTANTS: return CONSTANTS[node.id]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = ev(node.operand); return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            return OPS[type(node.op)](ev(node.left), ev(node.right))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FUNCS and len(node.args) == 1:
            return float(FUNCS[node.func.id](ev(node.args[0])))
        raise ValueError('Unsupported expression')
    result = ev(tree)
    if not math.isfinite(result): raise ValueError('Result is not finite')
    return result
def format_result(value):
    return str(int(value)) if float(value).is_integer() and abs(value) < 1e15 else ('%.10g' % value)


import os, sys
LANG = 'ar' if os.environ.get('VEYRION_LANG', os.environ.get('LANG','en')).startswith('ar') else 'en'
def tr(en, ar): return ar if LANG == 'ar' else en
CSS = b"""
window { font-family: "Noto Sans Arabic", "DejaVu Sans", sans-serif; }
.glass { background: rgba(28,30,46,0.88); color: #ffffff; }
.glass label { color: #ffffff; }
.glass entry, .glass textview, .glass dropdown, .glass spinbutton {
  border-radius: 12px; padding: 8px; }
.glass button { border-radius: 12px; padding: 8px 12px;
  background: rgba(255,255,255,0.14); color: #ffffff; border: 1px solid rgba(255,255,255,0.25); }
.glass button:hover { background: rgba(255,255,255,0.28); }
.title { font-size: 20px; font-weight: bold; }
.result { font-size: 17px; font-weight: bold; }
.mono { font-family: monospace; }
"""
def run_app(app_id, title_en, title_ar, build_ui, width=520, height=560):
    import gi
    gi.require_version('Gtk', '4.0')
    from gi.repository import Gtk, Gdk
    class App(Gtk.Application):
        def do_activate(self):
            provider = Gtk.CssProvider(); provider.load_from_data(CSS)
            display = Gdk.Display.get_default()
            if display is not None:
                Gtk.StyleContext.add_provider_for_display(display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
            win = Gtk.ApplicationWindow(application=self, title=tr(title_en, title_ar))
            win.set_default_size(width, height)
            if LANG == 'ar':
                win.set_direction(Gtk.TextDirection.RTL)
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
            box.set_margin_top(18); box.set_margin_bottom(18)
            box.set_margin_start(18); box.set_margin_end(18)
            box.add_css_class('glass')
            heading = Gtk.Label(label=tr(title_en, title_ar)); heading.add_css_class('title')
            heading.set_xalign(0 if LANG == 'en' else 1)
            box.append(heading)
            build_ui(Gtk, win, box)
            win.set_child(box); win.present()
    return App(application_id=app_id).run([sys.argv[0]])
def copy_text(text):
    import gi; gi.require_version('Gtk', '4.0')
    from gi.repository import Gdk
    display = Gdk.Display.get_default()
    if display is not None:
        display.get_clipboard().set(text)


def build_ui(Gtk, win, box):
    entry = Gtk.Entry(placeholder_text=tr('Type an expression, e.g. (12+8)*3', 'اكتب عملية، مثال (12+8)*3'))
    result = Gtk.Label(label=''); result.add_css_class('result'); result.set_selectable(True)
    def calculate(*_):
        try: result.set_text('= ' + format_result(evaluate(entry.get_text())))
        except Exception as exc: result.set_text(tr('Error: ', 'خطأ: ') + str(exc))
    entry.connect('activate', calculate)
    box.append(entry)
    grid = Gtk.Grid(column_spacing=8, row_spacing=8)
    keys = ['7','8','9','÷','4','5','6','×','1','2','3','−','0','.','(',')','+','%','^','sqrt(']
    for i, key in enumerate(keys):
        button = Gtk.Button(label=key)
        button.connect('clicked', lambda _b, k=key: entry.set_text(entry.get_text() + ('**' if k == '^' else k)))
        grid.attach(button, i % 4, i // 4, 1, 1)
    box.append(grid)
    row = Gtk.Box(spacing=8)
    clear = Gtk.Button(label=tr('Clear','مسح')); clear.connect('clicked', lambda *_: (entry.set_text(''), result.set_text('')))
    equals = Gtk.Button(label='='); equals.connect('clicked', calculate)
    row.append(clear); row.append(equals); box.append(row); box.append(result)

def main():
    if '--version' in sys.argv:
        print('veyrion-calculator 0.1.0'); return 0
    return run_app('org.veyrion.calculator', 'Calculator', 'آلة حاسبة', build_ui)
if __name__ == '__main__':
    raise SystemExit(main())
