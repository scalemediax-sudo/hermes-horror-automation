"""Protect the repository-managed production skill from runtime skill edits."""
from pathlib import Path
import re


def repository_owned_skill(name, category=None):
    return any('horror-studio' in re.split(r'[/\\]+',str(value).strip().casefold()) for value in (name,category) if value)


def apply(source):
    path=Path(source)/'tools/skill_manager_tool.py'
    text=path.read_text(encoding='utf-8')
    marker='# Horror Studio: production instructions are repository managed.'
    if marker not in text:
        start=text.index('def skill_manage(')
        before=text[:start];body=text[start:]
        old='\n    if action == "create":'
        if body.count(old)!=1:raise RuntimeError('Pinned skill manager changed. Refusing an unverified workflow guard.')
        new='''
    # Horror Studio: production instructions are repository managed.
    from runtime.workflow_integrity import repository_owned_skill
    if repository_owned_skill(name, category):
        return tool_error("horror-studio is repository-managed. Save observations in the project checkpoint; update the source repository separately. No skill file was changed.", success=False)
'''+old
        body=body.replace(old,new,1)
        path.write_text(before+body,encoding='utf-8')
    return {'repository_skill_guard':True}
