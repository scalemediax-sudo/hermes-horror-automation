import unittest
from runtime.operating_examples import record_example, validate_example, mapping_compatible


def event(status='confirmed'):
    return {'operation':'submit_image','precondition':{'visible':True,'focused':True,'project_bound':True,'references_match':True},
            'action':{'method':'locator','attempt':1},
            'result':{'status':status,'evidence_kind':'job_receipt' if status=='confirmed' else 'none','verified':status=='confirmed'},
            'recovery':{'reason':'actionability','method':'mouse','status':'not_needed'}}


class Examples(unittest.TestCase):
    def metadata(self):return {'source':'synthetic','tool_version':'0.0.86','runtime_version':'9003f47','ui_mapping_version':'1'}

    def test_allowlist_preserves_recovery_and_labels_synthetic(self):
        result=record_example([event()],self.metadata())
        self.assertEqual('actionability',result['events'][0]['recovery']['reason'])
        self.assertEqual('synthetic',result['source']);self.assertEqual([],validate_example(result))

    def test_private_fields_and_page_bodies_never_export(self):
        e=event();e.update(cookies='secret',url='https://example.test/?token=secret',body='private page')
        e['action']['path']='C:\\Users\\Private\\secret';e['precondition']['cookie']='secret'
        metadata=self.metadata();metadata['token']='secret'
        result=record_example([e],metadata)
        self.assertNotIn('secret',str(result));self.assertNotIn('private page',str(result))

    def test_unsuccessful_click_cannot_become_success(self):
        metadata=self.metadata();metadata['outcome']='success'
        result=record_example([event('unknown')],metadata)
        self.assertEqual('unknown',result['outcome'])

    def test_invalid_version_or_injected_fields_rejected(self):
        metadata=self.metadata();metadata['runtime_version']='https://private/?token=abc'
        with self.assertRaises(ValueError):record_example([event()],metadata)
        result=record_example([event()],self.metadata());result['cookies']='secret'
        self.assertTrue(validate_example(result))

    def test_version_mismatch_requires_fresh_observation(self):
        result=record_example([event()],self.metadata())
        self.assertTrue(mapping_compatible(result,'1'));self.assertFalse(mapping_compatible(result,'2'))

    def test_confirmation_requires_result_evidence(self):
        e=event();e['result']['evidence_kind']='click_return'
        with self.assertRaises(ValueError):record_example([e],self.metadata())
