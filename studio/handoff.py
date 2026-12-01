"""Shared, non-mutating contracts at the planner/browser boundary."""
from pathlib import Path
import re

MESSAGES={
    'flow_service_required':'Image generation belongs at https://flow.google.com/ in the selected browser. Google AI Studio is the separate speech provider. Navigate directly to Flow; do not search AI Studio menus or click static headings such as Explore.',
    'project_required':'Select an existing project by folder name or projects/PROJECT/plan.json.',
    'project_outside_workspace':'Project selection must stay inside this workspace projects folder.',
    'project_plan_missing':'Select an existing project created by studio.py new; its plan.json was not found.',
    'prompt_not_observed':'The browser did not return a unique prompt editor. Inspect its current layout before input.',
    'prompt_changed':'The editor wording differs from the locked work packet. Re-enter that original prompt once, then re-observe.',
    'prompt_entry_failed':'The browser did not confirm prompt entry. Inspect the current editor before input.',
    'composer_references_changed':'The composer references differ from the required saved ingredients. Restore their exact identities before input.',
    'prompt_composer_ambiguous':'The current prompt editor could not be identified uniquely. Refresh its snapshot before input.',
    'browser_project_changed':'The browser left the bound Flow project during preparation. Re-observe that project before input.',
}


class HandoffError(ValueError):
    def __init__(self,code):
        self.code=code
        super().__init__(MESSAGES[code])


def resolve_project_path(project, *, root, projects):
    if not isinstance(project,(str,Path)) or not str(project).strip():raise HandoffError('project_required')
    root=Path(root).resolve();projects=Path(projects).resolve()
    candidate=Path(project).expanduser()
    if not candidate.parts:raise HandoffError('project_required')
    if not candidate.is_absolute():
        candidate=(root/candidate if Path(candidate.parts[0])==Path('projects') else projects/candidate)
    if Path(candidate.name)!=Path('plan.json'):candidate=candidate/'plan.json'
    candidate=candidate.resolve()
    if not candidate.is_relative_to(projects) or Path(candidate.name)!=Path('plan.json'):raise HandoffError('project_outside_workspace')
    if not candidate.is_file():raise HandoffError('project_plan_missing')
    return candidate


def editor_text_matches(expected, observed):
    """Compare rendered prose, never rewrite locked source text or its digest."""
    if not isinstance(expected,str) or not isinstance(observed,str):return False
    def rendered(text):return re.sub(r'[ \t\r\n\f\v\u00a0]+',' ',text).strip(' ')
    expected_rendered=rendered(expected)
    return bool(expected_rendered) and expected_rendered==rendered(observed)
