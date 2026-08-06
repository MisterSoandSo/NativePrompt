# NativePrompt

Cross-platform native dialogs and notifications for Python — one API, backed
by the real dialog system on whichever OS you're running on (Windows,
macOS, or Linux), with an automatic terminal fallback when no GUI is
available.

No bundled GUI toolkit for dialogs, no inconsistent look-and-feel: a
confirm prompt on Windows is a real Windows dialog, on macOS it's a real
AppleScript dialog, on Linux it's zenity or kdialog — whatever the desktop
actually provides. File/folder pickers are the one exception and use
Tkinter everywhere, as a deliberate one-dependency-to-test tradeoff instead
of three separate native file-picker implementations.

## Requirements

- Python 3.9+
- **Windows only:** the [`windows-toasts`](https://pypi.org/project/windows-toasts/) package, for `sendMessage()` (toast notifications). Everything else on Windows uses built-in `ctypes` and `powershell`, no extra install needed.
- **Linux only:** `zenity` or `kdialog` on PATH for GUI dialogs, and `notify-send` for `sendMessage()`. Falls back to the terminal automatically if neither is installed.
- **macOS:** no extra dependencies for dialogs/notifications — uses the built-in `osascript`.
- **Tkinter, on Linux and macOS** — required for `promptFileInput()` / `promptFolderInput()` specifically (nothing else in this package needs it). **This is the dependency most likely to bite you**, because unlike everything else in this table, it is *not* something `pip install` can fix — see the callout below.

> ⚠️ **Without Tkinter, your file/folder pickers silently downgrade to a
> terminal prompt** on Linux and macOS — no error, no warning, it just
> quietly behaves like a headless/VPS session even on a machine with a
> full desktop. This is the single most common surprise people run into
> with this package, so check it explicitly before you assume the GUI
> pickers are working:
> ```bash
> python3 -c "import tkinter"   # no output = you're fine, ImportError = you're not
> ```

### Why can't I just `pip install tkinter`?

Tkinter isn't a normal PyPI package — it's a thin Python wrapper around
the Tcl/Tk C libraries, and that binding has to be compiled into the
Python interpreter itself at build time. There's nothing on PyPI to fetch;
`pip install tkinter` will just fail with "no matching distribution
found." Whether you have it depends entirely on how Python itself was
built/installed on your machine:

- **Windows / macOS (python.org installer):** bundled by default, nothing to do.
- **macOS (Homebrew):** *not* bundled — see the macOS install command below.
- **Linux (any distro's system Python):** *almost never* bundled — it's a
  separate OS package you install with your system package manager, not pip.

See the OS-specific docs for exact install commands and known quirks:

- [docs/LINUX.md](docs/LINUX.md)
- [docs/MACOS.md](docs/MACOS.md)
- [docs/WINDOWS.md](docs/WINDOWS.md)

## Install

```bash
pip install windows-toasts   # Windows only, for sendMessage()
```

Then drop the `NativePrompt/` package into your project (or install it as
a local package once it's packaged with a `pyproject.toml` — not set up
yet in this repo).

## Quickstart

```python
from NativePrompt import NativePrompt

notifier = NativePrompt("Update Available", "A new version is ready to install.")

# Passive toast/banner notification
notifier.sendMessage()

# Yes/No confirmation
if notifier.promptConfirm(confirm_label="Install", cancel_label="Later"):
    print("Installing...")

# Free-text input
name = notifier.promptInput(default_value="Anonymous")

# Pick one of several options
choice = notifier.promptMultipleChoice(["Stable", "Beta", "Nightly"])
if choice is not None:
    print(f"You picked: {['Stable', 'Beta', 'Nightly'][choice]}")

# File / folder pickers
path = notifier.promptFileInput()      # None if cancelled
folder = notifier.promptFolderInput()  # None if cancelled
```

`NativePrompt` is resolved lazily based on `sys.platform` the first time
you access it — it's `WinNotify`, `MacNotify`, or `UnixNotify` under the
hood, but you never need to import those directly.

## API Reference

All methods live on the object returned by `NativePrompt(title, msg)`.

| Method | Returns | Notes |
|---|---|---|
| `sendMessage()` | `None` | Passive toast/banner. Raises `RuntimeError` if the required OS notifier isn't available (e.g. `windows-toasts` not installed, `notify-send` missing). |
| `promptConfirm(confirm_label="Yes", cancel_label="No")` | `bool` | Yes/No style dialog. **Windows note:** the native `MessageBoxW` can't relabel its buttons — they'll always read "OK"/"Cancel" regardless of the labels you pass. Mac and Linux honor custom labels. |
| `promptInput(default_value="")` | `str` | Free-text input. Returns `default_value` if the user submits blank / cancels (on Windows, `InputBox` can't distinguish an empty submission from a cancel — see [docs/WINDOWS.md](docs/WINDOWS.md)). |
| `promptMultipleChoice(options: List[str])` | `int \| None` | Index into `options`, or `None` if cancelled. |
| `promptFileInput()` | `str \| None` | Path to an existing file, or `None` if cancelled. Uses Tkinter's file picker on all platforms. |
| `promptFolderInput()` | `str \| None` | Path to an existing directory, or `None` if cancelled. Same Tkinter picker as above. |

**Every GUI-backed method falls back to a terminal prompt automatically**
if:
- No display/GUI is detected (`is_gui_available()` returns `False` — e.g. headless server, SSH session without X11 forwarding), or
- The GUI backend call raises for any reason (missing binary, blocked by policy, killed by AV, etc.)

The fallback isn't a degraded experience so much as a different one: same
questions, same return values, just typed instead of clicked. Nothing in
your calling code needs to change.

## Architecture

- **`base.py`** defines `Notify`, an `ABC` with one abstract "outward"
  method (`sendMessage`) and three abstract "GUI backend" methods
  (`_guiConfirm`, `_guiInput`, `_guiMultipleChoice`) that every platform
  subclass must implement. The public `promptConfirm` / `promptInput` /
  `promptMultipleChoice` methods call into those, catch any failure, log
  it, and fall back to a terminal prompt.
- **`LinuxPrompt.py` / `MacPrompt.py` / `WindowsPrompt.py`** each implement
  the platform-specific GUI backend (zenity/kdialog, AppleScript,
  PowerShell/WinForms respectively) plus `sendMessage`.
- **`__init__.py`** lazily resolves the `NativePrompt` name to the right
  platform class on first access, based on `sys.platform`, and caches the
  result.

## Known Limitations

- File/folder pickers use Tkinter on every platform (a deliberate
  tradeoff — see the OS docs). On Linux and macOS this is *not* installed
  by default in most setups (see the Requirements section above) — if
  missing, it silently falls back to the terminal path instead of
  erroring, which can look like "the GUI isn't working" when really it's
  just this one dependency missing. Worth verifying with
  `python3 -c "import tkinter"` before you assume file/folder pickers are
  GUI-backed on a given machine.
- Windows confirm dialogs can't show custom button labels (native
  `MessageBoxW` limitation).
- None of the platform backends have been visually verified on a real
  Windows or macOS machine as of this writing — the logic is fully unit
  tested, but layout/rendering should get a manual look before shipping.