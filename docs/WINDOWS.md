# Windows Notes

Backed by `NativePrompt/WindowsPrompt.py` (`WinNotify`).

## Dependencies

| Feature | Needs |
|---|---|
| `sendMessage()` | [`windows-toasts`](https://pypi.org/project/windows-toasts/) (`pip install windows-toasts`) |
| `promptConfirm()` | Built-in `ctypes` (`user32.MessageBoxW`) — nothing extra |
| `promptInput()`, `promptMultipleChoice()` | `powershell.exe` on PATH, with `Microsoft.VisualBasic` and `System.Windows.Forms`/`System.Drawing` (all standard on any normal Windows install) |
| `promptFileInput()`, `promptFolderInput()` | Tkinter (bundled with the standard python.org installer) |

`sendMessage()` raises `RuntimeError` immediately (not a crash) if
`windows-toasts` isn't installed, rather than silently doing nothing.

## How it works under the hood

- **`promptConfirm`** calls `MessageBoxW` directly via `ctypes` — a real
  synchronous native Windows dialog, no subprocess involved.
- **`promptInput`** shells out to `powershell.exe` running
  `[Microsoft.VisualBasic.Interaction]::InputBox(...)`.
- **`promptMultipleChoice`** writes a small `.ps1` script to a temp file
  and runs it with `powershell.exe -STA -ExecutionPolicy Bypass -File
  <path>`. The script builds a real WinForms window (label + listbox +
  OK/Cancel) via `System.Windows.Forms`, shows it modally, and prints the
  selected index to stdout. The temp file is always deleted afterward,
  including on failure.
- `-STA` is required specifically because WinForms' `ShowDialog()` throws
  a `COMException` under the MTA apartment that `powershell.exe` uses by
  default.

## Known limitations

- **`promptConfirm` can't relabel its buttons.** `MessageBoxW` only ever
  shows "OK"/"Cancel" — whatever you pass as `confirm_label`/
  `cancel_label` is used for the terminal fallback text, but is silently
  ignored by the actual Windows dialog.
- **`promptInput` can't distinguish "cancelled" from "submitted blank."**
  VB's `InputBox` returns an empty string for both. If the user cancels,
  you'll get back `default_value` — same as if they'd left it blank and
  clicked OK. If your use case needs to tell those apart, don't rely on
  this method's return value alone.
- **`promptMultipleChoice`'s dialog is functional but plain** — a single
  listbox, no icons, no rich layout. It was built to replace an earlier
  version that used a type-a-number `InputBox` (which looked worse and
  couldn't be clicked); if you want a more polished look (icons per
  option, multi-column layout, etc.), that would mean extending the
  embedded WinForms template in `WindowsPrompt.py`.

## ⚠️ Execution policy, Group Policy, and AV — read this before deploying to managed machines

`promptInput` and `promptMultipleChoice` both launch `powershell.exe`
with `-ExecutionPolicy Bypass`. On your own dev machine this "just
works." On a corporate or otherwise locked-down Windows image, it might
not, for reasons outside this package's control:

- **`-ExecutionPolicy Bypass` is a per-invocation flag, not absolute.** A
  Group Policy setting *"Turn on Script Execution" → Disabled* overrides
  it entirely — PowerShell will refuse to run the script no matter what
  flag is passed on the command line.
- **AppLocker / WDAC (Windows Defender Application Control)** can block
  script execution at a layer below execution policy entirely.
- **AV/EDR heuristics.** "Write a `.ps1` to a temp folder, then launch
  PowerShell against it with `-Bypass`" is a pattern security tools watch
  for (it's also how a lot of malware behaves), so on a machine with an
  aggressive endpoint agent, the script or the `powershell.exe` process
  itself can get flagged, quarantined, or killed mid-run.
- **No `powershell.exe` on PATH.** Rare, but some stripped-down or
  security-hardened images remove classic Windows PowerShell in favor of
  `pwsh` (PowerShell 7) only, or restrict it from user PATH.

**What happens when one of these hits:** `_guiMultipleChoice` and
`_guiInput` both raise `RuntimeError` (rather than silently returning
`None`/a default and pretending the user cancelled), which
`base.py`'s fallback logic catches and turns into a terminal prompt
automatically — so the app keeps working, just without the GUI on that
machine. There's a unit test (`test_guimultiplechoice_policy_block_raises_not_silently_cancels`
in `test_native_prompt.py`) that specifically locks in this behavior:
a policy block must not look identical to a user clicking Cancel.

**What this package cannot do:** if IT policy blocks script execution
outright, there is no code-level workaround — that's the point of the
policy. If you expect to run on managed corporate machines as a primary
use case (not just personal devices), it's worth testing on an actual
locked-down image before shipping, not just a dev VM, since dev machines
are almost always more permissive than what's actually deployed.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `RuntimeError: 'powershell' was not found on PATH` | `powershell.exe` missing/restricted — see above |
| Multiple-choice / input silently falls back to terminal on a work laptop but not your personal machine | Group Policy, AppLocker, WDAC, or AV — see "Execution policy" section above |
| `RuntimeError: Cannot send toast notification: the 'windows_toasts' package is not installed` | `pip install windows-toasts` |
| Confirm dialog buttons don't say what you expected | Expected — `MessageBoxW` can't relabel buttons, see Known Limitations |
| `promptInput` returns the default even though you typed something and hit Cancel | Expected — `InputBox` can't distinguish cancel from blank submit, see Known Limitations |
| File/folder picker silently uses terminal fallback | Tkinter missing from your Python install |