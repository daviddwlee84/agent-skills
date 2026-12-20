#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["jsonschema==4.25.1"]
# ///
"""Search, show, validate, summarise and draft records of a repository context catalog.

The catalog is a directory (default `context/`) of one-record-per-file JSON:
entities/, relations/, observations/, evidence/ plus the repository's own
schema.json. Kinds, predicates and endpoint rules come from that schema, not
from this script. The script never opens network connections, never runs a
recorded evidence command and only writes a file for `intake --write`.

Exit codes: 0 ok; 1 invalid catalog, no match or usage error; 2 ambiguous name.
"""

from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import sys
import unicodedata

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import SchemaError

COLLECTIONS = {
    "entities": "entity",
    "relations": "relation",
    "evidence": "evidence",
    "observations": "observation",
}
ID_PATTERN = re.compile(r"^[a-z][a-z0-9-]*\.[a-z0-9][a-z0-9.-]*$")
FORMATS = FormatChecker()


@FORMATS.checks("date", raises=ValueError)
def valid_date(value: object) -> bool:
    if not isinstance(value, str):
        return True
    return (
        bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", value))
        and date.fromisoformat(value).isoformat() == value
    )


@FORMATS.checks("date-time", raises=ValueError)
def valid_datetime(value: object) -> bool:
    if not isinstance(value, str):
        return True
    return (
        bool(
            re.fullmatch(
                r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})",
                value,
            )
        )
        and datetime.fromisoformat(value.replace("Z", "+00:00")).tzinfo is not None
    )


class CatalogError(ValueError):
    pass


def unique_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise CatalogError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def reject_constant(value: str) -> None:
    raise CatalogError(f"non-finite JSON value: {value}")


def read_json(path: Path) -> dict:
    try:
        result = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=unique_object,
            parse_constant=reject_constant,
        )
    except (OSError, ValueError) as error:
        raise CatalogError(f"{path}: {error}") from error
    if not isinstance(result, dict):
        raise CatalogError(f"{path}: expected a JSON object")
    return result


def normalized(value: str) -> str:
    return unicodedata.normalize("NFKC", value).casefold()


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def local_path(root: Path, value: str) -> Path:
    path = Path(value)
    if path.is_absolute() or ".." in path.parts or "\\" in value:
        raise CatalogError(f"expected a repository-relative path: {value}")
    resolved = (root / path).resolve()
    if not resolved.is_relative_to(root.resolve()):
        raise CatalogError(f"path escapes repository: {value}")
    return resolved


def reject_external_refs(value: object) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "$ref" and (not isinstance(item, str) or not item.startswith("#/")):
                raise CatalogError(
                    "catalog schema must use local $ref values; validation never fetches schemas"
                )
            reject_external_refs(item)
    elif isinstance(value, list):
        for item in value:
            reject_external_refs(item)


def find_root(start: Path, directory: str) -> Path:
    """Nearest ancestor holding <directory>/schema.json."""
    for candidate in [start, *start.parents]:
        if (candidate / directory / "schema.json").is_file():
            return candidate
    raise CatalogError(
        f"no {directory}/schema.json in {start} or its parents; pass --root or run `init`"
    )


