"""Structural validation and explicit, hash-bound AI shot review (not NLP inference)."""
import argparse
import json
from studio import core as c

CHECKS = ('line_action', 'pre_action', 'continuity', 'visible_references', 'prop_custody')


def check_plan(plan: dict, semantic_review: dict | None = None) -> dict:
    errors, issues, pending = [], [], []
    try:
        c.validate(plan)
    except (ValueError, TypeError, KeyError, AttributeError) as error:
        errors.append(str(error))
    report = semantic_review if isinstance(semantic_review,dict) else {}
    if report.get('plan_sha256') != c.plan_hash(plan):
        pending.append('Supply a semantic review bound to the current plan_sha256.')
    else:
        rows = report.get('scenes', [])
        expected = [s['scene'] for s in plan.get('scenes', [])]
        if not isinstance(rows, list) or not all(isinstance(r,dict) for r in rows) or [r.get('scene') for r in rows] != expected:
            pending.append('Review each scene exactly once, in locked order.')
        else:
            for row in rows:
                for key in CHECKS:
                    item = row.get(key, {})
                    if not isinstance(item, dict) or type(item.get('pass')) is not bool or not isinstance(item.get('observation'), str) or not item['observation'].strip():
                        pending.append(f'Scene {row["scene"]}: missing {key} observation.')
                    elif not item['pass']:
                        issues.append({'scene': row['scene'], 'check': key, 'observation': item['observation']})
    return {'schema': 'adaptive.v1', 'structural_errors': errors, 'review_required': pending,
            'semantic_issues': issues, 'ready': not (errors or issues or pending)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', required=True)
    parser.add_argument('--review')
    args = parser.parse_args()
    path, plan, state = c.project(args.project)
    result = check_plan(plan, c.read(args.review) if args.review else None)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result['ready'] else 1)
