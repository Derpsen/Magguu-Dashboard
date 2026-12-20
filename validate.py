#!/usr/bin/env python3
from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
import json
from pathlib import Path
import re
import sys
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parent
YAML_SUFFIXES = {".yaml", ".yml"}
INCLUDE_TAGS = {
    "include",
    "include_dir_list",
    "include_dir_merge_list",
    "include_dir_named",
    "include_dir_merge_named",
}
INCLUDE_PATTERN = re.compile(
    r"!(?P<tag>include(?:_dir_(?:merge_)?(?:list|named))?)\s+"
    r"(?P<target>[^#\r\n]+)"
)
ENTITY_ID_PATTERN = re.compile(
    r"\b(?:alarm_control_panel|automation|binary_sensor|button|calendar|camera|"
    r"climate|cover|device_tracker|event|fan|group|input_boolean|input_button|"
    r"input_datetime|input_number|input_select|input_text|light|lock|media_player|number|"
    r"person|remote|scene|script|select|sensor|sun|switch|timer|update|vacuum|"
    r"weather)\.[a-zA-Z0-9_]+\b"
)
STATE_REFERENCE_PATTERN = re.compile(r"states\[['\"]([^'\"]+)['\"]\]")
STATE_CALL_PATTERN = re.compile(
    r"\b(?:states|is_state|is_state_attr|state_attr)\(\s*['\"]([^'\"]+)['\"]"
)
DOCUMENTED_ENTITY_PATTERN = re.compile(r"`([^`]+\.[^`]+)`")
ENTITY_REFERENCE_KEYS = {"entity", "entity_id", "entities"}


class HomeAssistantLoader(yaml.SafeLoader):
    """Safe YAML loader that preserves values of Home Assistant tags and rejects duplicate mapping keys."""

    def construct_mapping(self, node: yaml.Node, deep: bool = False) -> dict[Any, Any]:
        if isinstance(node, yaml.MappingNode):
            seen: set[Any] = set()
            for key_node, _value_node in node.value:
                if key_node.tag == "tag:yaml.org,2002:merge":
                    continue
                try:
                    key = self.construct_object(key_node, deep=True)
                    hash(key)
                except Exception:  # noqa: BLE001 - unhashable/komplexe Schlüssel prüft PyYAML selbst
                    continue
                if key in seen:
                    raise yaml.constructor.ConstructorError(
                        "beim Lesen eines Mappings", node.start_mark,
                        f"doppelter Schlüssel {key!r} (der zweite überschreibt den ersten stillschweigend)",
                        key_node.start_mark,
                    )
                seen.add(key)
        return super().construct_mapping(node, deep=deep)


def construct_unknown(
    loader: HomeAssistantLoader,
    _tag_suffix: str,
    node: yaml.Node,
) -> Any:
    if isinstance(node, yaml.ScalarNode):
        return loader.construct_scalar(node)
    if isinstance(node, yaml.SequenceNode):
        return loader.construct_sequence(node)
    return loader.construct_mapping(node)


HomeAssistantLoader.add_multi_constructor("!", construct_unknown)


def yaml_files(root: Path) -> list[Path]:
    return sorted(
        path
        for path in root.rglob("*")
        if path.is_file() and path.suffix.lower() in YAML_SUFFIXES and ".git" not in path.parts
    )


