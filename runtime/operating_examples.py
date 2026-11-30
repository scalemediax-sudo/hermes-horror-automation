"""Allowlisted operating examples; exclude page bodies and browser identity."""
import re

OPS={'create_project','select_ingredient','submit_image','inspect_job','download_original'}
STATUSES={'confirmed','unknown','blocked','failed'}
METHODS={'locator','mouse','none'}
EVIDENCE={'job_receipt','project_id','ingredient_id','original_file','none'}
PRECONDITIONS={'visible','focused','project_bound','references_match'}


def record_example(events: list[dict], metadata: dict) -> dict:
    clean=[]
    for event in events:
        clean.append({'operation':event.get('operation'),
            'precondition':{key:value for key,value in event.get('precondition',{}).items() if key in PRECONDITIONS},
            'action':{key:event.get('action',{}).get(key) for key in ('method','attempt')},
            'result':{key:event.get('result',{}).get(key) for key in ('status','evidence_kind','verified')},
            'recovery':{key:event.get('recovery',{}).get(key) for key in ('reason','method','status')}})
    result={'schema':'adaptive.v1',**{key:metadata.get(key) for key in ('source','tool_version','runtime_version','ui_mapping_version')},
            'events':clean,'outcome':clean[-1]['result']['status'] if clean else 'unknown'}
    errors=validate_example(result)
    if errors:raise ValueError('; '.join(errors))
    return result


def validate_example(example: dict) -> list[str]:
    errors=[]
    if set(example)!={'schema','source','tool_version','runtime_version','ui_mapping_version','events','outcome'}:
        errors.append('Unknown or missing export fields.')
    if example.get('schema')!='adaptive.v1' or example.get('source') not in ('synthetic','codex-live'):
        errors.append('Declare schema and synthetic/live source.')
    for key in ('tool_version','runtime_version','ui_mapping_version'):
        if not re.fullmatch(r'(?:\d+(?:\.\d+){0,3}|[a-f0-9]{7,40})',str(example.get(key,''))):
            errors.append('Version must be numeric or a commit digest, not arbitrary text.')
    events=example.get('events')
    if not isinstance(events,list) or not events:return errors+['At least one observed event is required.']
    for event in events:
        if not isinstance(event,dict) or set(event)!={'operation','precondition','action','result','recovery'}:
            errors.append('Unknown event fields.');continue
        if event['operation'] not in OPS:errors.append('Unknown operation.')
        pre=event['precondition'];action=event['action'];result=event['result'];recovery=event['recovery']
        if not isinstance(pre,dict) or not set(pre)<=PRECONDITIONS or not all(type(v) is bool for v in pre.values()):errors.append('Invalid preconditions.')
        if not isinstance(action,dict) or set(action)!={'method','attempt'} or action.get('method') not in METHODS or type(action.get('attempt')) is not int or not 0<=action['attempt']<=2:errors.append('Invalid action.')
        if not isinstance(result,dict) or set(result)!={'status','evidence_kind','verified'} or result.get('status') not in STATUSES or result.get('evidence_kind') not in EVIDENCE or type(result.get('verified')) is not bool:
            errors.append('Invalid result evidence.')
        elif result['status']=='confirmed' and (not result['verified'] or result['evidence_kind']=='none'):
            errors.append('A click return cannot confirm an operation.')
        if not isinstance(recovery,dict) or set(recovery)!={'reason','method','status'} or recovery.get('reason') not in ('none','actionability','layout_change','visibility','transport','download','uncertain') or recovery.get('method') not in METHODS or recovery.get('status') not in (*STATUSES,'not_needed'):
            errors.append('Invalid recovery.')
    if example.get('outcome')!=events[-1].get('result',{}).get('status'):errors.append('Outcome disagrees with final observed result.')
    return errors


def mapping_compatible(example: dict, current_version: str) -> bool:
    return not validate_example(example) and example['ui_mapping_version']==current_version