class Catalog:
    def __init__(self, root: Path, directory: str = "context", alias_properties: list[str] | None = None):
        self.root = root.resolve()
        self.directory = self.root / directory
        self.dirname = directory
        self.schema = read_json(self.directory / "schema.json")
        reject_external_refs(self.schema)
        Draft202012Validator.check_schema(self.schema)
        if alias_properties is None:
            alias_properties = list(self.schema.get("x-alias-properties", []))
        self.alias_properties = alias_properties
        self.records: dict[str, dict] = {}
        self.paths: dict[str, str] = {}
        self.errors: list[str] = []
        self.warnings: list[str] = []
        for collection, record_type in COLLECTIONS.items():
            folder = self.directory / collection
            if not folder.is_dir():
                self.errors.append(f"missing collection: {directory}/{collection}")
                continue
            validator = Draft202012Validator(
                {"$ref": f"#/$defs/{record_type}", "$defs": self.schema["$defs"]},
                format_checker=FORMATS,
            )
            for path in sorted(folder.glob("*.json")):
                rel = str(path.relative_to(self.root))
                try:
                    record = read_json(path)
                except CatalogError as error:
                    self.errors.append(str(error))
                    continue
                issues = list(validator.iter_errors(record))
                if issues:
                    for issue in issues:
                        field = ".".join(map(str, issue.absolute_path)) or "record"
                        self.errors.append(f"{rel}: {field}: {issue.message}")
                    continue
                identity = record["id"]
                if path.stem != identity:
                    self.errors.append(f"{rel}: filename must equal record ID {identity}")
                if identity in self.records:
                    self.errors.append(f"duplicate ID: {identity}")
                    continue
                prefix = record.get("kind", record_type)
                if not identity.startswith(prefix + "."):
                    self.errors.append(f"{rel}: ID must start with {prefix}.")
                self.records[identity] = record
                self.paths[identity] = rel
        self.entities = {k: r for k, r in self.records.items() if r["record_type"] == "entity"}
        self.relations = [r for r in self.records.values() if r["record_type"] == "relation"]
        self.observations = [r for r in self.records.values() if r["record_type"] == "observation"]

    # ---------------------------------------------------------------- validate
    def validate(self) -> dict:
        # Schema-invalid records are not safe inputs to semantic checks.
        if not self.errors:
            self._validate_graph()
        return {
            "valid": not self.errors,
            "counts": {
                kind: sum(r["record_type"] == kind for r in self.records.values())
                for kind in COLLECTIONS.values()
            },
            "errors": self.errors,
            "warnings": self.warnings,
        }

    def _endpoint_rules(self) -> dict | None:
        predicate = self.schema["$defs"]["relation"]["properties"].get("predicate", {})
        endpoints = predicate.get("x-endpoints")
        if endpoints is None:
            return None
        if "enum" in predicate and set(endpoints) != set(predicate["enum"]):
            self.errors.append("schema relationship enum and endpoint rules differ")
        return endpoints

    def _validate_graph(self) -> None:
        endpoints = self._endpoint_rules()
        edges = set()
        aliases: dict[str, set[str]] = {}
        for record in self.records.values():
            identity = record["id"]
            for ref in record.get("evidence", []):
                if self.records.get(ref, {}).get("record_type") != "evidence":
                    self.errors.append(f"{identity}: missing evidence {ref}")
            source = record.get("source") if record["record_type"] == "evidence" else None
            if isinstance(source, dict) and source.get("kind") == "file" and "path" in source:
                try:
                    if not local_path(self.root, source["path"]).is_file():
                        self.errors.append(f"{identity}: evidence file is missing: {source['path']}")
                except CatalogError as error:
                    self.errors.append(f"{identity}: {error}")
            if record["record_type"] == "entity":
                for alias in self.names(record):
                    aliases.setdefault(normalized(alias), set()).add(identity)
            if record["record_type"] == "relation":
                edge = (record["from"], record["predicate"], record["to"])
                if edge in edges:
                    self.errors.append(f"{identity}: duplicate relationship {edge}")
                edges.add(edge)
                if record["from"] == record["to"]:
                    self.errors.append(f"{identity}: self relationship is not allowed")
                for direction in ("from", "to"):
                    entity = self.entities.get(record[direction])
                    if entity is None:
                        self.errors.append(f"{identity}: missing entity {record[direction]}")
                    elif endpoints is not None:
                        allowed = endpoints.get(record["predicate"], {}).get(direction, [])
                        if entity["kind"] not in allowed:
                            self.errors.append(
                                f"{identity}: illegal {direction} kind {entity['kind']} for {record['predicate']}"
                            )
            if record["record_type"] == "observation":
                for subject in record["subject_ids"]:
                    if subject not in self.entities:
                        self.errors.append(f"{identity}: missing subject {subject}")
                window = record.get("time_range")
                if window and parse_time(window["start"]) > parse_time(window["end"]):
                    self.errors.append(f"{identity}: time range ends before it starts")
                if "superseded_by" in record:
                    successor = self.records.get(record["superseded_by"])
                    if successor is None or successor["record_type"] != "observation":
                        self.errors.append(f"{identity}: missing successor observation")
                    elif (successor["topic"], sorted(successor["subject_ids"])) != (
                        record["topic"],
                        sorted(record["subject_ids"]),
                    ):
                        self.errors.append(
                            f"{identity}: successor must concern the same topic and subjects"
                        )
        for alias, identities in aliases.items():
            if len(identities) > 1:
                self.warnings.append(
                    f"ambiguous alias {alias}: {', '.join(sorted(identities))}; use a stable ID"
                )
        for item in self.observations:
            seen = set()
            cursor = item
            while cursor and "superseded_by" in cursor:
                if cursor["id"] in seen:
                    self.errors.append(f"{item['id']}: supersession cycle")
                    break
                seen.add(cursor["id"])
                cursor = self.records.get(cursor["superseded_by"])

    # ------------------------------------------------------------------ recall
    def names(self, entity: dict) -> list[str]:
        extra = []
        for key in self.alias_properties:
            value = entity.get("properties", {}).get(key, [])
            if isinstance(value, dict):  # e.g. viewpoint -> alias maps
                value = list(value.values())
            extra.extend(value if isinstance(value, list) else [value])
        return [entity["id"], entity["name"], *entity.get("aliases", []), *map(str, extra)]

    def resolve(self, query: str) -> list[dict]:
        if query in self.entities:
            return [self.entities[query]]
        key = normalized(query)
        return [
            item
            for item in self.entities.values()
            if any(key == normalized(name) for name in self.names(item))
        ]

    def search(self, query: str, record_type: str | None = None) -> list[dict]:
        key = normalized(query)
        return [
            {
                "id": item["id"],
                "record_type": item["record_type"],
                "label": item.get("name", item.get("title", item.get("description", ""))),
                "status": item.get("status"),
                "date": item.get("observed_on", item.get("collected_on", item.get("reviewed_on"))),
                "path": self.paths[item["id"]],
            }
            for item in self.records.values()
            if (record_type is None or item["record_type"] == record_type)
            and key in normalized(json.dumps(item, ensure_ascii=False))
        ]

    def show(self, identity: str, depth: int, since: str | None = None) -> dict:
        visited = {identity}
        frontier = {identity}
        for _ in range(depth):
            next_ids = set()
            for edge in self.relations:
                if edge["from"] in frontier or edge["to"] in frontier:
                    next_ids.update((edge["from"], edge["to"]))
            frontier = next_ids - visited
            visited.update(frontier)
        entities = [self.entities[key] for key in sorted(visited)]
        edges = [e for e in self.relations if e["from"] in visited and e["to"] in visited]
        observations = sorted(
            (
                item
                for item in self.observations
                if visited.intersection(item["subject_ids"])
                and (since is None or item["observed_on"] >= since)
            ),
            key=lambda item: item["observed_on"],
        )
        evidence_ids = {
            ref for item in [*entities, *edges, *observations] for ref in item.get("evidence", [])
        }
        evidence = [self.records[key] for key in sorted(evidence_ids) if key in self.records]
        return {
            "root": identity,
            "depth": depth,
            "entities": entities,
            "relations": edges,
            "observations": observations,
            "evidence": evidence,
            "paths": {
                item["id"]: self.paths[item["id"]]
                for item in [*entities, *edges, *observations, *evidence]
            },
        }

    # ------------------------------------------------------------------- stats
    def stats(self, today: date, stale_days: int, hypothesis_days: int) -> dict:
        by_status: dict[str, int] = {}
        by_month: dict[str, int] = {}
        open_hypotheses = []
        superseded = 0
        for item in self.observations:
            by_status[item["status"]] = by_status.get(item["status"], 0) + 1
            by_month[item["observed_on"][:7]] = by_month.get(item["observed_on"][:7], 0) + 1
            if "superseded_by" in item:
                superseded += 1
            elif item["status"] == "hypothesis" and date.fromisoformat(
                item["observed_on"]
            ) < today - timedelta(days=hypothesis_days):
                open_hypotheses.append(item["id"])
        stale = sorted(
            item["id"]
            for item in [*self.entities.values(), *self.relations]
            if "reviewed_on" in item
            and date.fromisoformat(item["reviewed_on"]) < today - timedelta(days=stale_days)
        )
        by_kind: dict[str, int] = {}
        for item in self.entities.values():
            by_kind[item["kind"]] = by_kind.get(item["kind"], 0) + 1
        cited = {ref for item in self.records.values() for ref in item.get("evidence", [])}
        orphan_evidence = sorted(
            key
            for key, item in self.records.items()
            if item["record_type"] == "evidence" and key not in cited
        )
        return {
            "as_of": today.isoformat(),
            "counts": {kind: sum(r["record_type"] == kind for r in self.records.values()) for kind in COLLECTIONS.values()},
            "entities_by_kind": dict(sorted(by_kind.items())),
            "observations_by_status": dict(sorted(by_status.items())),
            "observations_by_month": dict(sorted(by_month.items())),
            "superseded_observations": superseded,
            f"open_hypotheses_older_than_{hypothesis_days}d": sorted(open_hypotheses),
            f"stale_reviews_older_than_{stale_days}d": stale,
            "uncited_evidence": orphan_evidence,
        }