def load_yaml(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return yaml.load(handle, Loader=HomeAssistantLoader)


def validate_yaml(paths: Iterable[Path], root: Path) -> tuple[dict[Path, Any], list[str]]:
    documents: dict[Path, Any] = {}
    errors: list[str] = []
    for path in paths:
        try:
            documents[path] = load_yaml(path)
        except Exception as exc:  # PyYAML exposes multiple useful parser error types.
            errors.append(f"{path.relative_to(root)}: {exc}")
    return documents, errors


def _unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value


def validate_includes(paths: Iterable[Path], root: Path) -> list[str]:
    errors: list[str] = []
    for path in paths:
        text = path.read_text(encoding="utf-8")
        for match in INCLUDE_PATTERN.finditer(text):
            tag = match.group("tag")
            if tag not in INCLUDE_TAGS:
                continue
            target_text = _unquote(match.group("target"))
            target = (path.parent / target_text).resolve()
            if not target.exists():
                errors.append(
                    f"{path.relative_to(root)}: !{tag}-Ziel fehlt: {target_text}"
                )
    return errors


def _entity_values(value: Any) -> Iterable[str]:
    if isinstance(value, str):
        yield from ENTITY_ID_PATTERN.findall(value)
    elif isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
        for item in value:
            yield from _entity_values(item)


def _referenced_entities(value: Any) -> Iterable[str]:
    if isinstance(value, Mapping):
        for key, child in value.items():
            if isinstance(key, str) and (
                key in ENTITY_REFERENCE_KEYS or key.endswith("_entity")
            ):
                yield from _entity_values(child)
            yield from _referenced_entities(child)
    elif isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
        for child in value:
            yield from _referenced_entities(child)
    elif isinstance(value, str):
        for candidate in STATE_REFERENCE_PATTERN.findall(value):
            if ENTITY_ID_PATTERN.fullmatch(candidate):
                yield candidate
        for candidate in STATE_CALL_PATTERN.findall(value):
            if ENTITY_ID_PATTERN.fullmatch(candidate):
                yield candidate


def documented_entities(path: Path) -> set[str]:
    text = path.read_text(encoding="utf-8")
    return {
        candidate
        for candidate in DOCUMENTED_ENTITY_PATTERN.findall(text)
        if ENTITY_ID_PATTERN.fullmatch(candidate)
    }


def validate_entities(
    documents: Mapping[Path, Any],
    documentation_path: Path,
    root: Path,
) -> list[str]:
    documented = documented_entities(documentation_path)
    referenced: dict[str, set[Path]] = {}
    for path, document in documents.items():
        for entity_id in _referenced_entities(document):
            referenced.setdefault(entity_id, set()).add(path)

    errors: list[str] = []
    for entity_id in sorted(set(referenced) - documented):
        locations = ", ".join(
            str(path.relative_to(root)) for path in sorted(referenced[entity_id])
        )
        errors.append(f"Nicht dokumentierte Entität {entity_id}: {locations}")
    return errors


VERSION_SENSOR_PATTERN = re.compile(
    r"unique_id:\s*magguu_dashboard_version\b.*?^\s*state:\s*[\"']([^\"']+)[\"']",
    re.MULTILINE | re.DOTALL,
)


VERSION_FORMAT_PATTERN = re.compile(r"\d+\.\d+\.\d+(?:-dev)?")


# Doc places that must always name the current version (README example, AGENTS "aktuell").
DOC_VERSION_PATTERNS = (
    ("README.md", re.compile(r"\b(\d+\.\d+\.\d+-dev)\b")),
    ("AGENTS.md", re.compile(r"aktuell `(\d+\.\d+\.\d+(?:-dev)?)`")),
)


def validate_version(root: Path) -> list[str]:
    package_path = root / "packages" / "magguu_dashboard.yaml"
    if not package_path.is_file():
        return []
    version_path = root / "VERSION"
    if not version_path.is_file():
        return ["VERSION fehlt"]
    version = version_path.read_text(encoding="utf-8").replace("\ufeff", "").strip()
    if not version:
        return ["VERSION ist leer"]
    match = VERSION_SENSOR_PATTERN.search(package_path.read_text(encoding="utf-8"))
    if match is None:
        return [
            "packages/magguu_dashboard.yaml: Sensor magguu_dashboard_version ohne state"
        ]
    if not VERSION_FORMAT_PATTERN.fullmatch(version):
        return [f"VERSION hat kein gültiges Format (X.Y.Z oder X.Y.Z-dev): {version}"]
    if match.group(1) != version:
        return [
            "Version drift: VERSION="
            f"{version} vs packages/magguu_dashboard.yaml={match.group(1)}"
        ]
    errors: list[str] = []
    for name, pattern in DOC_VERSION_PATTERNS:
        doc_path = root / name
        if not doc_path.is_file():
            continue
        for found in sorted(set(pattern.findall(doc_path.read_text(encoding="utf-8")))):
            if found != version:
                errors.append(f"{name}: nennt Version {found}, VERSION ist {version}")
    return errors


JS_TEMPLATE_BLOCK = re.compile(r"\[\[\[(.*?)\]\]\]", re.DOTALL)
UNSAFE_JS_ACCESS = (
    (re.compile(r"(?<![\w?.])variables\.[A-Za-z_]"), "variables.x statt variables?.x"),
    (re.compile(r"(?<![\w?.])variables\[\s*[\"']"), "variables[\"x\"] statt variables?.[\"x\"]"),
    (re.compile(r"(?<![\w?.])states\["), "states[...] statt states?.[...]"),
    (re.compile(r"(?<![\w?.])(?:entity|hass)\.[A-Za-z_]"), "entity./hass. ohne optional chaining"),
    (re.compile(r"(?<![\w?.])hass\?\.states\["), "hass?.states[...] ohne ?.[...]"),
    (re.compile(r"\$\{\s*variables\?\.accent\s*\}"), "${variables?.accent} ohne Default-Hex"),
)


def _template_strings(node: Any, location: str = "") -> Iterable[tuple[str, str]]:
    if isinstance(node, dict):
        for key, value in node.items():
            yield from _template_strings(value, f"{location}/{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from _template_strings(value, f"{location}[{index}]")
    elif isinstance(node, str) and ("[[[" in node or "]]]" in node):
        yield location, node


def check_js_template_string(value: str) -> list[str]:
    """Prüft einen GEPARSTEN YAML-String: vollständig geklammert und ohne ungeschützte Zugriffe."""
    problems: list[str] = []
    stripped = value.strip()
    if value.count("[[[") != value.count("]]]"):
        problems.append("[[[ und ]]] passen nicht zusammen (abgeschnitten? innere ' in einem YAML-Single-Quote-String)")
    elif stripped.startswith("[[[") and not stripped.endswith("]]]"):
        problems.append("Template endet nicht mit ]]] (abgeschnitten? innere ' in einem YAML-Single-Quote-String)")
    for block in JS_TEMPLATE_BLOCK.finditer(value):
        for pattern, message in UNSAFE_JS_ACCESS:
            if pattern.search(block.group(1)):
                problems.append(f"ungeschütztes JS-Template ({message})")
    return problems


def validate_button_card_js(root: Path) -> list[str]:
    """button-card-JS-Templates laufen beim Kaltstart vor dem Merge der Variablen/Entitäten: ungeschützte Zugriffe werfen
    `ButtonCardJSTemplateError: Cannot read properties of undefined`. Geprüft werden die geparsten Strings (ein ' in
    einem Single-Quote-String kürzt das Template stillschweigend, YAML bleibt dabei gültig: der Rest wird Kommentar)."""
    errors: list[str] = []
    dashboards = root / "dashboard"
    if not dashboards.is_dir():
        return errors
    for path in sorted(dashboards.rglob("*.yaml")):
        if "[[[" not in path.read_text(encoding="utf-8"):
            continue
        try:
            document = load_yaml(path)
        except Exception:  # Parse-Fehler meldet validate_yaml
            continue
        for location, value in _template_strings(document):
            for problem in check_js_template_string(value):
                errors.append(f"{path.relative_to(root)}{location}: {problem}")
    return errors


# shell_command services can be called by any HA user (not admin-gated), so
# every entry must be a fixed command without templates (no service-data
# input) and the updater it runs must not read arguments or environment.
ALLOWED_SHELL_COMMANDS = {
    "magguu_dashboard_update": "sh /config/magguu-dashboard-update.sh",
}
TEMPLATE_MARKERS = ("{{", "{%", "{#")
UPDATER_FIXED_LINES = (
    "CONFIG_DIR=/config",
    "CURL_PROTO='=https'",
    'MAGGUU_COMMIT_SHA=""',
    'UPDATER_PATH="$CONFIG_DIR/magguu-dashboard-update.sh"',
)
# Release pin (tools/release-pin.sh): one release asset of this repo plus its
# SHA-256; never a branch archive. The hash is checked before unpacking and the
# pinned updater is restored after the install (archives carry an older pin).
# A newer release is taken only from the GitHub release API: its updater asset
# must match the sha256 digest GitHub publishes, and its own pin must name that
# same tag. main is never fetched.
UPDATER_PIN_PATTERNS = (
    re.compile(
        r"ARCHIVE_URL=https://github\.com/Derpsen/Magguu-Dashboard/releases/download/"
        r"v(\d+\.\d+\.\d+)/magguu-dashboard-\1\.tar\.gz"
    ),
    re.compile(r"ARCHIVE_SHA256=[0-9a-f]{64}"),
    re.compile(r"RELEASE_TAG=v\d+\.\d+\.\d+"),
)
UPDATER_HANDOFF_SNIPPETS = (
    "LATEST_URL=https://api.github.com/repos/Derpsen/Magguu-Dashboard/releases/latest",
    "UPDATER_ASSET=magguu-dashboard-update.sh",
    "https://github.com/Derpsen/Magguu-Dashboard/releases/download/*",
    '[ "$NEXT_SHA" != "$LATEST_HEX" ]',
    'exec sh "$UPDATER_PATH"',
)
UPDATER_PIN_SNIPPETS = (
    'sha256sum "$ARCHIVE"',
    '[ "$ARCHIVE_ACTUAL_SHA256" != "$ARCHIVE_SHA256" ]',
    'cp -p "$UPDATER_KEEP" "$UPDATER_PATH"',
)
# The download must stay https-only (also after redirects) and time-boxed.
UPDATER_REQUIRED_SNIPPETS = (
    '--proto "$CURL_PROTO"',
    '--proto-redir "$CURL_PROTO"',
    "--max-time",
)
# Home Assistant kills a shell_command after 60 s (COMMAND_TIMEOUT). The worst
# case of the download ((retries + 1) x --max-time + retries x --retry-delay)
# must stay within this budget, leaving room for unpacking and installing.
UPDATER_DOWNLOAD_BUDGET_SECONDS = 45
CURL_INT_OPTION = re.compile(r"--(max-time|retry|retry-delay|retry-max-time|connect-timeout)\s+(\d+)\b")
# Set by the sourced installer (scripts/install-dashboard.sh), not by the caller.
UPDATER_SOURCED_VARS = {"MAGGUU_BACKUP_DIR"}
SHELL_VAR_PATTERN = re.compile(r"\$\{?([A-Za-z_][A-Za-z0-9_]*|[0-9@*#])")
SHELL_ASSIGN_PATTERN = re.compile(r"(?m)^\s*([A-Za-z_][A-Za-z0-9_]*)=")


def validate_shell_commands(documents: Mapping[Path, Any], root: Path) -> list[str]:
    errors: list[str] = []
    for path, document in documents.items():
        if not isinstance(document, Mapping) or "shell_command" not in document:
            continue
        rel = path.relative_to(root)
        commands = document["shell_command"]
        if not isinstance(commands, Mapping):
            errors.append(f"{rel}: shell_command muss eine Map sein")
            continue
        for name, command in commands.items():
            if not isinstance(command, str):
                errors.append(f"{rel}: shell_command.{name} muss ein fester String sein")
                continue
            if any(marker in command for marker in TEMPLATE_MARKERS):
                errors.append(f"{rel}: shell_command.{name} enthält Templates ({{{{ }}}}/{{% %}})")
            if ALLOWED_SHELL_COMMANDS.get(str(name)) != command:
                errors.append(
                    f"{rel}: shell_command.{name} ist nicht erlaubt "
                    "(nur der feste Update-Befehl, siehe ALLOWED_SHELL_COMMANDS)"
                )
    return errors


def validate_updater(root: Path) -> list[str]:
    path = root / "update-ha.sh"
    if not path.is_file():
        return []
    code = "\n".join(
        line for line in path.read_text(encoding="utf-8").splitlines()
        if not line.lstrip().startswith("#")
    )
    errors: list[str] = []
    lines = set(code.splitlines())
    for fixed in UPDATER_FIXED_LINES:
        if fixed not in lines:
            errors.append(f"update-ha.sh: feste Zeile fehlt: {fixed}")
    for snippet in UPDATER_REQUIRED_SNIPPETS:
        if snippet not in code:
            errors.append(f"update-ha.sh: erforderlicher Teil fehlt: {snippet}")
    for pattern in UPDATER_PIN_PATTERNS:
        if sum(1 for line in code.splitlines() if pattern.fullmatch(line)) != 1:
            errors.append(f"update-ha.sh: Release-Pin fehlt oder ist mehrfach gesetzt ({pattern.pattern})")
    if "refs/heads/" in code:
        errors.append("update-ha.sh: lädt einen Branch statt des gepinnten Release-Archivs")
    for snippet in UPDATER_PIN_SNIPPETS:
        if snippet not in code:
            errors.append(f"update-ha.sh: Release-Pin-Prüfung fehlt: {snippet}")
    for snippet in UPDATER_HANDOFF_SNIPPETS:
        if snippet not in code:
            errors.append(f"update-ha.sh: Release-Wechsel fehlt: {snippet}")
    url_version = re.search(
        r"^ARCHIVE_URL=https://github\.com/Derpsen/Magguu-Dashboard/releases/download/v(\d+\.\d+\.\d+)/",
        code,
        re.MULTILINE,
    )
    tag_version = re.search(r"^RELEASE_TAG=v(\d+\.\d+\.\d+)$", code, re.MULTILINE)
    if url_version is None or tag_version is None or url_version.group(1) != tag_version.group(1):
        errors.append("update-ha.sh: RELEASE_TAG und ARCHIVE_URL nennen unterschiedliche Versionen")
    hash_check = code.find('[ "$ARCHIVE_ACTUAL_SHA256" != "$ARCHIVE_SHA256" ]')
    unpack = code.find('tar -xzf "$ARCHIVE"')
    if hash_check < 0 or unpack < 0 or hash_check > unpack:
        errors.append("update-ha.sh: Prüfsumme muss vor dem Entpacken geprüft werden")
    handoff = code.find('[ "$NEXT_SHA" != "$LATEST_HEX" ]')
    restart = code.find('exec sh "$UPDATER_PATH"')
    if handoff < 0 or restart < 0 or handoff > restart:
        errors.append("update-ha.sh: neuer Updater muss vor dem Start geprüft werden")
    for curl in _curl_commands(code):
        for flag in ('--proto "$CURL_PROTO"', '--proto-redir "$CURL_PROTO"'):
            if flag not in curl:
                errors.append(f"update-ha.sh: curl ohne {flag}")
    errors.extend(_validate_updater_time_budget(code))
    assigned = set(SHELL_ASSIGN_PATTERN.findall(code)) | UPDATER_SOURCED_VARS
    for name in sorted(set(SHELL_VAR_PATTERN.findall(code))):
        if name[0].isdigit() or name in {"@", "*", "#"}:
            errors.append(f"update-ha.sh: liest Argumente (${name})")
        elif name not in assigned:
            errors.append(f"update-ha.sh: liest Umgebungsvariable ${name}")
    return errors


def _curl_commands(code: str) -> list[str]:
    """One string per curl invocation, with backslash continuations joined."""
    joined: list[str] = []
    buffer = ""
    for line in code.splitlines():
        buffer = f"{buffer} {line.strip()}" if buffer else line
        if buffer.rstrip().endswith("\\"):
            buffer = buffer.rstrip()[:-1]
            continue
        joined.append(buffer)
        buffer = ""
    if buffer:
        joined.append(buffer)
    return [line for line in joined if re.search(r"(?:^|\s)curl\s", line)]


def _validate_updater_time_budget(code: str) -> list[str]:
    curls = _curl_commands(code)
    if not curls:
        return ["update-ha.sh: kein curl"]
    worst = 0
    for curl in curls:
        options: dict[str, int] = {}
        for name, value in CURL_INT_OPTION.findall(curl):
            if name in options:
                return [f"update-ha.sh: curl-Option --{name} mehrfach in einem Aufruf"]
            options[name] = int(value)
        if "max-time" not in options:
            return ["update-ha.sh: jeder curl braucht ein festes --max-time <sek>"]
        retries = options.get("retry", 0)
        if retries and "retry-delay" not in options:
            return ["update-ha.sh: mit --retry ist ein festes --retry-delay <sek> nötig (Zeitbudget)"]
        worst += (retries + 1) * options["max-time"] + retries * options.get("retry-delay", 0)
    if worst > UPDATER_DOWNLOAD_BUDGET_SECONDS:
        return [
            f"update-ha.sh: Downloads können zusammen {worst} s dauern; HA bricht shell_command nach 60 s ab "
            f"(Budget {UPDATER_DOWNLOAD_BUDGET_SECONDS} s)"
        ]
    return []


def validate_update_script(documents: Mapping[Path, Any], root: Path) -> list[str]:
    """The update script must survive a failing/timed-out shell_command (status never stuck)."""
    errors: list[str] = []
    for path, document in documents.items():
        scripts = document.get("script") if isinstance(document, Mapping) else None
        script = scripts.get("magguu_dashboard_aktualisieren") if isinstance(scripts, Mapping) else None
        if not isinstance(script, Mapping):
            continue
        rel = path.relative_to(root)
        steps = [x for x in script.get("sequence") or [] if isinstance(x, Mapping)]
        shell = [x for x in steps if x.get("action") == "shell_command.magguu_dashboard_update"]
        if len(shell) != 1 or shell[0].get("continue_on_error") is not True:
            errors.append(f"{rel}: shell_command-Schritt im Update-Script braucht continue_on_error: true")
        checks = [str(x.get("if", "")) for x in steps if "if" in x]
        if not any("update_result is defined" in c for c in checks):
            errors.append(f"{rel}: Update-Script muss fehlendes update_result (Zeitlimit) prüfen")
        if not _clears_stuck_update_on_start(document):
            errors.append(
                f"{rel}: Neustart muss den Status „Aktualisierung läuft“ auf Fehlgeschlagen setzen"
            )
    return errors


def _as_list(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    if isinstance(value, Mapping):
        return [value]
    return []


def _clears_stuck_update_on_start(document: Mapping[str, Any]) -> bool:
    """HA restores input_text after a restart, so a run killed mid-update stays stuck."""
    for item in _as_list(document.get("automation")):
        if not isinstance(item, Mapping):
            continue
        triggers = _as_list(item.get("trigger", item.get("triggers")))
        if not any(
            isinstance(trig, Mapping)
            and (trig.get("platform") or trig.get("trigger")) == "homeassistant"
            and trig.get("event") == "start"
            for trig in triggers
        ):
            continue
        watches = False
        for cond in _as_list(item.get("condition", item.get("conditions"))):
            if not isinstance(cond, Mapping):
                continue
            entity = cond.get("entity_id")
            entities = entity if isinstance(entity, list) else [entity]
            if (
                "input_text.magguu_dashboard_update_status" in entities
                and cond.get("state") == "Aktualisierung läuft"
            ):
                watches = True
        resets = any(
            isinstance(act, Mapping)
            and act.get("action") == "input_text.set_value"
            and isinstance(act.get("data"), Mapping)
            and act["data"].get("value") == "Fehlgeschlagen · Details in Benachrichtigungen"
            for act in _as_list(item.get("action", item.get("actions")))
        )
        if watches and resets:
            return True
    return False


# Installed version + commit and update hint (System page). The installed
# commit is stamped by the installer; the commit of the newest release
# (target_commitish) comes from one unauthenticated REST call to the public
# GitHub API, polled at most hourly. The updater installs only pinned releases.
MAIN_COMMIT_URL = "https://api.github.com/repos/Derpsen/Magguu-Dashboard/releases/latest"
MAIN_COMMIT_REST_KEYS = {"resource", "scan_interval", "timeout", "headers", "sensor"}
MAIN_COMMIT_HEADERS = {"Accept", "User-Agent"}
MIN_SCAN_INTERVAL_SECONDS = 3600
FULL_SHA_PATTERN = re.compile(r"[0-9a-f]{40}")
VALUE_JSON_PATTERN = re.compile(r"value_json\.(\w+)")
HINT_STATES = ("aktuell", "verfuegbar", "unbekannt")
VERSION_CARD_SENSORS = (
    "sensor.magguu_dashboard_version",
    "sensor.magguu_dashboard_commit",
    "sensor.magguu_dashboard_main_commit",
    "sensor.magguu_dashboard_update_hinweis",
)


def _template_sensors(document: Any) -> dict[str, Mapping[str, Any]]:
    sensors: dict[str, Mapping[str, Any]] = {}
    templates = document.get("template") if isinstance(document, Mapping) else None
    for block in templates if isinstance(templates, list) else []:
        entries = block.get("sensor") if isinstance(block, Mapping) else None
        for sensor in entries if isinstance(entries, list) else []:
            if isinstance(sensor, Mapping) and isinstance(sensor.get("unique_id"), str):
                sensors[sensor["unique_id"]] = sensor
    return sensors


def validate_update_hint(root: Path) -> list[str]:
    package_path = root / "packages" / "magguu_dashboard.yaml"
    if not package_path.is_file():
        return []
    rel = "packages/magguu_dashboard.yaml"
    text = package_path.read_text(encoding="utf-8")
    try:
        document = load_yaml(package_path)
    except Exception:  # reported by validate_yaml
        return []
    errors: list[str] = []

    rest = document.get("rest") if isinstance(document, Mapping) else None
    entries = [e for e in rest if isinstance(e, Mapping)] if isinstance(rest, list) else []
    if "!secret" in text or re.search(
        r"(?i)authorization|authentication|bearer|token|password|username", json.dumps(entries, default=str)
    ):
        errors.append(f"{rel}: Update-Hinweis muss ohne Secrets/Token/Authorization auskommen")
    if len(entries) != 1 or entries[0].get("resource") != MAIN_COMMIT_URL:
        errors.append(f"{rel}: rest muss genau die öffentliche GitHub-Release-URL abfragen ({MAIN_COMMIT_URL})")
    else:
        entry = entries[0]
        for key in sorted(set(entry) - MAIN_COMMIT_REST_KEYS):
            errors.append(f"{rel}: rest-Eintrag darf {key} nicht setzen")
        interval = entry.get("scan_interval")
        if not isinstance(interval, int) or interval < MIN_SCAN_INTERVAL_SECONDS:
            errors.append(f"{rel}: rest scan_interval muss mindestens {MIN_SCAN_INTERVAL_SECONDS} s sein")
        headers = entry.get("headers")
        if not isinstance(headers, Mapping) or set(headers) - MAIN_COMMIT_HEADERS:
            errors.append(f"{rel}: rest headers nur {sorted(MAIN_COMMIT_HEADERS)} erlaubt")
        sensors = entry.get("sensor")
        sensors = sensors if isinstance(sensors, list) else []
        main = [x for x in sensors if isinstance(x, Mapping) and x.get("unique_id") == "magguu_dashboard_main_commit"]
        if len(sensors) != 1 or len(main) != 1:
            errors.append(f"{rel}: rest braucht genau den Sensor magguu_dashboard_main_commit")
        else:
            template = str(main[0].get("value_template", ""))
            if set(VALUE_JSON_PATTERN.findall(template)) != {"target_commitish"}:
                errors.append(f"{rel}: magguu_dashboard_main_commit liest nur value_json.target_commitish")
            if "unbekannt" not in template or "mapping" not in template:
                errors.append(f"{rel}: magguu_dashboard_main_commit braucht Fallback 'unbekannt' bei fehlerhafter Antwort")

    template_sensors = _template_sensors(document)
    commit = template_sensors.get("magguu_dashboard_commit")
    if commit is None:
        errors.append(f"{rel}: Sensor magguu_dashboard_commit fehlt")
    else:
        state = str(commit.get("state", ""))
        if state != "unbekannt" and not FULL_SHA_PATTERN.fullmatch(state):
            errors.append(f"{rel}: magguu_dashboard_commit state muss 'unbekannt' oder eine 40-stellige SHA sein")
    hint = template_sensors.get("magguu_dashboard_update_hinweis")
    if hint is None:
        errors.append(f"{rel}: Sensor magguu_dashboard_update_hinweis fehlt")
    else:
        state = str(hint.get("state", ""))
        if state.count("regex_match") < 2 or not all(w in state for w in HINT_STATES):
            errors.append(
                f"{rel}: magguu_dashboard_update_hinweis muss beide SHAs per regex_match prüfen "
                f"und {'/'.join(HINT_STATES)} liefern"
            )
        for entity in ("sensor.magguu_dashboard_commit", "sensor.magguu_dashboard_main_commit"):
            if entity not in state:
                errors.append(f"{rel}: magguu_dashboard_update_hinweis nutzt {entity} nicht")

    system_path = root / "dashboard" / "magguu-dashboard" / "shared" / "sections" / "system.yaml"
    if system_path.is_file():
        system = system_path.read_text(encoding="utf-8")
        for entity in VERSION_CARD_SENSORS:
            if entity not in system:
                errors.append(f"shared/sections/system.yaml: Versionskarte nutzt {entity} nicht")
    return errors


# ---------------------------------------------------------------------------
# Dashboard structure (offline schema checks, resolved through the !include
# tags). Sources for the allowed keys/values: home-assistant.io/dashboards
# (sections, views, heading, tile, features, badges) and the frontend types
# `src/data/lovelace/config/view.ts` / `section.ts`; see MEMORY.md.
# ---------------------------------------------------------------------------
DASHBOARD_DIR = ("dashboard", "magguu-dashboard")
DASHBOARD_URLS = {"mobile": "magguu-mobile", "tablet": "magguu-tablet"}
VIEW_TYPES = {None, "sections", "masonry", "panel", "sidebar"}
VIEW_KEYS = {
    "title", "path", "icon", "show_icon_and_title", "theme", "panel", "background",
    "visible", "subview", "back_path", "max_columns", "dense_section_placement",
    "top_margin", "type", "badges", "cards", "sections", "header", "footer", "sidebar",
}
SECTION_KEYS = {
    "type", "cards", "badges", "sections", "visibility", "disabled", "column_span",
    "row_span", "background", "theme", "title",
}
VIEW_PATH_PATTERN = re.compile(r"[a-z][a-z0-9_-]*")
# Built-in card types (home-assistant.io/dashboards/cards) plus the custom cards
# that are already documented as dependencies in README.md. New custom cards
# must be added here AND to the README on purpose (no silent new dependency).
BUILTIN_CARD_TYPES = {
    "alarm-panel", "area", "button", "calendar", "clock", "conditional", "distribution",
    "entities", "entity", "entity-filter", "gauge", "glance", "grid", "heading",
    "history-graph", "horizontal-stack", "humidifier", "light", "map", "markdown",
    "media-control", "picture", "picture-elements", "picture-entity", "picture-glance",
    "plant-status", "sensor", "shortcut", "statistic", "statistics-graph", "thermostat",
    "tile", "todo-list", "vertical-stack", "weather-forecast", "webpage",
}
ALLOWED_CUSTOM_CARDS = {
    "custom:button-card",
    "custom:mini-graph-card", "custom:mushroom-template-card",
    "custom:navbar-card", "custom:stack-in-card",
    "custom:auto-entities",
}
# Tile features listed on home-assistant.io/dashboards/features.
TILE_FEATURE_TYPES = {
    "alarm-modes", "bar-gauge", "button", "climate-fan-modes", "climate-hvac-modes",
    "climate-preset-modes", "climate-swing-modes", "climate-swing-horizontal-modes",
    "counter-actions", "cover-open-close", "cover-position", "cover-position-favorite",
    "cover-tilt", "cover-tilt-favorite", "cover-tilt-position", "date-set",
    "fan-direction", "fan-oscillate", "fan-preset-modes", "fan-speed",
    "humidifier-modes", "humidifier-toggle", "lawn-mower-commands", "light-brightness",
    "light-color-favorites", "light-color-temp", "light-effect", "lock-commands",
    "lock-open-door", "media-player-playback", "media-player-sound-mode",
    "media-player-source", "media-player-volume-buttons", "media-player-volume-slider",
    "numeric-input", "select-options", "target-humidity", "target-temperature",
    "timer-actions", "timer-presets", "toggle", "trend-graph", "update-actions",
    "vacuum-commands", "vacuum-fan-speed", "valve-open-close", "valve-position",
    "valve-position-favorite", "water-heater-operation-modes", "area-controls",
    "temperature-forecast", "precipitation-forecast",
}
HEADING_STYLES = {"title", "subtitle"}
HEADING_KEYS = {
    "type", "heading", "heading_style", "icon", "tap_action", "badges", "view_layout",
    "grid_options", "card_mod", "visibility",
}
HEADING_BADGE_TYPES = {"entity", "button"}
CARD_CONTAINER_KEYS = ("cards", "card")
THEME_MODES = {"light", "dark"}
MAG_TOKEN_PATTERN = re.compile(r"var\(--(mag-[a-z0-9-]+)")


def _resolve_include_dir(directory: Path, tag: str, root: Path, seen: tuple[Path, ...]) -> Any:
    files = sorted(
        p for p in directory.rglob("*")
        if p.is_file() and p.suffix.lower() in YAML_SUFFIXES
        and not any(part.startswith(".") for part in p.relative_to(directory).parts)
    )
    loaded = [(p, load_resolved(p, root, seen)) for p in files]
    if tag == "include_dir_list":
        return [doc for _, doc in loaded]
    if tag == "include_dir_named":
        return {p.stem: doc for p, doc in loaded}
    if tag == "include_dir_merge_list":
        merged: list[Any] = []
        for _, doc in loaded:
            merged.extend(doc if isinstance(doc, list) else [doc])
        return merged
    merged_named: dict[Any, Any] = {}
    for _, doc in loaded:
        if isinstance(doc, Mapping):
            merged_named.update(doc)
    return merged_named


def load_resolved(path: Path, root: Path, seen: tuple[Path, ...] = ()) -> Any:
    """Load YAML and replace `!include*` tags by the included content."""
    path = path.resolve()
    if path in seen:
        raise ValueError(f"zyklisches Include: {path.name}")
    if root.resolve() not in path.parents and path != root.resolve():
        raise ValueError(f"Include außerhalb des Repos: {path}")
    chain = (*seen, path)

    class _Loader(HomeAssistantLoader):
        pass

    def include(tag: str):
        def construct(loader: yaml.Loader, node: yaml.Node) -> Any:
            target = (path.parent / str(loader.construct_scalar(node)).strip()).resolve()
            if tag == "include":
                return load_resolved(target, root, chain)
            return _resolve_include_dir(target, tag, root, chain)
        return construct

    for tag in INCLUDE_TAGS:
        _Loader.add_constructor(f"!{tag}", include(tag))
    with path.open("r", encoding="utf-8") as handle:
        return yaml.load(handle, Loader=_Loader)


def _iter_cards(node: Any) -> Iterable[Mapping[str, Any]]:
    """Yield every card mapping below `node` (stacks, conditionals, sections)."""
    if isinstance(node, Mapping):
        if isinstance(node.get("type"), str) and (
            "entity" in node or "cards" in node or "card" in node or "heading" in node
            or node["type"] in BUILTIN_CARD_TYPES or node["type"].startswith("custom:")
        ):
            yield node
        for key in CARD_CONTAINER_KEYS + ("sections", "badges", "header", "footer"):
            if key in node:
                yield from _iter_cards(node[key])
    elif isinstance(node, list):
        for child in node:
            yield from _iter_cards(child)


def _dashboard_views(root: Path, device: str) -> tuple[list[Mapping[str, Any]], list[str]]:
    path = root.joinpath(*DASHBOARD_DIR, device, "dashboard.yaml")
    if not path.is_file():
        return [], []
    rel = path.relative_to(root)
    try:
        document = load_resolved(path, root)
    except Exception as exc:  # reported with context
        return [], [f"{rel}: Includes nicht auflösbar: {exc}"]
    views = document.get("views") if isinstance(document, Mapping) else None
    if not isinstance(views, list):
        return [], [f"{rel}: views muss eine Liste sein"]
    return [v for v in views if isinstance(v, Mapping)], []


def theme_definitions(root: Path) -> dict[str, Any]:
    themes: dict[str, Any] = {}
    themes_dir = root / "themes"
    for path in sorted(themes_dir.glob("*.yaml")) if themes_dir.is_dir() else []:
        document = load_yaml(path)
        if isinstance(document, Mapping):
            themes.update(document)
    return themes


def validate_themes(root: Path) -> list[str]:
    errors: list[str] = []
    for name, theme in theme_definitions(root).items():
        if not isinstance(theme, Mapping):
            errors.append(f"themes: Theme {name} muss eine Map sein")
            continue
        modes = theme.get("modes")
        if modes is None:
            continue
        if not isinstance(modes, Mapping) or not modes or set(modes) - THEME_MODES:
            errors.append(f"themes: {name}.modes darf nur {sorted(THEME_MODES)} enthalten")
            continue
        for mode, values in modes.items():
            if not isinstance(values, Mapping) or not values:
                errors.append(f"themes: {name}.modes.{mode} muss Variablen enthalten")
    return errors


def _theme_tokens(theme: Mapping[str, Any]) -> set[str]:
    tokens = {k for k in theme if k != "modes"}
    modes = theme.get("modes")
    for values in modes.values() if isinstance(modes, Mapping) else []:
        if isinstance(values, Mapping):
            tokens |= set(values)
    return tokens


def validate_dashboards(root: Path) -> list[str]:
    errors: list[str] = []
    themes = theme_definitions(root)
    for device, url in DASHBOARD_URLS.items():
        views, load_errors = _dashboard_views(root, device)
        errors.extend(load_errors)
        paths: dict[str, int] = {}
        for index, view in enumerate(views):
            where = f"{device}/view {index} ({view.get('path') or view.get('title')})"
            vpath = view.get("path")
            if not isinstance(vpath, str) or not VIEW_PATH_PATTERN.fullmatch(vpath):
                errors.append(f"{where}: path muss mit Buchstabe beginnen und nur a-z 0-9 _ - enthalten")
            elif vpath in paths:
                errors.append(f"{where}: doppelter View-Pfad {vpath}")
            else:
                paths[vpath] = index
            if not isinstance(view.get("title"), str) or not view.get("title"):
                errors.append(f"{where}: title fehlt")
            vtype = view.get("type")
            if vtype not in VIEW_TYPES:
                errors.append(f"{where}: unbekannter View-Typ {vtype!r}")
            for key in sorted(set(view) - VIEW_KEYS):
                errors.append(f"{where}: unbekannter View-Schlüssel {key}")
            theme = view.get("theme")
            if theme is not None and theme not in themes:
                errors.append(f"{where}: Theme {theme!r} existiert nicht in themes/")
            if vtype == "sections":
                if not isinstance(view.get("sections"), list) or not view["sections"]:
                    errors.append(f"{where}: sections-View braucht eine nicht leere sections-Liste")
                if "cards" in view:
                    errors.append(f"{where}: sections-View darf keine cards setzen")
                maxc = view.get("max_columns")
                if maxc is not None and (isinstance(maxc, bool) or not isinstance(maxc, int) or maxc < 1):
                    errors.append(f"{where}: max_columns muss eine ganze Zahl >= 1 sein")
                for s_index, section in enumerate(view.get("sections") or []):
                    swhere = f"{where}/section {s_index}"
                    if not isinstance(section, Mapping):
                        errors.append(f"{swhere}: Section muss eine Map sein")
                        continue
                    for key in sorted(set(section) - SECTION_KEYS):
                        errors.append(f"{swhere}: unbekannter Section-Schlüssel {key}")
                    if section.get("type", "grid") != "grid":
                        errors.append(f"{swhere}: Section-Typ muss grid sein")
                    if not isinstance(section.get("cards"), list) or not section["cards"]:
                        errors.append(f"{swhere}: Section braucht eine nicht leere cards-Liste")
                    span = section.get("column_span")
                    if span is not None and (isinstance(span, bool) or not isinstance(span, int) or span < 1):
                        errors.append(f"{swhere}: column_span muss eine ganze Zahl >= 1 sein")
                    # column_span > max_columns ist gewollt: HA begrenzt auf die sichtbare Spaltenzahl (hui-sections-view).
                    if "visibility" in section:
                        errors.extend(_validate_conditions(section["visibility"], f"{swhere}/visibility"))
                    for c_index, card in enumerate(section.get("cards") or []):
                        errors.extend(_validate_section_card_height(card, f"{swhere}/card {c_index}"))
            for card in _iter_cards(view):
                errors.extend(_validate_card(card, where))
        # Navigation targets inside this dashboard must exist.
        for index, view in enumerate(views):
            for target in _navigation_targets(view):
                prefix = f"/{url}/"
                if target.startswith("/magguu-") and not target.startswith(prefix):
                    errors.append(f"{device}: navigation_path {target} zeigt auf das andere Dashboard")
                elif target.startswith(prefix) and target[len(prefix):].split("/")[0] not in paths:
                    errors.append(f"{device}: navigation_path {target} zeigt auf keinen View")
            for route in _navbar_routes(view):
                if route not in paths:
                    errors.append(f"{device}: navbar-Route {route} zeigt auf keinen View")
    errors.extend(_validate_theme_tokens(root, themes))
    return sorted(set(errors))


def _validate_section_card_height(card: Any, where: str) -> list[str]:
    """Mushroom-Karten melden in Sections `rows: 1` und würden auf 56 px gekappt (hui-grid-section `fit-rows`)."""
    if not isinstance(card, Mapping):
        return []
    inner = card
    if card.get("type") == "conditional" and isinstance(card.get("card"), Mapping):
        inner = card["card"]
    if inner.get("type") != "custom:mushroom-template-card":
        return []
    rows = (card.get("grid_options") or {}).get("rows") if isinstance(card.get("grid_options"), Mapping) else None
    if rows != "auto":
        return [f"{where}: mushroom-template-card direkt in einer Section braucht grid_options.rows: auto (sonst auf 56 px gekappt)"]
    return []


# Visibility / conditional-card conditions (frontend `validate-condition.ts`; legacy shape = entity + state/state_not).
CONDITION_TYPES = {
    "state", "numeric_state", "screen", "user", "location", "time", "view_columns",
    "and", "or", "not", "template", "sun", "zone", "device",
}
GRID_OPTION_KEYS = {"columns", "rows", "min_columns", "max_columns", "min_rows", "max_rows"}


def _validate_conditions(conditions: Any, where: str) -> list[str]:
    errors: list[str] = []
    if isinstance(conditions, Mapping):
        conditions = [conditions]
    if not isinstance(conditions, list) or not conditions:
        return [f"{where}: Bedingungen müssen eine nicht leere Liste sein"]
    for cond in conditions:
        if not isinstance(cond, Mapping):
            errors.append(f"{where}: Bedingung muss eine Map sein")
            continue
        kind = cond.get("condition")
        if kind is None:
            if not ("entity" in cond and ("state" in cond or "state_not" in cond)):
                errors.append(f"{where}: Legacy-Bedingung braucht entity und state oder state_not")
        elif kind not in CONDITION_TYPES:
            errors.append(f"{where}: unbekannte Bedingung {kind!r}")
        elif kind == "state":
            if not ("entity" in cond or "entity_id" in cond) or not ("state" in cond or "state_not" in cond):
                errors.append(f"{where}: state-Bedingung braucht entity und state oder state_not")
        elif kind in {"and", "or", "not"}:
            errors.extend(_validate_conditions(cond.get("conditions"), where))
    return errors


def _validate_grid_options(options: Any, where: str) -> list[str]:
    if not isinstance(options, Mapping):
        return [f"{where}: grid_options muss eine Map sein"]
    errors = [f"{where}: grid_options kennt {key} nicht" for key in sorted(set(options) - GRID_OPTION_KEYS)]
    columns = options.get("columns")
    if columns is not None and columns != "full" and (
        isinstance(columns, bool) or not isinstance(columns, int) or not 1 <= columns <= 12
    ):
        errors.append(f"{where}: grid_options.columns muss 1-12 oder full sein")
    rows = options.get("rows")
    if rows is not None and rows != "auto" and (isinstance(rows, bool) or not isinstance(rows, int) or rows < 1):
        errors.append(f"{where}: grid_options.rows muss eine ganze Zahl >= 1 oder auto sein")
    return errors


def _validate_card(card: Mapping[str, Any], where: str) -> list[str]:
    errors: list[str] = []
    ctype = card.get("type")
    if "visibility" in card:
        errors.extend(_validate_conditions(card["visibility"], f"{where}: visibility"))
    if "grid_options" in card:
        errors.extend(_validate_grid_options(card["grid_options"], where))
    if ctype == "conditional":
        errors.extend(_validate_conditions(card.get("conditions"), f"{where}: conditional"))
        if not isinstance(card.get("card"), Mapping):
            errors.append(f"{where}: conditional braucht eine card")
    if not isinstance(ctype, str):
        return errors
    if ctype not in BUILTIN_CARD_TYPES and ctype not in ALLOWED_CUSTOM_CARDS:
        errors.append(
            f"{where}: Kartentyp {ctype} ist keine dokumentierte Abhängigkeit "
            "(neue Custom-Cards nur bewusst in validate.py + README ergänzen)"
        )
    if ctype == "tile":
        if not isinstance(card.get("entity"), str):
            errors.append(f"{where}: tile ohne entity")
        for feature in card.get("features") or []:
            ftype = feature.get("type") if isinstance(feature, Mapping) else None
            if ftype not in TILE_FEATURE_TYPES:
                errors.append(f"{where}: unbekanntes Tile-Feature {ftype!r}")
        position = card.get("features_position")
        if position is not None and position not in {"bottom", "inline"}:
            errors.append(f"{where}: features_position muss bottom oder inline sein")
    if ctype == "heading":
        for key in sorted(set(card) - HEADING_KEYS):
            errors.append(f"{where}: heading-Karte kennt {key} nicht")
        if not isinstance(card.get("heading"), str) or not card["heading"].strip():
            errors.append(f"{where}: heading-Karte braucht einen Text (heading)")
        style = card.get("heading_style")
        if style is not None and style not in HEADING_STYLES:
            errors.append(f"{where}: heading_style muss title oder subtitle sein")
        for badge in card.get("badges") or []:
            if not isinstance(badge, Mapping) or badge.get("type") not in HEADING_BADGE_TYPES:
                errors.append(f"{where}: heading-badges nur vom Typ entity oder button")
    return errors


def _walk(node: Any) -> Iterable[Any]:
    yield node
    if isinstance(node, Mapping):
        for child in node.values():
            yield from _walk(child)
    elif isinstance(node, list):
        for child in node:
            yield from _walk(child)


def _navigation_targets(view: Any) -> Iterable[str]:
    for node in _walk(view):
        if isinstance(node, Mapping) and isinstance(node.get("navigation_path"), str):
            yield node["navigation_path"]


def _navbar_routes(view: Any) -> Iterable[str]:
    for node in _walk(view):
        if isinstance(node, Mapping) and node.get("type") == "custom:navbar-card":
            for route in node.get("routes") or []:
                url = route.get("url") if isinstance(route, Mapping) else None
                if isinstance(url, str) and not url.startswith(("/", "http")):
                    yield url


def _validate_theme_tokens(root: Path, themes: Mapping[str, Any]) -> list[str]:
    """Every `var(--mag-*)` used in dashboards/packages must exist in each used theme."""
    if not themes:
        return []
    used: set[str] = set()
    for path in yaml_files(root / DASHBOARD_DIR[0]) if (root / DASHBOARD_DIR[0]).is_dir() else []:
        used |= set(MAG_TOKEN_PATTERN.findall(path.read_text(encoding="utf-8")))
    errors = []
    for name, theme in themes.items():
        if not isinstance(theme, Mapping):
            continue
        for token in sorted(used - _theme_tokens(theme)):
            errors.append(f"themes: Theme {name} definiert --{token} nicht (in Dashboards verwendet)")
    return errors



def validate_repository(root: Path = ROOT) -> tuple[int, list[str]]:
    paths = yaml_files(root)
    documents, errors = validate_yaml(paths, root)
    errors.extend(validate_includes(paths, root))

    documentation_path = root / "docs" / "entities.md"
    if documentation_path.is_file():
        errors.extend(validate_entities(documents, documentation_path, root))
    else:
        errors.append("docs/entities.md fehlt")

    errors.extend(validate_version(root))
    errors.extend(validate_button_card_js(root))
    errors.extend(validate_shell_commands(documents, root))
    errors.extend(validate_updater(root))
    errors.extend(validate_update_script(documents, root))
    errors.extend(validate_update_hint(root))
    errors.extend(validate_themes(root))
    errors.extend(validate_dashboards(root))
    return len(paths), errors


def main() -> int:
    file_count, errors = validate_repository()
    if errors:
        print("Dashboard-Prüfung fehlgeschlagen:")
        print("\n".join(f"- {error}" for error in errors))
        return 1

    print(
        f"Dashboard-Prüfung erfolgreich: {file_count} YAML-Dateien, "
        "Includes und Entitätsreferenzen"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
