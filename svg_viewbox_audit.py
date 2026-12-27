"""Offline SVG root and canvas geometry validator."""
from __future__ import annotations
import argparse
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from pathlib import Path

NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
NUMBER_RE = re.compile(rf"^{NUMBER}$")
LENGTH_RE = re.compile(rf"^({NUMBER})(px|cm|mm|in|pt|pc|em|ex|%)?$", re.IGNORECASE)
SVG_WSP = " \t\r\n\f"
VIEWBOX_SEPARATOR_RE = re.compile(r"[ \t\r\n\f,]+")
REPEATED_COMMA_RE = re.compile(r",[ \t\r\n\f]*,")

@dataclass
class Report:
    path: str
    valid_xml: bool
    root_is_svg: bool
    viewbox: tuple[float, float, float, float] | None
    width_present: bool
    height_present: bool
    issues: list[str]

def _parse_viewbox(value: str):
    stripped = value.strip(SVG_WSP)
    if not stripped or stripped.startswith(',') or stripped.endswith(',') or REPEATED_COMMA_RE.search(stripped):
        return None
    parts = VIEWBOX_SEPARATOR_RE.split(stripped)
    if len(parts) != 4 or any(not NUMBER_RE.fullmatch(part) for part in parts):
        return None
    values = tuple(float(part) for part in parts)
    if not all(math.isfinite(value) for value in values):
        return None
    return values

def _valid_length(value: str) -> bool:
    match = LENGTH_RE.fullmatch(value.strip())
    if not match:
        return False
    try:
        number = float(match.group(1))
    except ValueError:
        return False
    return math.isfinite(number) and number > 0

def audit_text(text: str, path: str = '<input>') -> Report:
    issues: list[str] = []
    if re.search(r'<!\s*(?:DOCTYPE|ENTITY)\b', text, re.IGNORECASE):
        return Report(path, False, False, None, False, False, ['dtd_not_supported'])
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        return Report(path, False, False, None, False, False, ['invalid_xml'])
    root_is_svg = root.tag.rsplit('}', 1)[-1] == 'svg'
    if not root_is_svg:
        issues.append('root_not_svg')
    viewbox = None
    if 'viewBox' not in root.attrib:
        issues.append('missing_viewbox')
    else:
        viewbox = _parse_viewbox(root.attrib['viewBox'])
        if viewbox is None:
            issues.append('invalid_viewbox')
        elif viewbox[2] <= 0 or viewbox[3] <= 0:
            issues.append('nonpositive_viewbox_size')
    width_present = 'width' in root.attrib
    height_present = 'height' in root.attrib
    if width_present and not _valid_length(root.attrib['width']):
        issues.append('invalid_width')
    if height_present and not _valid_length(root.attrib['height']):
        issues.append('invalid_height')
    return Report(path, True, root_is_svg, viewbox, width_present, height_present, issues)

def audit_file(path: Path) -> Report:
    return audit_text(path.read_text(encoding='utf-8-sig', errors='strict'), str(path))

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description='Check SVG root and viewBox dimensions without rendering or modifying the file.')
    parser.add_argument('file', type=Path)
    args = parser.parse_args(argv)
    try:
        report = audit_file(args.file)
    except UnicodeError:
        print('error: input is not valid UTF-8', file=sys.stderr)
        return 2
    except OSError as exc:
        print(f'error: cannot read input ({exc.__class__.__name__})', file=sys.stderr)
        return 2
    print(json.dumps(asdict(report), ensure_ascii=False, indent=2))
    return 1 if report.issues else 0

if __name__ == '__main__':
    raise SystemExit(main())