def show_text(result: dict) -> str:
    lines = [
        f"{result['root']} (relationship depth {result['depth']}; observations are dated, not live checks)"
    ]
    for entity in result["entities"]:
        lines.append(f"\n{entity['id']} — {entity['name']} [{entity['kind']}; reviewed {entity.get('reviewed_on', '?')}]")
        lines.append(f"  {entity.get('description', '')}")
        if entity.get("properties"):
            lines.append(f"  properties: {json.dumps(entity['properties'], ensure_ascii=False)}")
    lines.append("\nRelationships:")
    for edge in result["relations"]:
        lines.append(f"  {edge['from']} --{edge['predicate']}--> {edge['to']} [{edge['id']}]")
    lines.append("\nObservations (oldest first, including history and hypotheses):")
    for item in result["observations"]:
        state = f"{item['status']}; {item.get('observed_at', item['observed_on'])}"
        if "superseded_by" in item:
            state += f"; superseded by {item['superseded_by']}"
        lines.append(f"  {item['id']} [{state}] {item['summary']}")
    lines.append("\nEvidence (recorded sources; commands are never executed):")
    for item in result["evidence"]:
        kind = item.get("source", {}).get("kind", "?")
        lines.append(f"  {item['id']} [{item.get('collected_on', '?')}; {kind}] {item.get('title', '')}")
    return "\n".join(lines)


