import json
import unittest
from runtime.browser_operations import execute_operation


class FlowPort:
    """Fake external MCP boundary with real-shaped text content and evolving UI."""
    def __init__(self, *, hidden=False, duplicate=False, timeout=False, accepted=True, no_input=False):
        self.hidden, self.duplicate = hidden, duplicate
        self.timeout, self.accepted, self.no_input = timeout, accepted, no_input
        self.inputs = []; self.calls = []; self.text = ''; self.jobs = []; self.ref = 10

    async def call(self, name, arguments):
        self.calls.append((name, arguments))
        if name == 'browser_snapshot':
            self.ref += 10
            text = f'- textbox "Prompt" [ref=e{self.ref}]\n- button "Start generation" [ref=e{self.ref+1}]'
            if self.duplicate: text += f'\n- button "Start generation" [ref=e{self.ref+2}]'
            return {'content': [{'type': 'text', 'text': text}]}
        if name == 'browser_evaluate':
            if 'elementFromPoint' in arguments['function'] and 'horrorHitTest' in arguments['function']:
                return {'content': [{'type': 'text', 'text': json.dumps({'horrorHitTest': True, 'ok': True})}]}
            value = {'horrorFlowObservation': True, 'origin':'https://flow.google.com', 'project_id': 'p1', 'visible': not self.hidden,
                     'focused': True, 'prompt': self.text, 'jobs': self.jobs,
                     'attachments': [], 'alerts': [], 'viewport': [1280, 720],
                     'controls': [{'label': 'Start generation', 'enabled': True, 'visible': True, 'unobstructed': True, 'rect': [1100,600,50,50]}]}
            return {'content': [{'type': 'text', 'text': '### Result\n' + json.dumps(value)}]}
        if name == 'browser_type':
            self.inputs.append((name, arguments)); self.text = arguments['text']; return {}
        if name == 'browser_take_screenshot': return {'content': [{'type': 'image', 'data': 'fixture-only', 'mimeType': 'image/png'}]}
        if name in ('browser_click', 'browser_mouse_click_xy'):
            self.inputs.append((name, arguments))
            if self.accepted: self.jobs = [{'id': 'job-1', 'kind':'job', 'prompt':self.text, 'status': 'pending'}]
            if self.timeout:
                return {'error': 'Timeout waiting for visible, enabled and stable', 'input_not_attempted': self.no_input}
            return {}
        raise AssertionError(name)


def request(**changes):
    return {'operation': 'submit_image', 'project_id': 'p1', 'asset': 'CHAR-01',
            'prompt': 'scene prompt', 'dependencies': {}, **changes}


class BrowserOperations(unittest.IsolatedAsyncioTestCase):
    async def test_named_flow_editor_ignores_project_title_and_search_textboxes(self):
        class MultipleBoxes(FlowPort):
            async def call(self,name,arguments):
                value=await super().call(name,arguments)
                if name=='browser_snapshot':
                    value['content'][0]['text']='- textbox "Editable text" [ref=e1]\n- textbox "Search" [ref=e2]\n'+value['content'][0]['text'].replace('"Prompt"','"What do you want to create?"')
                return value
        port=MultipleBoxes();result=await execute_operation(port,request())
        self.assertEqual('confirmed',result['status'])
    async def test_ai_studio_is_reported_as_wrong_service_before_flow_input(self):
        class WrongService(FlowPort):
            async def call(self,name,arguments):
                result=await super().call(name,arguments)
                if name=='browser_evaluate':
                    value=json.loads(result['content'][0]['text'].split('\n',1)[1])
                    value['origin']='https://aistudio.google.com'
                    result['content'][0]['text']='### Result\n'+json.dumps(value)
                return result
        port=WrongService()
        result=await execute_operation(port,{'operation':'create_project'})
        self.assertEqual('flow_service_required',result.get('code'))
        self.assertIn('https://flow.google.com/',result['blocker'])
        self.assertEqual([],port.inputs)
    async def test_fresh_target_after_prompt_rerender(self):
        port = FlowPort()
        result = await execute_operation(port, request())
        self.assertEqual('confirmed', result['status'])
        click = [a for n,a in port.inputs if n == 'browser_click'][0]
        self.assertEqual('e31', click['ref'])

    async def test_duplicate_labels_block_without_activation(self):
        port = FlowPort(duplicate=True)
        self.assertEqual('blocked', (await execute_operation(port, request()))['status'])
        self.assertFalse(any(n == 'browser_click' for n,a in port.inputs))

    async def test_hidden_page_accepts_element_input_without_foreground_recovery(self):
        port = FlowPort(hidden=True)
        self.assertEqual('confirmed', (await execute_operation(port, request()))['status'])
        self.assertFalse(any(n=='browser_mouse_click_xy' for n,a in port.inputs))

    async def test_timeout_after_acceptance_never_repeats(self):
        port = FlowPort(timeout=True)
        result = await execute_operation(port, request())
        self.assertEqual('confirmed', result['status']); self.assertEqual('job-1', result['evidence']['receipt'])
        self.assertEqual(1, sum(n == 'browser_click' for n,a in port.inputs))

    async def test_unknown_timeout_never_uses_fallback(self):
        port = FlowPort(timeout=True, accepted=False)
        self.assertEqual('unknown', (await execute_operation(port, request()))['status'])
        self.assertFalse(any(n == 'browser_mouse_click_xy' for n,a in port.inputs))

    async def test_proven_no_input_allows_one_verified_mouse_fallback(self):
        port = FlowPort(timeout=True, accepted=False, no_input=True)
        result = await execute_operation(port, request())
        self.assertEqual('blocked', result['status'])  # Both input attempts explicitly proved unexecuted.
        self.assertEqual(1, sum(n == 'browser_mouse_click_xy' for n,a in port.inputs))
        self.assertTrue(any(n == 'browser_take_screenshot' for n,a in port.calls))

    async def test_no_stored_coordinates_or_arbitrary_js_accepted(self):
        port = FlowPort()
        result = await execute_operation(port, request(mapping={'selector': ':has-text("Start")', 'x': 3, 'y': 5}))
        self.assertEqual('blocked', result['status']); self.assertEqual([], port.inputs)

    async def test_attachment_prompt_mismatch_prevents_submit(self):
        port = FlowPort()
        result = await execute_operation(port, request(dependencies={'CHAR-01': 'hash'}))
        self.assertEqual('blocked', result['status']); self.assertFalse(any(n == 'browser_click' for n,a in port.inputs))
