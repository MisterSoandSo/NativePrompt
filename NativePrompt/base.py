import logging
import os
import sys
from abc import ABC, abstractmethod
from typing import List, Optional

logger = logging.getLogger(__name__)


def is_gui_available() -> bool:
    """Checks whether a graphical environment is present to render dialogs."""
    if sys.platform == "win32":
        return True
    elif sys.platform == "darwin":
        return "SSH_CONNECTION" not in os.environ or "DISPLAY" in os.environ
    elif sys.platform.startswith("linux"):
        return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
    return False


class Notify(ABC):

    def __init__(self, title: str, msg: str):
        self.title = title
        self.msg = msg

    @abstractmethod
    def sendMessage(self) -> None:
        """Sends a passive notification banner/toast."""
        pass

    @abstractmethod
    def _guiConfirm(self, confirm_label: str, cancel_label: str) -> bool:
        """Internal GUI implementation for confirm prompts."""
        pass

    @abstractmethod
    def _guiInput(self, default_value: str) -> str:
        """Internal GUI implementation for text input prompts."""
        pass

    @abstractmethod
    def _guiMultipleChoice(self, options: List[str]) -> Optional[int]:
        """Internal GUI implementation for multiple choice prompts."""
        pass

    # --- Public API Methods (With Automatic Terminal Fallbacks) ---

    def promptConfirm(
        self, confirm_label: str = "Yes", cancel_label: str = "No"
    ) -> bool:
        """Prompts for confirmation (Yes/No).

        Falls back to CLI if GUI is unavailable or fails.
        """
        if is_gui_available():
            try:
                return self._guiConfirm(confirm_label, cancel_label)
            except Exception:
                # Log instead of silently swallowing - a missing/broken
                # GUI implementation should be visible, not indistinguishable
                # from "user has no display".
                logger.exception(
                    "GUI confirm failed for %r; falling back to terminal", self.title
                )

        # Terminal Fallback
        print(f"\n[{self.title}] {self.msg}")
        prompt_text = f"({confirm_label}/{cancel_label}): "
        confirm_lower = confirm_label.strip().lower()
        cancel_lower = cancel_label.strip().lower()
        # Only allow first-letter shorthand if it's unambiguous between the two labels.
        unambiguous_shorthand = confirm_lower[:1] != cancel_lower[:1]
        while True:
            response = input(prompt_text).strip().lower()
            if response == confirm_lower or (
                unambiguous_shorthand and response == confirm_lower[:1]
            ):
                return True
            elif response == cancel_lower or (
                unambiguous_shorthand and response == cancel_lower[:1]
            ):
                return False
            print(
                f"Invalid entry. Please type '{confirm_label}' or '{cancel_label}'."
            )

    def promptInput(self, default_value: str = "") -> str:
        """Prompts for text input.

        Falls back to CLI if GUI is unavailable or fails.
        """
        if is_gui_available():
            try:
                return self._guiInput(default_value)
            except Exception:
                logger.exception(
                    "GUI input failed for %r; falling back to terminal", self.title
                )

        # Terminal Fallback
        print(f"\n[{self.title}] {self.msg}")
        default_str = f" [{default_value}]" if default_value else ""
        result = input(f"Enter input{default_str}: ").strip()
        return result if result else default_value

    def promptMultipleChoice(self, options: List[str]) -> Optional[int]:
        """Prompts the user to pick from a list of choices.

        Returns index of choice or None if canceled.
        """
        if is_gui_available():
            try:
                return self._guiMultipleChoice(options)
            except Exception:
                logger.exception(
                    "GUI multiple choice failed for %r; falling back to terminal",
                    self.title,
                )

        # Terminal Fallback
        print(f"\n[{self.title}] {self.msg}")
        for idx, option in enumerate(options, 1):
            print(f"  {idx}. {option}")
        print("  0. Cancel")

        while True:
            try:
                choice = int(input("Select an option number: ").strip())
                if choice == 0:
                    return None
                if 1 <= choice <= len(options):
                    return choice - 1
            except ValueError:
                pass
            print(f"Please enter a number between 0 and {len(options)}.")

    def promptFileInput(self) -> Optional[str]:
        """Prompts for a file path.

        Falls back to CLI if GUI is unavailable or fails.
        Returns None if the user cancels.
        """
        if is_gui_available():
            try:
                import tkinter as tk
                from tkinter import filedialog

                root = tk.Tk()
                root.withdraw()
                root.attributes("-topmost", True)
                path = filedialog.askopenfilename(title=self.title)
                root.destroy()
                if path:
                    return path
                # User cancelled the dialog deliberately - respect that,
                # don't fall through to terminal.
                return None
            except Exception:
                logger.exception(
                    "GUI file dialog failed for %r; falling back to terminal",
                    self.title,
                )

        # Terminal Fallback
        print(f"\n[{self.title}] {self.msg}")
        while True:
            path = input(
                "Enter full path to file (blank to cancel): "
            ).strip().strip("'\"")
            if not path:
                return None
            if os.path.isfile(path):
                return path
            print(f"Error: File '{path}' does not exist. Try again.")

    def promptFolderInput(self) -> Optional[str]:
        """Prompts for a directory path.

        Falls back to CLI if GUI is unavailable or fails.
        Returns None if the user cancels.
        """
        if is_gui_available():
            try:
                import tkinter as tk
                from tkinter import filedialog

                root = tk.Tk()
                root.withdraw()
                root.attributes("-topmost", True)
                path = filedialog.askdirectory(title=self.title)
                root.destroy()
                if path:
                    return path
                return None
            except Exception:
                logger.exception(
                    "GUI folder dialog failed for %r; falling back to terminal",
                    self.title,
                )

        # Terminal Fallback
        print(f"\n[{self.title}] {self.msg}")
        while True:
            path = input(
                "Enter directory path (blank to cancel): "
            ).strip().strip("'\"")
            if not path:
                return None
            if os.path.isdir(path):
                return path
            print(f"Error: Directory '{path}' does not exist. Try again.")