# ------------------------------------------------------------------ intake
FRONT_MATTER = re.compile(r"\A---\n(.*?)\n---\n?", re.S)


def slug(value: str) -> str:
    text = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return text[:48].strip("-") or "note"


def parse_summary(text: str) -> tuple[dict, str]:
    """Split optional `key: value` front matter from a Markdown summary."""
    meta: dict[str, str] = {}
    match = FRONT_MATTER.match(text)
    if match:
        for line in match.group(1).splitlines():
            if ":" in line and not line.startswith((" ", "#")):
                key, value = line.split(":", 1)
                meta[key.strip()] = value.strip().strip("\"'")
        text = text[match.end():]
    return meta, text.strip()


def section(body: str, names: tuple[str, ...]) -> list[str]:
    """Bullet items under the first heading whose text matches one of names."""
    items: list[str] = []
    active = False
    for line in body.splitlines():
        heading = re.match(r"^#{1,6}\s+(.*)$", line)
        if heading:
            active = normalized(heading.group(1)).strip() in names
            continue
        bullet = re.match(r"^\s*(?:[-*+]|\d+[.)])\s+(?:\[[ xX]\]\s+)?(.*\S)", line)
        if active and bullet:
            items.append(bullet.group(1))
    return items


def draft_records(args: argparse.Namespace, text: str, today: date) -> list[dict]:
    meta, body = parse_summary(text)
    title = args.title or meta.get("title") or next(
        (re.sub(r"^#+\s*", "", line) for line in body.splitlines() if line.startswith("#")),
        "Untitled summary",
    )
    observed_on = args.observed_on or (meta.get("date") or meta.get("recorded_at") or today.isoformat())[:10]
    date.fromisoformat(observed_on)
    source_kind, _, source_ref = args.source.partition(":")
    if not source_ref:
        raise CatalogError("--source must be <kind>:<reference>, e.g. meeting:plaud/<entry-id>")
    decisions = section(body, ("decisions", "decision", "決策", "决策", "結論", "结论"))
    actions = section(body, ("action items", "actions", "todo", "next steps", "待辦", "待办", "行動項目"))
    summary = args.summary or (
        "; ".join(decisions)[:600] if decisions else " ".join(body.split())[:600]
    )
    stem = f"{slug(title)}-{observed_on.replace('-', '')}"
    evidence_id = f"evidence.{stem}"
    evidence = {
        "$schema": "../schema.json",
        "schema_version": 1,
        "id": evidence_id,
        "record_type": "evidence",
        "title": title,
        "collected_on": today.isoformat(),
        "source": {"kind": source_kind, "ref": source_ref},
        "data": {"decisions": decisions, "action_items": actions},
    }
    if args.excerpt:
        evidence["data"]["excerpt"] = " ".join(body.split())[: args.excerpt]
    observation = {
        "$schema": "../schema.json",
        "schema_version": 1,
        "id": f"observation.{stem}",
        "record_type": "observation",
        "title": title,
        "topic": args.topic,
        "subject_ids": args.subject,
        "status": args.status,
        "observed_on": observed_on,
        "summary": summary,
        "values": {"decision_count": len(decisions), "action_item_count": len(actions)},
        "evidence": [evidence_id],
    }
    return [evidence, observation]


