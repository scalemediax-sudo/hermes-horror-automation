import unittest
from copy import deepcopy
from runtime.plan_checks import check_plan
from verification.adaptive.fixtures import plan, review


class PlanChecks(unittest.TestCase):
    def test_durations_do_not_impose_cast_or_word_counts(self):
        for seconds, shots in ((30, 2), (60, 5), (120, 7)):
            p = plan(seconds, shots)
            self.assertTrue(check_plan(p, review(p))['ready'])

    def test_hand_reference_is_not_full_person(self):
        p = plan()
        p['characters'].append({'id': 'CHAR-02-HAND', 'name': 'hand', 'reference_kind': 'body-part', 'reference_prompt': 'One isolated hand.'})
        p['scenes'][0]['characters'].append('CHAR-02-HAND')
        self.assertTrue(check_plan(p, review(p))['ready'])

    def test_offscreen_speaker_need_not_be_visible(self):
        p = plan()
        p['script'][0]['speaker'] = 'CHAR-01-MEERA'
        p['scenes'][0].update(audio_mode='offscreen', offscreen_staging='Meera behind camera.', characters=[], opening_characters=[])
        self.assertTrue(check_plan(p, review(p))['ready'])

    def test_review_missing_or_wrong_hash_is_pending(self):
        p = plan()
        self.assertFalse(check_plan(p)['ready'])
        r = review(p); r['plan_sha256'] = 'old'
        self.assertTrue(check_plan(p, r)['review_required'])

    def test_pickup_already_held_is_flagged_by_review(self):
        p = plan(); p['scenes'][0].update(opening='Key already in hand.', action='Pick key up from table.')
        r = review(p); r['scenes'][0]['pre_action'] = {'pass': False, 'observation': 'Key already held before pickup.'}
        result = check_plan(p, r)
        self.assertFalse(result['ready']); self.assertIn('Key already held', str(result['semantic_issues']))

    def test_missing_visible_reference_blocks(self):
        p = plan(); p['scenes'][0]['opening_characters'].append('CHAR-99-UNKNOWN')
        self.assertTrue(check_plan(p, review(p))['structural_errors'])

    def test_supplied_script_is_never_mutated(self):
        p = plan(supplied=True); before = deepcopy(p)
        self.assertTrue(check_plan(p, review(p))['ready']); self.assertEqual(before, p)

    def test_incomplete_or_duplicate_review_does_not_pass(self):
        p = plan(); r = review(p); r['scenes'] = [r['scenes'][0]] * 2
        self.assertFalse(check_plan(p, r)['ready'])
