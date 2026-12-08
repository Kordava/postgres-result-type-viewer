"""PostgreSQL Result Type Viewer."""
import argparse
import json
import sys
from pathlib import Path
import struct
from datetime import datetime, timedelta, timezone


def numeric(raw):
    """Decode a finite PostgreSQL numeric while retaining its declared scale."""
    count, weight, sign, scale = struct.unpack("!hhHH", raw[:8])
    if not 0 <= count <= 16384 or abs(weight) > 16384 or scale > 16383 or sign not in (0, 0x4000):
        raise ValueError("unsupported numeric header")
    digits = struct.unpack(f"!{count}H", raw[8:])
    if any(digit >= 10000 for digit in digits):
        raise ValueError("out-of-range numeric digit")
    groups = {weight - i: digit for i, digit in enumerate(digits)}
    integer = "".join(f"{groups.get(i, 0):04d}" for i in range(max(0, weight), -1, -1)).lstrip("0") or "0"
    fraction = "".join(f"{groups.get(-i, 0):04d}" for i in range(1, (scale + 3) // 4 + 1))[:scale]
    return ("-" if sign else "") + integer + ("." + fraction if scale else "")


def text_array(raw):
    """Decode a one-dimensional array of text and null values."""
    dimensions, has_null, oid = struct.unpack("!iii", raw[:12])
    if dimensions not in (0, 1) or has_null not in (0, 1) or oid != 25:
        raise ValueError("unsupported array header")
    if dimensions == 0 and len(raw) == 12:
        return []
    if dimensions == 0:
        raise ValueError("trailing bytes in empty array")
    count, _ = struct.unpack("!ii", raw[12:20])
    if not 0 <= count <= (len(raw) - 20) // 4:
        raise ValueError("invalid array count")
    result, cursor = [], 20
    for _ in range(count):
        size, = struct.unpack_from("!i", raw, cursor)
        cursor += 4
        if size == -1 and has_null:
            result.append(None)
            continue
        if size < 0 or cursor + size > len(raw):
            raise ValueError("invalid array item size")
        result.append(raw[cursor:cursor + size].decode("utf-8"))
        cursor += size
    if cursor != len(raw):
        raise ValueError("trailing bytes in array")
    return result


def timestamptz(raw):
    """Render a binary timestamp with time zone in ISO UTC."""
    micros, = struct.unpack("!q", raw)
    stamp = datetime(2000, 1, 1, tzinfo=timezone.utc) + timedelta(microseconds=micros)
    return stamp.isoformat(timespec="microseconds").replace("+00:00", "Z")


def run(fields):
    """Decode each named field through its declared wire type."""
    decoders = {"numeric": numeric, "text[]": text_array, "timestamptz": timestamptz}
    output = {}
    for field in fields:
        name = field["name"]
        if name in output:
            raise ValueError(f"duplicate field name: {name}")
        try:
            output[name] = decoders[field["type"]](bytes.fromhex(field["hex"]))
        except (ValueError, struct.error, OverflowError, KeyError) as error:
            raise ValueError(f"{name}: damaged or unsupported data ({error})") from error
    return output


def main():
    """Read one JSON scenario and print its result."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        result = run(json.loads(args.input.read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(error, file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0