def write_drafts(catalog: Catalog, drafts: list[dict], force: bool) -> list[str]:
    folders = {"evidence": "evidence", "observation": "observations"}
    written = []
    for record in drafts:
        path = catalog.directory / folders[record["record_type"]] / f"{record['id']}.json"
        if path.exists() and not force:
            raise CatalogError(f"{path} exists; pass --force to overwrite")
        path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        written.append(str(path.relative_to(catalog.root)))
    return written


def check_drafts(catalog: Catalog, drafts: list[dict]) -> list[str]:
    problems = []
    for record in drafts:
        validator = Draft202012Validator(
            {"$ref": f"#/$defs/{record['record_type']}", "$defs": catalog.schema["$defs"]},
            format_checker=FORMATS,
        )
        for issue in validator.iter_errors(record):
            field = ".".join(map(str, issue.absolute_path)) or "record"
            problems.append(f"{record['id']}: {field}: {issue.message}")
        if record["id"] in catalog.records:
            problems.append(f"{record['id']}: ID already exists")
    for subject in drafts[-1]["subject_ids"]:
        if subject not in catalog.entities:
            problems.append(f"unknown subject {subject}; search for its stable ID first")
    return problems


# -------------------------------------------------------------------- init
def init_catalog(root: Path, directory: str, schema_source: Path, dry_run: bool) -> dict:
    target = root / directory
    planned = [str(target / "schema.json"), *(str(target / name / ".gitkeep") for name in COLLECTIONS)]
    if (target / "schema.json").exists():
        raise CatalogError(f"{target}/schema.json already exists; refusing to overwrite")
    if not dry_run:
        for name in COLLECTIONS:
            (target / name).mkdir(parents=True, exist_ok=True)
            (target / name / ".gitkeep").touch()
        (target / "schema.json").write_text(schema_source.read_text(encoding="utf-8"), encoding="utf-8")
    return {"dry_run": dry_run, "files": planned}


