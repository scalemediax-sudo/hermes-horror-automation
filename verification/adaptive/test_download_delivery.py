import os
import tempfile
import unittest
from pathlib import Path
from runtime.download_delivery import capture, reconcile
from verification.adaptive.test_asset_evidence import png


class DownloadDelivery(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)

    def test_unchanged_original_is_not_a_new_download(self):
        (self.folder/'old.png').write_bytes(png())
        before = capture(self.folder)
        self.assertEqual([], reconcile(before)['candidates'])

    def test_non_image_files_do_not_exhaust_image_limit(self):
        from unittest.mock import patch
        for name in ('a.txt','b.txt','image.png'):
            (self.folder/name).write_bytes(png())
        with patch('runtime.download_delivery.MAX_FILES',1):
            self.assertEqual(1,len(capture(self.folder)['files']))

    def test_new_original_is_candidate_not_provider_proof(self):
        before = capture(self.folder)
        (self.folder/'Flow image (1).png').write_bytes(png())
        result = reconcile(before, expected_dimensions=[1, 1])
        self.assertEqual('candidate_found', result['status'])
        self.assertEqual('Flow image (1).png', Path(result['candidates'][0]['file']).name)
        self.assertFalse(result['ready_to_import'])

    def test_same_name_overwrite_is_detected(self):
        file = self.folder/'image.png'
        file.write_bytes(png())
        before = capture(self.folder)
        os.utime(file, ns=(file.stat().st_atime_ns, file.stat().st_mtime_ns+1000000))
        self.assertEqual(1, len(reconcile(before)['candidates']))

    def test_multiple_images_are_ambiguous_not_newest_wins(self):
        before = capture(self.folder)
        for name in ('a.png', 'b.png'):
            (self.folder/name).write_bytes(png())
        self.assertEqual('ambiguous', reconcile(before)['status'])

    def test_partial_html_and_wrong_dimensions_are_not_originals(self):
        before = capture(self.folder)
        (self.folder/'partial.png.crdownload').write_bytes(png())
        (self.folder/'login.png').write_text('<html>Login</html>')
        (self.folder/'small.png').write_bytes(png())
        self.assertEqual([], reconcile(before, expected_dimensions=[1376,768])['candidates'])

    def test_truncated_png_is_rejected(self):
        before = capture(self.folder)
        (self.folder/'broken.png').write_bytes(png()[:40])
        self.assertEqual([], reconcile(before)['candidates'])

    def test_bad_checksum_does_not_abort_other_candidates(self):
        before = capture(self.folder)
        broken=bytearray(png());broken[-13] ^= 1
        (self.folder/'broken.png').write_bytes(broken)
        (self.folder/'valid.png').write_bytes(png())
        result=reconcile(before)
        self.assertEqual(['valid.png'],[Path(x['file']).name for x in result['candidates']])

    def test_symlink_is_excluded(self):
        outside = self.folder.parent/(self.folder.name+'-outside.png')
        outside.write_bytes(png()); self.addCleanup(outside.unlink)
        before = capture(self.folder)
        try: (self.folder/'link.png').symlink_to(outside)
        except OSError: self.skipTest('Symlinks unavailable')
        self.assertEqual([], reconcile(before)['candidates'])
