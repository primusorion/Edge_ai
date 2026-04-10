from difflib import get_close_matches
import ipaddress
import os
from pathlib import Path
import re
import shutil
import socket
import string
import subprocess
from typing import Dict, List, Optional, Tuple, Union


class SystemAutomation:
    _app_aliases = {
        "notepad": ["notepad.exe"],
        "calculator": ["calc.exe"],
        "calc": ["calc.exe"],
        "paint": ["mspaint.exe"],
        "command prompt": ["cmd.exe"],
        "cmd": ["cmd.exe"],
        "powershell": ["powershell.exe"],
        "file explorer": ["explorer.exe"],
        "explorer": ["explorer.exe"],
        "edge": [
            r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe",
            r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe",
            "msedge.exe",
        ],
        "chrome": [
            r"%ProgramFiles%\Google\Chrome\Application\chrome.exe",
            r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe",
            "chrome.exe",
        ],
        "vscode": ["code", "Code.exe"],
        "visual studio code": ["code", "Code.exe"],
        "whatsapp": [
            r"%LOCALAPPDATA%\WhatsApp\WhatsApp.exe",
        ],
        "valorant": [
            r"%ProgramFiles%\Riot Games\Riot Client\RiotClientServices.exe",
            r"%ProgramData%\Microsoft\Windows\Start Menu\Programs\Riot Client.lnk",
            "RiotClientServices.exe",
        ],
        "riot client": [
            r"%ProgramFiles%\Riot Games\Riot Client\RiotClientServices.exe",
            "RiotClientServices.exe",
        ],
    }

    def list_available_drives(self) -> List[str]:
        if os.name == "nt":
            drives: List[str] = []
            for letter in string.ascii_uppercase:
                if Path(f"{letter}:/").exists():
                    drives.append(f"{letter}:")
            return drives

        drives = ["/"]
        for root in ("/mnt", "/media"):
            root_path = Path(root)
            if root_path.exists():
                drives.extend(str(path) for path in root_path.iterdir() if path.is_dir())
        return drives

    def create_file_on_drive(self, drive: str, filename: str) -> Tuple[bool, str]:
        cleaned_name = self._sanitize_filename(filename)
        if not cleaned_name:
            return False, "I need a valid file name. Try using letters, numbers, dash, or underscore."

        if "." not in cleaned_name:
            cleaned_name = f"{cleaned_name}.txt"

        try:
            if os.name == "nt":
                drive_letter = drive.strip().upper().replace(":", "")
                if len(drive_letter) != 1:
                    return False, "Please provide a valid drive letter, for example D drive."

                drive_root = Path(f"{drive_letter}:/")
                if not drive_root.exists():
                    return False, f"Drive {drive_letter}: is not available on this system."

                candidate_dirs = [
                    drive_root / "EdgeAssistant",
                    drive_root / "Users" / "Public" / "EdgeAssistant",
                    drive_root / "Temp" / "EdgeAssistant",
                ]

                target_dir = None
                for candidate in candidate_dirs:
                    try:
                        candidate.mkdir(parents=True, exist_ok=True)
                        target_dir = candidate
                        break
                    except OSError:
                        continue

                if target_dir is None:
                    return False, (
                        f"I could not find a writable location on drive {drive_letter}. "
                        "Try another drive or run with higher permissions."
                    )
            else:
                target_dir = Path("/") / "tmp" / "edge_assistant"

            target_dir.mkdir(parents=True, exist_ok=True)
            file_path = target_dir / cleaned_name

            if file_path.exists():
                return False, f"File already exists at {file_path}."

            file_path.touch(exist_ok=False)
            return True, str(file_path)
        except OSError as exc:
            return False, f"I could not create the file because: {exc}."

    def list_files_on_drive(
        self, drive: str, relative_path: str = "", limit: int = 12
    ) -> Tuple[bool, str]:
        drive_letter = drive.strip().upper().replace(":", "")
        if len(drive_letter) != 1:
            return False, "Please provide a valid drive letter, for example C drive."

        if os.name == "nt":
            root = Path(f"{drive_letter}:/")
        else:
            root = Path("/")

        if not root.exists():
            return False, f"Drive {drive_letter}: is not available on this system."

        target_path = root
        path_label = f"{drive_letter}: root"
        normalized_relative = relative_path.strip().replace("\\", "/").strip("/")
        if normalized_relative:
            parts = [part for part in normalized_relative.split("/") if part and part != "."]
            if any(part == ".." for part in parts):
                return False, "Parent path traversal is not allowed for safety reasons."

            target_path = root.joinpath(*parts)
            path_label = f"{drive_letter}:/{'/'.join(parts)}"

        if not target_path.exists():
            return False, f"I could not find the path {path_label}."

        if not target_path.is_dir():
            return False, f"{path_label} is a file, not a folder."

        try:
            entries = sorted(list(target_path.iterdir()), key=lambda item: item.name.lower())
        except OSError as exc:
            return False, f"I could not list files in {path_label} because {exc}."

        if not entries:
            return True, f"{path_label} has no visible files or folders."

        visible = entries[:limit]
        rendered: List[str] = []
        for item in visible:
            label = f"{item.name}/" if item.is_dir() else item.name
            rendered.append(label)

        suffix = "" if len(entries) <= limit else f" and {len(entries) - limit} more"
        joined = ", ".join(rendered)
        return True, (
            f"I found {len(entries)} items in {path_label}. "
            f"Showing {len(visible)}: {joined}{suffix}."
        )

    def open_application(self, app_name: str) -> Tuple[bool, str]:
        normalized = " ".join(app_name.lower().split())
        if not normalized:
            return False, "Please tell me which app to open."

        command = self._resolve_app_command(normalized)
        if command:
            try:
                subprocess.Popen(
                    [command],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                return True, f"Opening {app_name}."
            except OSError:
                pass

        if os.name == "nt":
            app_id = self._resolve_start_menu_app_id(normalized)
            if app_id:
                try:
                    subprocess.Popen(
                        ["explorer.exe", f"shell:AppsFolder\\{app_id}"],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                    return True, f"Opening {app_name}."
                except OSError:
                    pass

        suggestion = self._suggest_app_name(normalized)
        suggestion_text = f" Did you mean {suggestion}?" if suggestion else ""
        return False, (
            f"I could not find an app named {app_name}.{suggestion_text} "
            "Try a known app like notepad, calculator, explorer, edge, or vscode."
        )

    def suggest_app_candidate(self, user_text: str) -> str:
        normalized = self._normalize_app_text(user_text)
        if not normalized:
            return ""

        alias_key = self._resolve_alias_key(normalized)
        if alias_key:
            return alias_key

        if self._resolve_app_command(normalized):
            return normalized.replace(".exe", "")

        if os.name == "nt" and self._resolve_start_menu_app_id(normalized):
            return normalized

        suggestion = self._suggest_app_name(normalized, cutoff=0.8)
        if suggestion:
            return suggestion

        return ""

    def get_network_snapshot(self) -> Dict[str, Union[str, List[str]]]:
        hostname = socket.gethostname()
        private_ipv4: List[str] = []

        try:
            infos = socket.getaddrinfo(hostname, None)
        except OSError:
            infos = []

        for family, _, _, _, sockaddr in infos:
            if family != socket.AF_INET:
                continue
            candidate = sockaddr[0]
            try:
                parsed = ipaddress.ip_address(candidate)
            except ValueError:
                continue
            if parsed.is_private or parsed.is_loopback:
                private_ipv4.append(str(parsed))

        private_ipv4 = sorted(set(private_ipv4))
        known_hosts = self._discover_known_hosts()

        return {
            "hostname": hostname,
            "private_ipv4": private_ipv4,
            "known_hosts": known_hosts,
        }

    def _resolve_app_command(self, normalized_app_name: str) -> Optional[str]:
        alias_key = self._resolve_alias_key(normalized_app_name)
        candidates: List[str] = []
        if alias_key:
            candidates.extend(self._app_aliases.get(alias_key, []))

        compact = normalized_app_name.replace(" ", "")
        candidates.extend([normalized_app_name, compact, f"{compact}.exe"])

        for candidate in candidates:
            expanded = os.path.expandvars(candidate)
            path_candidate = Path(expanded)
            if path_candidate.exists() and path_candidate.is_file():
                return str(path_candidate)
            if shutil.which(expanded):
                return expanded

        return None

    def _resolve_alias_key(self, normalized_app_name: str) -> Optional[str]:
        if normalized_app_name in self._app_aliases:
            return normalized_app_name

        matches = get_close_matches(
            normalized_app_name,
            self._app_aliases.keys(),
            n=1,
            cutoff=0.84,
        )
        if matches:
            return matches[0]

        return None

    def _resolve_start_menu_app_id(self, normalized_app_name: str) -> Optional[str]:
        if os.name != "nt":
            return None

        safe_name = normalized_app_name.replace("'", "''")
        command = (
            "$name='"
            + safe_name
            + "';"
            " $app=Get-StartApps | Where-Object { $_.Name -like \"*$name*\" -or $_.AppID -like \"*$name*\" }"
            " | Select-Object -First 1;"
            " if($app){$app.AppID}"
        )

        try:
            result = subprocess.run(
                ["powershell.exe", "-NoProfile", "-Command", command],
                capture_output=True,
                text=True,
                check=False,
                timeout=4,
            )
        except (OSError, subprocess.TimeoutExpired):
            return None

        app_id = result.stdout.strip()
        if not app_id:
            return None

        return app_id.splitlines()[0].strip()

    def _suggest_app_name(self, normalized_app_name: str, cutoff: float = 0.6) -> str:
        matches = get_close_matches(
            normalized_app_name,
            self._app_aliases.keys(),
            n=1,
            cutoff=cutoff,
        )
        if not matches:
            return ""
        return matches[0]

    @staticmethod
    def _normalize_app_text(text: str) -> str:
        lowered = text.lower().strip()
        cleaned = re.sub(r"[^a-z0-9\s._-]", " ", lowered)
        return " ".join(cleaned.split())

    def _discover_known_hosts(self) -> List[str]:
        if not shutil.which("arp"):
            return []

        try:
            result = subprocess.run(
                ["arp", "-a"],
                capture_output=True,
                text=True,
                check=False,
                timeout=4,
            )
        except (OSError, subprocess.TimeoutExpired):
            return []

        hosts = set()
        for line in result.stdout.splitlines():
            for candidate in re.findall(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", line):
                try:
                    parsed = ipaddress.ip_address(candidate)
                except ValueError:
                    continue
                if parsed.is_loopback:
                    continue
                hosts.add(candidate)

        return sorted(hosts)

    @staticmethod
    def _sanitize_filename(filename: str) -> str:
        cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1F]', "", filename).strip()
        cleaned = cleaned.replace(" ", "_").strip(" .")
        return cleaned[:120]
