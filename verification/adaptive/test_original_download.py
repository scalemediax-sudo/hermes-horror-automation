import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from studio import core as c
from runtime.original_download import download_asset
from runtime.visual_prompts import compile_plan
from verification.adaptive.fixtures import plan
from verification.adaptive.test_asset_evidence import png

MEDIA='aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'
KEY='CHAR-01-MEERA'


class Port:
    def __init__(self,folder,prompt,*,wrong=False,ambiguous=False):
        self.folder=folder;self.prompt=prompt;self.wrong=wrong;self.ambiguous=ambiguous;self.downloads=0
    async def original_inspect(self,request):
        return {'origin':'https://flow.google.com','project_id':'p1','media_id':'wrong' if self.wrong else MEDIA,
                'prompt':self.prompt,'dimensions':[1,1]}
    async def original_download(self,request):
        self.downloads+=1
        (self.folder/'Asset_aaaaaaaa.png').write_bytes(png())
        if self.ambiguous:(self.folder/'Other_aaaaaaaa.png').write_bytes(png())
        return {'clicked':True,'event_file':None}  # Reproduce missing event despite delivery.


class OriginalDownload(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.path=self.root/'story/plan.json';self.path.parent.mkdir()
        self.folder=self.root/'Downloads';self.folder.mkdir()
        mock=patch.object(c,'PROJECTS',self.root);mock.start();self.addCleanup(mock.stop)
        self.plan=plan();self.state={};c.accept_plan(self.plan,self.state,'option-a')
        c.save(self.path,self.plan);c.save(self.path.with_name('state.json'),self.state);compile_plan(self.path)
        self.packet=c.read(self.path.with_name('visual-prompts.json'))['images'][KEY]
        c.save(self.path.with_name('browser-context.json'),{'project_id':'p1'})
        c.save(self.path.with_name('submission-queue.json'),{'jobs':{KEY:{'status':'accepted','receipt':MEDIA,
            'provider_media_id':MEDIA,'plan_sha256':c.plan_hash(self.plan),'prompt_sha256':c.plan_hash(self.packet),'dependencies':{}}},'last_submit':0})
        def importer(path,key,file,proof):
            state=c.read(path.with_name('state.json'));item=c.import_file(path,file,'assets',key)
            item.update(plan_sha256=c.plan_hash(self.plan),provider_asset_id=proof['provider_media_id'],
                provenance={'status':'verified-original','sha256':item['sha256'],**{k:proof[k] for k in
                    ('provider_media_id','provider_project_id','submission_receipt','prompt_sha256','dependencies','dimensions')}})
            state.setdefault('assets',{})[key]=item;c.update(path,state)
        mock=patch('runtime.original_download._import_original',side_effect=importer);mock.start();self.addCleanup(mock.stop)

    async def run_download(self,port):
        return await download_asset(str(self.path),KEY,port,download_directory=self.folder,poll_seconds=0,polls=1)

    async def test_missing_event_downloads_registers_and_completes(self):
        port=Port(self.folder,self.packet['prompt']);result=await self.run_download(port)
        self.assertEqual('complete',result['state']);self.assertEqual('directory-reconciliation',result['delivery_basis'])
        self.assertEqual('complete',c.read(self.path.with_name('submission-queue.json'))['jobs'][KEY]['status'])

    async def test_wrong_media_blocks_before_download(self):
        port=Port(self.folder,self.packet['prompt'],wrong=True)
        self.assertEqual('blocked',(await self.run_download(port))['state']);self.assertEqual(0,port.downloads)

    async def test_wrong_prompt_blocks_before_download(self):
        port=Port(self.folder,'different prompt')
        self.assertEqual('blocked',(await self.run_download(port))['state']);self.assertEqual(0,port.downloads)

    async def test_download_is_deferred_until_other_prompts_in_wave_are_sent(self):
        self.plan['characters'].append({**self.plan['characters'][0],'id':'CHAR-02-OTHER','name':'Other'})
        c.accept_plan(self.plan,self.state,'option-a');c.save(self.path,self.plan);c.save(self.path.with_name('state.json'),self.state)
        compile_plan(self.path);packet=c.read(self.path.with_name('visual-prompts.json'))['images'][KEY]
        file=self.path.with_name('submission-queue.json');ledger=c.read(file)
        ledger['jobs'][KEY].update(plan_sha256=c.plan_hash(self.plan),prompt_sha256=c.plan_hash(packet));c.save(file,ledger)
        port=Port(self.folder,packet['prompt']);result=await self.run_download(port)
        self.assertEqual('waiting',result['state']);self.assertEqual('image_wave_not_ready_for_collection',result['code'])
        self.assertEqual(0,port.downloads)

    async def test_ambiguous_delivery_does_not_repeat_click(self):
        port=Port(self.folder,self.packet['prompt'],ambiguous=True)
        self.assertEqual('needs_observation',(await self.run_download(port))['state'])
        self.assertEqual('needs_observation',(await self.run_download(port))['state']);self.assertEqual(1,port.downloads)

    async def test_import_failure_does_not_complete_queue(self):
        port=Port(self.folder,self.packet['prompt'])
        with patch('runtime.original_download._import_original',side_effect=ValueError('import failed')):
            result=await self.run_download(port)
        self.assertNotEqual('complete',result['state'])
        self.assertEqual('accepted',c.read(self.path.with_name('submission-queue.json'))['jobs'][KEY]['status'])

    async def test_repeat_is_idempotent(self):
        port=Port(self.folder,self.packet['prompt']);await self.run_download(port)
        self.assertEqual('complete',(await self.run_download(port))['state']);self.assertEqual(1,port.downloads)

    async def test_cached_original_cannot_hide_a_different_queue_job(self):
        port=Port(self.folder,self.packet['prompt']);await self.run_download(port)
        file=self.path.with_name('submission-queue.json');ledger=c.read(file)
        ledger['jobs'][KEY]['receipt']='another-job';c.save(file,ledger)
        self.assertEqual('blocked',(await self.run_download(port))['state']);self.assertEqual(1,port.downloads)

    async def test_complete_row_without_original_is_not_success(self):
        file=self.path.with_name('submission-queue.json');ledger=c.read(file);ledger['jobs'][KEY]['status']='complete';c.save(file,ledger)
        port=Port(self.folder,self.packet['prompt'])
        self.assertEqual('blocked',(await self.run_download(port))['state']);self.assertEqual(0,port.downloads)

    async def test_renewed_inputs_cannot_reuse_unresolved_intent(self):
        port=Port(self.folder,self.packet['prompt'],ambiguous=True);await self.run_download(port)
        file=self.path.with_name('submission-queue.json');ledger=c.read(file);ledger['jobs'][KEY]['receipt']='different';c.save(file,ledger)
        self.assertEqual('blocked',(await self.run_download(port))['state']);self.assertEqual(1,port.downloads)

    async def test_existing_event_file_must_not_be_a_symlink(self):
        # Forge only a test transport response; event destination must remain a real image.
        port=Port(self.folder,self.packet['prompt'])
        async def download(request):
            file=Path(request['destination']);file.parent.mkdir(parents=True,exist_ok=True)
            source=self.folder/'outside.png';source.write_bytes(png())
            try:file.symlink_to(source)
            except OSError: self.skipTest('Windows symlink permission unavailable')
            return {'clicked':True,'event_file':str(file)}
        port.original_download=download
        self.assertNotEqual('complete',(await self.run_download(port))['state'])
