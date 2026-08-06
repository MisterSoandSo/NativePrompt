# macOS Notes

Backed by `NativePrompt/MacPrompt.py` (`MacNotify`).

## Dependencies

None beyond what ships with macOS. All GUI methods shell out to the
built-in `osascript` (AppleScript), and `promptFileInput()` /
`promptFolderInput()` use Tkinter, which ships with the standard
python.org installer. If you installed Python via Homebrew instead, make
sure Tkinter is present:

```bash
python3 -c "import tkinter"   # should not raise
```

If it raises, `brew install python-tk` (matching your Python version).

## GUI detection

`is_gui_available()` returns `True` unless you're connected over SSH
(`SSH_CONNECTION` set) *and* there's no `DISPLAY` set (i.e. no X11
forwarding). In practice: local Terminal.app / iTerm sessions and GUI app
launches always report GUI-available; a plain `ssh user@mac` session
without `-X` will correctly fall back to terminal prompts.

## Permissions (Automation / TCC)

The first time your script (or the app that embeds it — Terminal.app,
iTerm, a py2app-bundled binary, etc.) runs an AppleScript `display dialog`
or `display notification`, macOS may prompt for **Automation** permission
under System Settings → Privacy & Security. This is normal, one-time
behavior — not something this package can pre-approve or bypass. If a
prompt seems to hang or silently fail on first run in a new terminal app,
check **System Settings → Privacy & Security → Automation** for a pending
or denied entry for that app.

Notifications (`sendMessage`) may separately require **Notifications**
permission for whichever app is launching `osascript` (again, Terminal/
iTerm/etc., not "NativePrompt" itself — macOS attributes the notification
to the parent process).

## AppleScript quoting

Titles and messages are automatically escaped before being embedded in
the generated AppleScript (`"` and `\` are escaped), so text containing
quotes won't break the dialog. You don't need to pre-sanitize input.

## Known limitations

- **`promptConfirm`** always shows exactly two buttons — whatever you pass
  as `confirm_label`/`cancel_label` — via AppleScript's `display dialog
  ... buttons {...}`. There's no support for a three-button
  confirm/cancel/other layout.
- **`promptInput`** uses `display dialog ... default answer` — this
  renders a single-line text field only, no multi-line input.
- **`sendMessage`** uses `display notification`, which is a passive,
  auto-dismissing banner — it cannot be made persistent or require
  interaction; if you need a blocking notice, use `promptConfirm` instead.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Dialog never appears, script seems to hang | Check for a pending Automation permission prompt (may be behind other windows) |
| `RuntimeError: User cancelled the input dialog` when you didn't cancel | AppleScript treats a dismissed/timed-out dialog the same as Cancel — check nothing else is stealing window focus |
| File/folder picker silently uses terminal fallback | Tkinter missing — see Dependencies above |
| Notification doesn't appear but no error raised | Check Notification permissions for the parent app (Terminal/iTerm/etc.) in System Settings |