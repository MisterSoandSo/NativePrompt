import shutil
import subprocess
from typing import List, Optional

from .base import Notify


class UnixNotify(Notify):

    def sendMessage(self) -> None:
        if not shutil.which("notify-send"):
            raise RuntimeError(
                "Cannot send notification: 'notify-send' not found in PATH."
            )
        subprocess.run(["notify-send", self.title, self.msg], check=True)

    def _guiConfirm(self, confirm_label: str, cancel_label: str) -> bool:
        # 1. Try Zenity first (GNOME/GTK)
        if shutil.which("zenity"):
            result = subprocess.run(
                [
                    "zenity",
                    "--question",
                    f"--title={self.title}",
                    f"--text={self.msg}",
                    f"--ok-label={confirm_label}",
                    f"--cancel-label={cancel_label}",
                ]
            )
            return result.returncode == 0

        # 2. Try kdialog second (KDE)
        if shutil.which("kdialog"):
            result = subprocess.run(
                ["kdialog", "--title", self.title, "--yesno", self.msg]
            )
            return result.returncode == 0

        # 3. Only fail if NEITHER is installed
        raise RuntimeError(
            "Cannot display prompt: Neither 'zenity' nor 'kdialog' was found in PATH. "
            "Please install one using your package manager (e.g. `sudo apt install zenity` or `kdialog`)."
        )

    def _guiInput(self, default_value: str) -> str:
        if shutil.which("zenity"):
            result = subprocess.run(
                [
                    "zenity",
                    "--entry",
                    f"--title={self.title}",
                    f"--text={self.msg}",
                    f"--entry-text={default_value}",
                ],
                capture_output=True,
                text=True,
            )
            if result.returncode != 0:
                raise RuntimeError("User cancelled the input dialog.")
            return result.stdout.strip()

        if shutil.which("kdialog"):
            result = subprocess.run(
                ["kdialog", "--title", self.title, "--inputbox", self.msg, default_value],
                capture_output=True,
                text=True,
            )
            if result.returncode != 0:
                raise RuntimeError("User cancelled the input dialog.")
            return result.stdout.strip()

        raise RuntimeError(
            "Cannot display input prompt: Neither 'zenity' nor 'kdialog' was found in PATH."
        )

    def _guiMultipleChoice(self, options: List[str]) -> Optional[int]:
        if shutil.which("zenity"):
            result = subprocess.run(
                [
                    "zenity",
                    "--list",
                    f"--title={self.title}",
                    f"--text={self.msg}",
                    "--column=Options",
                    *options,
                ],
                capture_output=True,
                text=True,
            )
            if result.returncode != 0 or not result.stdout.strip():
                return None
            selected = result.stdout.strip()
            return options.index(selected) if selected in options else None

        if shutil.which("kdialog"):
            # kdialog --menu expects alternating "tag text" pairs; use the index as tag.
            menu_args = []
            for idx, option in enumerate(options):
                menu_args.extend([str(idx), option])
            result = subprocess.run(
                ["kdialog", "--title", self.title, "--menu", self.msg, *menu_args],
                capture_output=True,
                text=True,
            )
            if result.returncode != 0 or not result.stdout.strip():
                return None
            try:
                return int(result.stdout.strip())
            except ValueError:
                return None

        raise RuntimeError(
            "Cannot display choice prompt: Neither 'zenity' nor 'kdialog' was found in PATH."
        )