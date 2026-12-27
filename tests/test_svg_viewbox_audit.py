import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from svg_viewbox_audit import audit_text, audit_file

ROOT = Path(__file__).resolve().parents[1]

class SvgAuditTests(unittest.TestCase):
    def test_valid_svg_with_namespace_and_units(self):
        r = audit_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-1, 0 24 48" width="2.5em" height="100%"/>')
        self.assertEqual(r.issues, [])
        self.assertEqual(r.viewbox, (-1.0, 0.0, 24.0, 48.0))

    def test_missing_viewbox(self):
        self.assertIn('missing_viewbox', audit_text('<svg width="10" height="20"/>').issues)

    def test_malformed_viewbox(self):
        self.assertIn('invalid_viewbox', audit_text('<svg viewBox="0 0 10"/>').issues)
        self.assertIn('invalid_viewbox', audit_text('<svg viewBox="0,,0,10,10"/>').issues)

    def test_viewbox_separator_syntax(self):
        self.assertIn('invalid_viewbox', audit_text('<svg viewBox="0, ,0,10,10"/>').issues)
        self.assertIn('invalid_viewbox', audit_text('<svg viewBox="0\u00a00 10 10"/>').issues)
        self.assertEqual(audit_text('<svg viewBox="0, 0 10 10"/>').issues, [])

    def test_nonpositive_viewbox_dimensions(self):
        self.assertIn('nonpositive_viewbox_size', audit_text('<svg viewBox="0 0 0 10"/>').issues)

    def test_bad_width_and_height(self):
        r = audit_text('<svg viewBox="0 0 10 10" width="0" height="-2px"/>')
        self.assertEqual(r.issues, ['invalid_width', 'invalid_height'])

    def test_wrong_root_and_invalid_xml(self):
        self.assertIn('root_not_svg', audit_text('<html/>').issues)
        self.assertEqual(audit_text('<svg>').issues, ['invalid_xml'])

    def test_doctype_and_entity_not_processed(self):
        r = audit_text('<!DOCTYPE svg [<!ENTITY x "unsafe">]><svg viewBox="0 0 1 1">&x;</svg>')
        self.assertEqual(r.issues, ['dtd_not_supported'])

    def test_file_read_only_and_bom(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'icon.svg'; data = b'\xef\xbb\xbf<svg viewBox="0 0 1 1"/>'
            p.write_bytes(data); self.assertEqual(audit_file(p).issues, []); self.assertEqual(p.read_bytes(), data)

    def test_report_excludes_attribute_contents(self):
        r = audit_text('<svg id="PRIVATE-NAME" viewBox="bad-secret"/>')
        output = json.dumps(r.__dict__, default=lambda x: x.__dict__)
        self.assertNotIn('PRIVATE-NAME', output)
        self.assertNotIn('bad-secret', output)

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as td:
            good = Path(td) / 'good.svg'; bad = Path(td) / 'bad.svg'
            good.write_text('<svg viewBox="0 0 10 10"/>', encoding='utf-8')
            bad.write_text('<svg viewBox="invalid"/>', encoding='utf-8')
            g = subprocess.run([sys.executable, str(ROOT / 'svg_viewbox_audit.py'), str(good)], capture_output=True, text=True, errors='replace')
            b = subprocess.run([sys.executable, str(ROOT / 'svg_viewbox_audit.py'), str(bad)], capture_output=True, text=True, errors='replace')
            self.assertEqual((g.returncode, b.returncode), (0, 1))

if __name__ == '__main__':
    unittest.main()
