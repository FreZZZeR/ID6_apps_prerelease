"""Keep full-screen xDrive status and safety hints when native controls wrap text."""
import importlib.util
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
NATIVE = HERE.parents[1]/'native'
SAFETY = 'In Park, parking brake set. Engine off, or running on F-series DSC_25.'


class CompanionTextTest(unittest.TestCase):
    def generate(self, source):
        spec = importlib.util.spec_from_file_location('companions_generator', HERE/'generate-companions.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(module, 'generated', Path(directory)), \
                patch.object(module, 'apps', [('XDriveControl', 42, 241, 241)]):
            module.generate(source)
            header = (Path(directory)/'companions.h').read_text()
            pages = {}
            for line in header.splitlines():
                if re.match(r'\s*\{42, ', line):
                    values = json.loads('['+line.strip().rstrip(',')[1:-1]+']')
                    if values[1] != 64800:
                        pages[values[1]] = values
            xml = ET.parse(Path(directory)/'ID6FullXDriveControl.xml')
        self.assertEqual(set(pages), {100, 101, 102})
        for state, values in pages.items():
            self.assertEqual(values[2], 50)
            self.assertEqual(values[7], '' if state == 100 else SAFETY)
        return xml

    def test_sport_saved_curves_keep_the_native_renderer_and_image_database(self):
        spec = importlib.util.spec_from_file_location('sport_companions', HERE/'generate-companions.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        original = ET.parse(NATIVE/'manifests/SportDeck.xml')
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(module, 'generated', Path(directory)), \
                patch.object(module, 'apps', [('SportDeck', 44, 246, 239)]):
            module.generate(NATIVE)
            tree = ET.parse(Path(directory)/'ID6FullSportDeck.xml')
            saved = tree.find(".//hmiState[@id='111']")
            self.assertEqual(ET.tostring(saved).strip(),
                             ET.tostring(original.find(".//hmiState[@id='111']")).strip())
            self.assertIsNotNone(saved.find("components/image[@model='2499']"))
            manifest = ET.parse(Path(directory)/'ID6FullSportDeck.manifest')
            self.assertEqual(manifest.findtext('.//ImageDBFile'),
                             '{pluginDir}/ID6FullSportDeck_ALL_Images.zip')
            header = (Path(directory)/'companions.h').read_text()
            self.assertRegex(header, r'\{44, 100, 112,')
            self.assertRegex(header, r'\{44, 111, 0,')
        surface = (HERE/'src/companion_surface.h').read_text()
        self.assertIn('ID6_MENU_SURFACE==surface_sport && page==111', surface)

    def test_fullscreen_picker_actions_follow_every_signal_including_bank_numbers(self):
        signals = re.findall(r'^SIGNAL\(\w+,\s*"([^"]+)"', (NATIVE/'src/common/boost_signals.def').read_text(), re.M)
        for root in (HERE/'generated', HERE/'generated/layouts/800x480', HERE/'generated/layouts/960x480'):
            boost = ET.parse(root/'ID6FullBoostDeck.xml')
            buttons = boost.findall(".//hmiState[@id='2180']/components/button")
            self.assertEqual([(b.get('text'), b.get('action')) for b in buttons],
                             [(text, str(4500+i)) for i, text in enumerate(signals)])
            for i in range(len(signals)):
                self.assertIsNotNone(boost.find(f".//combinedAction[@id='{4500+i}']/actions/raAction[@id='{5500+i}']"))
            shift = ET.parse(root/'ID6FullShiftDeck.xml')
            for model in ('1420', '1421', '601', '1883'):
                self.assertIsNotNone(shift.find(f".//models/raDataModel[@id='{model}']"))
            controls = shift.findall(".//hmiState[@id='216']/components/button")
            self.assertEqual(len(controls), 21 + 5)
            self.assertEqual([b.get('action') for b in controls[:5]], [str(5760+i) for i in range(5)])

    def test_native_multiline_pages_keep_status_and_safety(self):
        xml = self.generate(NATIVE)
        for state in (100, 101, 102):
            self.assertIsNotNone(xml.find(f".//hmiState[@id='{state}']/components/list[@model='50']"))
        self.assertIsNotNone(xml.find(".//models/raDataModel[@id='51']"))
        self.assertIsNotNone(xml.find(".//models/raDataModel[@id='52']"))

    def test_legacy_label_pages_remain_supported(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory)
            (source/'manifests').mkdir()
            with ZipFile(NATIVE.parents[1]/'packages/xdrive.zip') as archive:
                for name in ('XDriveControl.xml', 'XDriveControl.manifest'):
                    (source/'manifests'/name).write_bytes(archive.read('XDriveControl/'+name))
            self.generate(source)


if __name__ == '__main__':
    unittest.main()
