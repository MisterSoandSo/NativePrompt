# Linux Notes

Backed by `NativePrompt/LinuxPrompt.py` (`UnixNotify`).

## Dependencies

| Feature | Needs |
|---|---|
| `sendMessage()` | `notify-send` (from `libnotify-bin` / `libnotify`) |
| `promptConfirm()`, `promptInput()`, `promptMultipleChoice()` | `zenity` **or** `kdialog` |
| `promptFileInput()`, `promptFolderInput()` | `python3-tk` (Tkinter) |

None of these are Python packages — they're system binaries expected to
already be on `PATH`. If they're missing, GUI methods raise `RuntimeError`
(caught by `base.py`, which falls back to a terminal prompt) rather than
crashing your program.

### Installing them

```bash
# Debian / Ubuntu
sudo apt install zenity libnotify-bin python3-tk
# or, for KDE desktops:
sudo apt install kdialog libnotify-bin python3-tk

# Fedora
sudo dnf install zenity libnotify python3-tkinter
# or:
sudo dnf install kdialog libnotify python3-tkinter

# Arch
sudo pacman -S zenity libnotify tk
# or:
sudo pacman -S kdialog libnotify tk
```

You only need **one** of zenity/kdialog, not both. If both happen to be
installed, `zenity` is tried first (see "Backend selection" below).

## GUI detection

`is_gui_available()` checks for `DISPLAY` (X11) or `WAYLAND_DISPLAY`
(Wayland) in the environment. If neither is set — a headless server, a
cron job, an SSH session without `-X`/`-Y` forwarding — every prompt goes
straight to the terminal fallback, no GUI attempt is made at all.

If you *are* on a graphical desktop but prompts are still going to the
terminal, check:

```bash
echo $DISPLAY          # should be non-empty on X11, e.g. :0
echo $WAYLAND_DISPLAY   # should be non-empty on Wayland, e.g. wayland-0
```

If both are empty even though you're logged into a desktop session, the
environment variable likely isn't being inherited into whatever process
tree your script is running in (common with some service managers, tmux
sessions started before the desktop, etc.) — that's an environment
problem outside this package's control.

## Backend selection: zenity vs kdialog

Every GUI method checks for `zenity` first, then falls back to `kdialog`
if zenity isn't found, and raises `RuntimeError` if neither is present.
There's no way to force kdialog when both are installed — if you're on
KDE and have zenity installed too (common, since many apps depend on it),
you'll get zenity's GTK-styled dialogs, not KDE-native ones. This is a
current limitation, not a bug: there's no config option for this yet.

## Known limitations

- **Confirm dialogs:** zenity supports custom button labels
  (`--ok-label`/`--cancel-label`); kdialog's `--yesno` does not — it's
  always "Yes"/"No" regardless of what you pass as `confirm_label`/
  `cancel_label`.
- **`sendMessage()`** raises immediately if `notify-send` isn't installed,
  it does not fall back to a terminal print — a passive notification with
  no GUI available doesn't have a sensible terminal equivalent.
- **Minimal/headless installs:** Docker containers and minimal server
  images typically have none of zenity/kdialog/notify-send/python3-tk
  installed by default. Every GUI-backed method will cleanly fall back to
  terminal prompts (except `sendMessage`, see above) — this is the
  expected, supported behavior in that environment, not something to
  "fix" by force-installing GUI deps on a headless box.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Everything goes to terminal even in a desktop session | `DISPLAY`/`WAYLAND_DISPLAY` not set in this process's environment — see "GUI detection" above |
| `RuntimeError: Neither 'zenity' nor 'kdialog' was found in PATH` | Install one, see commands above |
| File/folder picker silently uses terminal fallback | `python3-tk` not installed — check with `python3 -c "import tkinter"` |
| Dialog appears but with the wrong desktop styling (GTK dialog on KDE, etc.) | Expected — see "Backend selection" above |