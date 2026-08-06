import ctypes
import os
import subprocess
import tempfile
from typing import List, Optional

from .base import Notify


def _escape_powershell_single_quoted(text: str) -> str:
    """Escapes a string for embedding in a PowerShell single-quoted literal."""
    return text.replace("'", "''")


# WinForms listbox dialog template. Populated with the title/message/options
# and run as a standalone .ps1 (not `-Command`) so we don't have to fight
# PowerShell's command-line quoting rules for anything nested this deep.
# Must run with -STA: WinForms' ShowDialog throws a COMException on the
# default MTA apartment that `powershell.exe` otherwise uses.
_LISTBOX_DIALOG_TEMPLATE = """
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$options = @({options_literal})

$form = New-Object System.Windows.Forms.Form
$form.Text = '{title}'
$form.StartPosition = 'CenterScreen'
$form.FormBorderStyle = 'FixedDialog'
$form.MaximizeBox = $false
$form.MinimizeBox = $false
$form.Topmost = $true
$form.ClientSize = New-Object System.Drawing.Size(340, 260)

$label = New-Object System.Windows.Forms.Label
$label.Text = '{msg}'
$label.AutoSize = $false
$label.Location = New-Object System.Drawing.Point(12, 10)
$label.Size = New-Object System.Drawing.Size(316, 40)
$form.Controls.Add($label)

$listBox = New-Object System.Windows.Forms.ListBox
$listBox.Location = New-Object System.Drawing.Point(12, 55)
$listBox.Size = New-Object System.Drawing.Size(316, 150)
$listBox.Font = New-Object System.Drawing.Font('Segoe UI', 10)
foreach ($opt in $options) {{ [void]$listBox.Items.Add($opt) }}
if ($listBox.Items.Count -gt 0) {{ $listBox.SelectedIndex = 0 }}
$form.Controls.Add($listBox)

$okButton = New-Object System.Windows.Forms.Button
$okButton.Text = 'OK'
$okButton.Size = New-Object System.Drawing.Size(90, 28)
$okButton.Location = New-Object System.Drawing.Point(148, 215)
$okButton.DialogResult = [System.Windows.Forms.DialogResult]::OK
$form.Controls.Add($okButton)
$form.AcceptButton = $okButton

$cancelButton = New-Object System.Windows.Forms.Button
$cancelButton.Text = 'Cancel'
$cancelButton.Size = New-Object System.Drawing.Size(90, 28)
$cancelButton.Location = New-Object System.Drawing.Point(244, 215)
$cancelButton.DialogResult = [System.Windows.Forms.DialogResult]::Cancel
$form.Controls.Add($cancelButton)
$form.CancelButton = $cancelButton

$listBox.Add_DoubleClick({{
    $form.DialogResult = [System.Windows.Forms.DialogResult]::OK
    $form.Close()
}})

$result = $form.ShowDialog()
if ($result -eq [System.Windows.Forms.DialogResult]::OK -and $listBox.SelectedIndex -ge 0) {{
    Write-Output $listBox.SelectedIndex
    exit 0
}} else {{
    exit 1
}}
"""


class WinNotify(Notify):

    def __init__(self, title: str, msg: str):
        super().__init__(title=title, msg=msg)

    def sendMessage(self) -> None:
        try:
            from windows_toasts import Toast, WindowsToaster
        except ImportError as exc:
            raise RuntimeError(
                "Cannot send toast notification: the 'windows_toasts' package "
                "is not installed. Install it with `pip install windows-toasts`."
            ) from exc

        toaster = WindowsToaster(self.title)
        new_toast = Toast()
        new_toast.text_fields = [self.title, self.msg]
        toaster.show_toast(new_toast)

    def _guiConfirm(self, confirm_label: str, cancel_label: str) -> bool:
        # Synchronous native Windows OK/Cancel dialog (MB_OKCANCEL = 0x01)
        # IDOK = 1, IDCANCEL = 2
        # NOTE: MessageBoxW only ever shows "OK"/"Cancel" - it can't relabel
        # the buttons, so confirm_label/cancel_label are not rendered here.
        response = ctypes.windll.user32.MessageBoxW(
            0, self.msg, self.title, 0x01 | 0x20
        )  # 0x20 = Question icon
        return response == 1

    def _guiInput(self, default_value: str) -> str:
        title = _escape_powershell_single_quoted(self.title)
        msg = _escape_powershell_single_quoted(self.msg)
        default = _escape_powershell_single_quoted(default_value)
        script = (
            "Add-Type -AssemblyName Microsoft.VisualBasic; "
            f"[Microsoft.VisualBasic.Interaction]::InputBox('{msg}', '{title}', '{default}')"
        )
        try:
            result = subprocess.run(
                ["powershell", "-NoProfile", "-Command", script],
                capture_output=True,
                text=True,
            )
        except FileNotFoundError as exc:
            raise RuntimeError("'powershell' was not found on PATH.") from exc

        if result.returncode != 0:
            raise RuntimeError(
                f"Failed to display input dialog: {result.stderr.strip()}"
            )
        # InputBox returns an empty string on both "Cancel" and "OK with nothing typed" -
        # callers can't tell those apart, so fall back to the default rather than
        # returning an empty result.
        output = result.stdout.strip()
        return output if output else default_value

    def _guiMultipleChoice(self, options: List[str]) -> Optional[int]:
        if not options:
            return None

        title = _escape_powershell_single_quoted(self.title)
        msg = _escape_powershell_single_quoted(self.msg)
        options_literal = ",".join(
            f"'{_escape_powershell_single_quoted(o)}'" for o in options
        )
        script_text = _LISTBOX_DIALOG_TEMPLATE.format(
            title=title, msg=msg, options_literal=options_literal
        )

        # Written to a real .ps1 file and run with -File rather than -Command,
        # so we don't have to fight PowerShell's command-line quoting on a
        # multi-line script. -STA is required for WinForms' ShowDialog.
        fd, script_path = tempfile.mkstemp(suffix=".ps1")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(script_text)

            try:
                result = subprocess.run(
                    [
                        "powershell",
                        "-NoProfile",
                        "-STA",
                        "-ExecutionPolicy",
                        "Bypass",
                        "-File",
                        script_path,
                    ],
                    capture_output=True,
                    text=True,
                )
            except FileNotFoundError as exc:
                # powershell.exe isn't on PATH at all (stripped-down image, etc).
                raise RuntimeError(
                    "'powershell' was not found on PATH."
                ) from exc
        finally:
            os.remove(script_path)

        # Our script only ever exits 0 (OK) or 1 (Cancel/closed) *cleanly*,
        # with nothing written to stderr in either case. A non-zero exit
        # WITH stderr output means something actually went wrong before the
        # dialog logic ran - most commonly a Group Policy / AppLocker /
        # WDAC restriction blocking script execution outright (which can
        # override -ExecutionPolicy Bypass), or AV/EDR killing the process.
        # Treating that the same as "user clicked Cancel" would silently
        # hide a real failure and skip the terminal fallback in base.py, so
        # raise instead and let that fallback handle it.
        if result.returncode != 0:
            if result.stderr.strip():
                raise RuntimeError(
                    f"GUI multiple-choice dialog failed to run: {result.stderr.strip()}"
                )
            return None  # clean cancel: user closed the dialog or clicked Cancel

        output = result.stdout.strip()
        if not output.isdigit():
            return None
        choice = int(output)
        return choice if 0 <= choice < len(options) else None