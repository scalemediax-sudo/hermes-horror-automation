import struct
import tempfile
from pathlib import Path
import unittest
import zlib
from studio import core as c
from runtime.asset_evidence import verify_asset, instruction_status, write_instruction_manifest


def png():
    def chunk(kind,data): return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1,1,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b'\0\xff\0\0'))+chunk(b'IEND',b'')


class AssetEvidence(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.file=Path(self.temp.name)/'original.png';self.file.write_bytes(png())
        self.expected={'asset_id':'CHAR-01-MEERA','prompt_sha256':'a'*64,'dependencies':{}}
        self.observed={'provider_project_id':'p1','provider_media_id':'m1',
            'prompt_sha256':'a'*64,'dependencies':{},'dimensions':[1,1],
            'download':{'method':'browser-original','confirmed':True},
            'inspection':{'sha256':c.digest(self.file),'asset_id':'CHAR-01-MEERA','identity_match':True,
                          'prompt_match':True,'original_not_screenshot':True,'observation':'Synthetic red pixel fixture.'}}

    def test_original_with_explicit_identity_review_passes(self):
        result=verify_asset(self.file,self.expected,self.observed)
        self.assertTrue(result['ready']);self.assertEqual('verified-original',result['provenance']['status'])

    def test_html_rejected(self):
        self.file.write_text('<html>Login</html>')
        self.assertFalse(verify_asset(self.file,self.expected,self.observed)['ready'])

    def test_screenshot_rejected_despite_dimensions(self):
        self.observed['download']['method']='screenshot'
        self.assertFalse(verify_asset(self.file,self.expected,self.observed)['ready'])

    def test_wrong_character_png_rejected(self):
        self.observed['inspection']['asset_id']='CHAR-02-OTHER'
        self.assertFalse(verify_asset(self.file,self.expected,self.observed)['ready'])

    def test_changed_bytes_invalidate_inspection(self):
        self.file.write_bytes(png()+b'changed')
        self.assertFalse(verify_asset(self.file,self.expected,self.observed)['ready'])

    def test_missing_inspection_remains_pending(self):
        del self.observed['inspection']
        self.assertFalse(verify_asset(self.file,self.expected,self.observed)['ready'])

    def test_original_download_without_visual_review_is_ready_for_gallery(self):
        del self.observed['inspection']
        self.observed.update(asset_id='CHAR-01-MEERA',file_sha256=c.digest(self.file))
        result=verify_asset(self.file,self.expected,self.observed)
        self.assertTrue(result['ready'])
        self.assertEqual('not_performed',result['provenance']['visual_review'])

    def test_visual_quality_flags_do_not_block_image_collection(self):
        self.observed['inspection'].update(identity_match=False,prompt_match=False,observation='Not reviewed for quality.')
        self.assertTrue(verify_asset(self.file,self.expected,self.observed)['ready'])

    def test_unreviewed_file_still_needs_exact_asset_and_digest(self):
        del self.observed['inspection']
        self.observed.update(asset_id='CHAR-02-OTHER',file_sha256=c.digest(self.file))
        self.assertFalse(verify_asset(self.file,self.expected,self.observed)['ready'])

    def test_provenance_export_excludes_private_payload(self):
        self.observed.update(url='https://example.test/?token=private',cookies='private')
        result=verify_asset(self.file,self.expected,self.observed)
        self.assertNotIn('private',str(result['provenance']))

    def test_instruction_drift_reported_without_overwriting(self):
        source=self.file.parent/'source.md';installed=self.file.parent/'installed.md';manifest=self.file.parent/'manifest.json'
        source.write_text('new');installed.write_text('old')
        self.assertEqual('drifted',instruction_status(source,installed)['status'])
        write_instruction_manifest(source,installed,manifest)
        self.assertEqual('old',installed.read_text());self.assertEqual('new',source.read_text())
        installed.write_text('new');self.assertEqual('matching',instruction_status(source,installed)['status'])
        installed.unlink();self.assertEqual('missing',instruction_status(source,installed)['status'])
