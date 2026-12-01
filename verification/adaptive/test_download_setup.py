import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from runtime import manage


class DownloadSetup(unittest.TestCase):
    def test_selected_download_directory_survives_private_profile_environment(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);home=root/'profile';home.mkdir();source=root/'runtime';venv=root/'venv'
            download=root/'My Downloads';download.mkdir()
            (home/'.env').write_text('HERMES_FLOW_DOWNLOAD_DIR='+str(download)+'\nUNRELATED_VALUE=discard\n',encoding='utf-8')
            environment={'PATH':'test'}
            fake_os=SimpleNamespace(name='posix',environ=environment,pathsep=os.pathsep)
            with patch.object(manage,'os',fake_os),patch.object(manage,'locations',return_value=(source,venv,home)),\
                 patch.object(manage,'configure_tls'):
                manage.profile_env()
            self.assertEqual(str(download),environment.get('HERMES_FLOW_DOWNLOAD_DIR'))
            self.assertNotIn('UNRELATED_VALUE',environment)
            self.assertIn('HERMES_FLOW_DOWNLOAD_DIR=',(home/'.env').read_text(encoding='utf-8'))
