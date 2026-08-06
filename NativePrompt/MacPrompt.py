import subprocess
from typing import List, Optional

from .base import Notify


def _escape_applescript(text: str) -> str:
    """Escapes double quotes and backslashes so untrusted text can't break
    out of an AppleScript string literal."""
    return text.replace("\\", "\\\\").replace('"', '\\"')


class MacNotify(Notify):

    def sendMessage(self) -> None:
        title = _escape_applescript(self.title)
        msg = _escape_applescript(self.msg)
        applescript = f'display notification "{msg}" with title "{title}"'
        subprocess.run(["osascript", "-e", applescript], check=True)

    def _guiConfirm(self, confirm_label: str, cancel_label: str) -> bool:
        title = _escape_applescript(self.title)
        msg = _escape_applescript(self.msg)
        confirm = _escape_applescript(confirm_label)
        cancel = _escape_applescript(cancel_label)
        applescript = (
            f'display dialog "{msg}" with title "{title}" '
            f'buttons {{"{cancel}", "{confirm}"}} default button "{confirm}"'
        )
        try:
            result = subprocess.run(
                ["osascript", "-e", applescript],
                capture_output=True,
                text=True,
                check=True,
            )
            return f"button returned:{confirm_label}" in result.stdout
        except subprocess.CalledProcessError:
            # User clicked Cancel or closed the dialog
            return False

    def _guiInput(self, default_value: str) -> str:
        title = _escape_applescript(self.title)
        msg = _escape_applescript(self.msg)
        default = _escape_applescript(default_value)
        applescript = (
            f'display dialog "{msg}" with title "{title}" default answer "{default}"'
        )
        try:
            result = subprocess.run(
                ["osascript", "-e", applescript],
                capture_output=True,
                text=True,
                check=True,
            )
            # stdout looks like: "button returned:OK, text returned:Hello"
            marker = "text returned:"
            idx = result.stdout.find(marker)
            if idx == -1:
                return default_value
            return result.stdout[idx + len(marker):].strip()
        except subprocess.CalledProcessError:
            raise RuntimeError("User cancelled the input dialog.")

    def _guiMultipleChoice(self, options: List[str]) -> Optional[int]:
        title = _escape_applescript(self.title)
        msg = _escape_applescript(self.msg)
        escaped_options = ", ".join(f'"{_escape_applescript(o)}"' for o in options)
        applescript = (
            f'choose from list {{{escaped_options}}} '
            f'with title "{title}" with prompt "{msg}"'
        )
        result = subprocess.run(
            ["osascript", "-e", applescript],
            capture_output=True,
            text=True,
        )
        selected = result.stdout.strip()
        if not selected or selected == "false":
            return None
        return options.index(selected) if selected in options else None