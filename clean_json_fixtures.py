import argparse
import hashlib
import hmac
import json
import sys
from pathlib import Path


def reject_constant(value):
    raise ValueError(f"Non-JSON number: {value}")


def pairs(items):
    obj = {}
    for key, value in items:
        if key in obj:
            raise ValueError(f"Duplicate JSON key: {key!r}")
        obj[key] = value
    return obj


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=pairs, parse_constant=reject_constant)


def transform(data, rule, key, path="$"):
    if isinstance(rule, dict):
        if not isinstance(data, dict):
            raise ValueError(f"{path}: expected an object")
        return {k: transform(data[k], v, key, f"{path}.{k}") for k, v in rule.items() if k in data}
    if isinstance(rule, list) and len(rule) == 1:
        if not isinstance(data, list):
            raise ValueError(f"{path}: expected an array")
        return [transform(item, rule[0], key, f"{path}[{i}]") for i, item in enumerate(data)]
    if rule not in ("keep", "name", "email", "id", "redact"):
        raise ValueError(f"{path}: invalid rule")
    if rule == "redact":
        return "[redacted]"
    if isinstance(data, (dict, list)):
        raise ValueError(f"{path}: select object fields explicitly")
    if rule == "keep" or data is None:
        return data
    if not isinstance(data, (str, int)) or isinstance(data, bool):
        raise ValueError(f"{path}: mask requires a string or integer")
    raw = json.dumps(data, ensure_ascii=True).encode("ascii")
    digest = hmac.new(key, rule.encode("ascii") + b"\0" + raw, hashlib.sha256).hexdigest()[:20]
    if rule == "email":
        return f"person-{digest}@example.invalid"
    if rule == "name":
        return f"Person {digest}"
    return f"id_{digest}"


def validate(rule):
    if isinstance(rule, dict):
        for value in rule.values():
            validate(value)
    elif isinstance(rule, list) and len(rule) == 1:
        validate(rule[0])
    elif rule not in ("keep", "name", "email", "id", "redact"):
        raise ValueError("Schema contains an invalid rule")


def main():
    cli = argparse.ArgumentParser(description="Produce a local fixture by projecting and masking selected JSON fields.")
    cli.add_argument("input", type=Path)
    cli.add_argument("schema", type=Path)
    cli.add_argument("--key-file", required=True, type=Path)
    cli.add_argument("--output", required=True, type=Path)
    args = cli.parse_args()
    try:
        key = args.key_file.read_bytes()
        if len(key) < 32:
            raise ValueError("Key file must contain at least 32 bytes")
        rule = load(args.schema)
        if not isinstance(rule, (dict, list)):
            raise ValueError("The top-level schema must be an object or array")
        validate(rule)
        result = transform(load(args.input), rule, key)
        content = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        with args.output.open("x", encoding="utf-8", newline="\n") as f:
            f.write(content)
        return 0
    except (OSError, UnicodeError, ValueError, RecursionError) as error:
        print(f"clean-json-fixtures: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