# -------------------------------------------------------------------- main
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--root", type=Path, help="repository root (default: nearest ancestor with <dir>/schema.json, or $CONTEXT_CATALOG_ROOT)")
    parser.add_argument("--dir", default="context", help="catalog directory under the root (default: context)")
    parser.add_argument(
        "--alias-property",
        action="append",
        help="entity property whose values also resolve names (repeatable; default: schema x-alias-properties)",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    init = commands.add_parser("init", help="create an empty catalog with the starter schema")
    init.add_argument("--schema", type=Path, default=Path(__file__).resolve().parents[1] / "assets" / "schema.starter.json")
    init.add_argument("--dry-run", action="store_true")

    validate = commands.add_parser("validate", help="schema plus graph checks; exit 1 when invalid")
    validate.add_argument("--json", action="store_true")

    search = commands.add_parser("search", help="substring search over every record")
    search.add_argument("query")
    search.add_argument("--type", choices=sorted(COLLECTIONS.values()))
    search.add_argument("--json", action="store_true")

    show = commands.add_parser("show", help="an entity and its neighbourhood, observations and evidence")
    show.add_argument("query")
    show.add_argument("--depth", type=int, choices=range(7), default=2)
    show.add_argument("--since", help="only observations on or after YYYY-MM-DD")
    show.add_argument("--json", action="store_true")

    stats = commands.add_parser("stats", help="growth and hygiene summary (JSON)")
    stats.add_argument("--today", help="reference date YYYY-MM-DD (default: today, UTC)")
    stats.add_argument("--stale-days", type=int, default=90)
    stats.add_argument("--hypothesis-days", type=int, default=30)

    intake = commands.add_parser(
        "intake",
        help="draft evidence+observation from a Markdown summary (meeting/chat/tracker); prints unless --write",
    )
    intake.add_argument("file", type=Path, help="Markdown summary; '-' reads stdin")
    intake.add_argument("--source", required=True, help="<kind>:<reference>, e.g. meeting:plaud/<entry-id> or chat:slack/<permalink>")
    intake.add_argument("--subject", action="append", required=True, help="stable entity ID (repeatable)")
    intake.add_argument("--topic", required=True)
    intake.add_argument("--status", choices=["reported", "hypothesis", "confirmed"], default="reported")
    intake.add_argument("--title")
    intake.add_argument("--summary", help="override the derived summary")
    intake.add_argument("--observed-on", help="YYYY-MM-DD (default: front matter date, else today)")
    intake.add_argument("--excerpt", type=int, default=0, help="keep at most N characters of the body in evidence (default 0: none)")
    intake.add_argument("--write", action="store_true", help="write the drafts into the catalog")
    intake.add_argument("--force", action="store_true", help="overwrite existing draft files")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.root:
            root = args.root
        elif os.environ.get("CONTEXT_CATALOG_ROOT"):
            root = Path(os.environ["CONTEXT_CATALOG_ROOT"])
        elif args.command == "init":
            root = Path.cwd()
        else:
            root = find_root(Path.cwd(), args.dir)
        if args.command == "init":
            print(json.dumps(init_catalog(root.resolve(), args.dir, args.schema, args.dry_run), indent=2))
            return 0
        catalog = Catalog(root, args.dir, args.alias_property)
        validation = catalog.validate()
        if args.command == "validate" or not validation["valid"]:
            if args.command == "validate" and not getattr(args, "json", False) and validation["valid"]:
                counts = ", ".join(f"{v} {k}" for k, v in validation["counts"].items())
                print(f"valid: {counts}; {len(validation['warnings'])} warning(s)")
                for warning in validation["warnings"]:
                    print(f"  warning: {warning}")
            else:
                print(json.dumps(validation, ensure_ascii=False, indent=2))
            return 0 if validation["valid"] else 1
        if args.command == "stats":
            today = date.fromisoformat(args.today) if args.today else datetime.now(timezone.utc).date()
            print(json.dumps(catalog.stats(today, args.stale_days, args.hypothesis_days), ensure_ascii=False, indent=2))
            return 0
        if args.command == "search":
            results = catalog.search(args.query, args.type)
            if args.json:
                print(json.dumps(results, ensure_ascii=False, indent=2))
            else:
                print(
                    "\n".join(
                        f"{r['id']} [{r['record_type']}{'; ' + r['status'] if r['status'] else ''}; {r['date']}] {r['label']} — {r['path']}"
                        for r in results
                    )
                    or "No matches."
                )
            return 0 if results else 1
        if args.command == "intake":
            text = sys.stdin.read() if str(args.file) == "-" else args.file.read_text(encoding="utf-8")
            today = datetime.now(timezone.utc).date()
            drafts = draft_records(args, text, today)
            problems = check_drafts(catalog, drafts)
            if problems:
                print(json.dumps({"valid": False, "errors": problems, "drafts": drafts}, ensure_ascii=False, indent=2))
                return 1
            if args.write:
                print(json.dumps({"written": write_drafts(catalog, drafts, args.force)}, indent=2))
            else:
                print(json.dumps(drafts, ensure_ascii=False, indent=2))
            return 0
        matches = catalog.resolve(args.query)
        if len(matches) != 1:
            print(
                json.dumps(
                    {
                        "error": "ambiguous name" if matches else "entity not found; try search",
                        "query": args.query,
                        "candidates": [{"id": m["id"], "name": m["name"]} for m in matches],
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 2 if matches else 1
        result = catalog.show(matches[0]["id"], args.depth, args.since)
        print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else show_text(result))
        return 0
    except (CatalogError, OSError, SchemaError, ValueError) as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
