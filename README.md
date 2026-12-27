# SVG ViewBox Audit

Offline structural check for an SVG root element, `viewBox`, and optional intrinsic `width`/`height`. It validates finite viewBox numbers, positive canvas dimensions, and positive supported length syntax. The tool does not render or modify the SVG and does not include attribute values in findings. Python 3.11+; standard library only.

## Usage

```powershell
python svg_viewbox_audit.py .\icon.svg
python -m unittest discover -s tests -v
```

Accepted length units are unitless, `px`, `cm`, `mm`, `in`, `pt`, `pc`, `em`, `ex`, and `%`. DTD/entity declarations are rejected; external resources are never fetched. This is not a complete SVG specification validator.

`viewBox` values use SVG whitespace and comma separators; repeated commas and non-SVG spaces are rejected. See the [SVG 2 viewBox definition](https://www.w3.org/TR/SVG/#ViewBoxAttribute).

Exit codes: `0` no findings, `1` structural findings, `2` read/encoding error.

## License

MIT. See [LICENSE](LICENSE).
