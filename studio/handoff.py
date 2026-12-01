"""Shared, non-mutating contracts at the planner/browser boundary."""
from pathlib import Path

MESSAGES={
    'project_required':'Select an existing project by folder name or projects/PROJECT/plan.json.',
    'project_outside_workspace':'Project selection must stay inside this workspace projects folder.',
    'project_plan_missing':'Select an existing project created by studio.py new; its plan.json was not found.',
    'prompt_not_observed':'The browser did not return a unique prompt editor. Inspect its current layout before input.',
    'prompt_changed':'The editor wording differs from the locked work packet. Re-enter that original prompt once, then re-observe.',
    'prompt_entry_failed':'The browser did not confirm prompt entry. Inspect the current editor before input.',
    'composer_references_changed':'The composer references differ from the required saved ingredients. Restore their exact identities before input.',
    'prompt_composer_ambiguous':'The current prompt editor could not be identified uniquely. Refresh its snapshot before input.',
}


class HandoffError(ValueError):
    def __init__(self,code):
        self.code=code
        super().__init__(MESSAGES[code])


def resolve_project_path(project, *, root, projects):
    if not isinstance(project,(str,Path)) or not str(project).strip():raise HandoffError('project_required')
    root=Path(root).resolve();projects=Path(projects).resolve()
    candidate=Path(project).expanduser()
    if not candidate.is_absolute():
        candidate=(root/candidate if candidate.parts[0]=='projects' else projects/candidate)
    if candidate.name!='plan.json':candidate=candidate/'plan.json'
    candidate=candidate.resolve()
    if not candidate.is_relative_to(projects):raise HandoffError('project_outside_workspace')
    if not candidate.is_file():raise HandoffError('project_plan_missing')
    return candidate
