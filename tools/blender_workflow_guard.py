#!/usr/bin/env python3
"""Outer project task preflight, not a Blender method stage or OS sandbox.

Called by project_journal before direct Blender commands scoped to Mantis.
Other project commands keep their existing behavior. User evidence is recorded
by the coordinator; this code validates consistency, not the truth of a quote.
"""
from pathlib import Path
import hashlib
import json
from datetime import datetime, timezone


CONTROL = Path('config/blender_workflow_control.json')
DEFAULT_ASSET = Path('outputs/art/assets/mantis_lux')
ROLES = {
    'blockout': {'B'}, 'module': {'B'}, 'assembly': {'B'},
    'export': {'B'}, 'check': {'B', 'C'}, 'render': {'B', 'C'},
    'inspect': {'A', 'P', 'B', 'C'},
}
MODEL_WRITES = {'blockout', 'module', 'assembly'}
PHASES = {
    'blockout': {'blockout', 'module', 'assembly', 'check', 'render'},
    'production': {'module', 'assembly', 'check', 'render'},
    'assembly': {'assembly', 'export', 'check', 'render'},
}


def command_hash(command):
    return hashlib.sha256(json.dumps(list(command), ensure_ascii=False,
                                     separators=(',', ':')).encode()).hexdigest()


def inside(root, value, asset):
    try:
        p = Path(value)
        p = (p if p.is_absolute() else root / p).resolve()
        return p.is_relative_to((root / asset).resolve())
    except (ValueError, OSError):
        return False


def evidence_ok(root, evidence):
    if not isinstance(evidence, dict):
        return False
    try:
        p = (root / evidence['path']).resolve()
        return (p.is_relative_to(root.resolve()) and p.is_file() and
                hashlib.sha256(p.read_bytes()).hexdigest() == evidence['sha256'])
    except (KeyError, TypeError, OSError):
        return False


def preflight(root, command, log_path, task_id=None):
    """Return a rejection reason, or None when unrelated/validly assigned."""
    root = Path(root)
    if not command or Path(command[0]).name.lower() not in {'blender', 'blender.exe'}:
        return None
    scoped = bool(task_id) or any(inside(root, str(v), DEFAULT_ASSET)
                                  for v in [*command[1:], log_path])
    if not scoped:
        return None
    try:
        control = json.loads((root / CONTROL).read_text())
        if not isinstance(control, dict) or control.get('schema_version') != 1:
            return 'Unsupported outer workflow control schema.'
    except (OSError, ValueError, AttributeError):
        return 'Missing or invalid outer workflow control; no Mantis Blender execution.'
    phase = control.get('project_phase')
    trial = control.get('bounded_trial')
    if isinstance(trial, dict) and trial.get('active') is True:
        try:
            deadline = datetime.fromisoformat(trial['hard_stop_at'])
            if deadline.tzinfo is None or datetime.now(timezone.utc) >= deadline:
                return 'Bounded trial deadline reached; no further execution.'
            if task_id not in trial.get('allowed_task_ids', []):
                return 'Task is outside the bounded trial allowlist; old tasks remain paused.'
            if not evidence_ok(root, trial.get('authorization_evidence')):
                return 'Bounded trial authorization evidence is absent or changed.'
        except (KeyError, TypeError, ValueError):
            return 'Invalid bounded trial controls; execution remains paused.'
        if phase == 'user_paused':
            phase = 'blockout'
    if phase not in {'proposal', *PHASES} or not isinstance(control.get('tasks'), dict):
        return 'Invalid outer phase or task registry.'
    task = control['tasks'].get(task_id) if task_id else None
    # An explicitly reviewed read-only command is possible even in proposal.
    # Its immutable command/evidence binding avoids an arbitrary --read-only flag.
    inspect = isinstance(task, dict) and task.get('operation') == 'inspect'
    if phase == 'proposal' and not inspect:
        return 'Project is proposal-only: no modeling, animation or new-design rendering.'
    if not isinstance(task, dict):
        return 'No assigned outer modeling task; use an existing authorized task ID.'
    if task.get('scope_revision') != control.get('scope_revision'):
        return 'Task belongs to an obsolete design scope.'
    operation = task.get('operation')
    if task.get('role') not in ROLES.get(operation, set()):
        return 'Role is not assigned to this operation.'
    if not task.get('thread_id'):
        return 'The responsible thread is not recorded.'
    registered = {'A': [control.get('A_thread')], 'P': [control.get('P_thread')], 'B': control.get('B_threads', []),
                  'C': [control.get('C_thread')]}
    if task['thread_id'] not in registered.get(task.get('role'), []):
        return 'Task author is not the registered outer role thread.'
    if operation in MODEL_WRITES:
        if task.get('writes_model') is not True:
            return 'Modeling task must explicitly record model writes.'
        scope = task.get('write_scope')
        if scope not in {'mother_scene', 'isolated_module'}:
            return 'Modeling task needs an explicit write scope.'
        if operation in {'blockout', 'assembly'} and scope != 'mother_scene':
            return 'Overall blockout/assembly must use the registered mother-scene writer.'
        if scope == 'mother_scene' and control.get('mother_scene_writer') != task['thread_id']:
            return 'Only the registered B mother-scene writer may write this candidate.'
    elif task.get('writes_model') is not False:
        return 'Inspection, checks, rendering and export must not save model changes.'
    if command_hash(command) not in task.get('commands_sha256', []):
        return 'Command differs from the reviewed task; verify scope before registering it.'
    if not evidence_ok(root, task.get('task_evidence')):
        return 'Task contract is absent or changed.'
    inputs = task.get('inputs')
    if not isinstance(inputs, list) or not inputs or not all(evidence_ok(root, e) for e in inputs):
        return 'Reviewed script/input files are absent or changed.'
    bound = {(root / e['path']).resolve() for e in inputs}
    for value in command[1:]:
        p = Path(value)
        if p.suffix.lower() in {'.py', '.blend'} and (root / p).resolve() not in bound:
            return 'A script or blend argument is not bound to the assigned task.'
    if inspect:
        if task.get('writes_model') is not False:
            return 'Inspection task must record no model writes.'
        return None
    if operation not in PHASES.get(phase, set()):
        return 'Outer project phase does not allow this task operation.'
    auth = control.get('authorization')
    if not isinstance(auth, dict) or auth.get('kind') not in {
            'confirmed_design', 'explicit_direct_modeling'}:
        return 'No user design confirmation or explicit direct-modeling instruction.'
    if (auth.get('scope_revision') != control.get('scope_revision') or
            not auth.get('user_quote') or not auth.get('source') or
            not evidence_ok(root, auth.get('evidence'))):
        return 'User authorization evidence is incomplete, stale or changed.'
    if auth['kind'] == 'confirmed_design' and not evidence_ok(root, auth.get('design')):
        return 'Confirmed design file/hash is absent or changed.'
    if task.get('authorization_id') != auth.get('id') or not auth.get('id'):
        return 'Task is not bound to the current authorization.'
    if operation in MODEL_WRITES or operation == 'export':
        if control.get('planner_required'):
            assignments = control.get('planning_assignments', {})
            assignment = assignments.get(task.get('planning_assignment_id')) if isinstance(assignments, dict) else None
            if not isinstance(assignment, dict) or assignment.get('status') != 'released':
                return 'No released P module assignment; preserve current work and await the planner.'
            if (assignment.get('planner_thread_id') != control.get('P_thread') or
                    not control.get('P_thread') or
                    assignment.get('B_thread_id') != task['thread_id']):
                return 'P module assignment does not match the registered planner/modeler.'
            if (assignment.get('project_phase') != phase or
                    operation not in assignment.get('operations', []) or
                    assignment.get('write_scope') != task.get('write_scope')):
                return 'Task phase, operation or write scope differs from P module assignment.'
            contract = task.get('planning_contract')
            if (not evidence_ok(root, contract) or contract != assignment.get('planning_contract') or
                    contract not in control.get('approved_planning_contracts', [])):
                return 'P plan contract is absent, changed or not released for this task.'
            if (assignment.get('design_contract') != task.get('design_contract') or
                    not assignment.get('module_ids') or not assignment.get('output_root')):
                return 'P assignment must preserve the design brief and specify modules/output scope.'
        brief = task.get('design_contract')
        if (not evidence_ok(root, brief) or
                brief not in control.get('approved_design_briefs', [])):
            return 'Modeling task is not bound to an A-assigned design/effect brief.'
        criteria = task.get('visual_acceptance')
        if (not isinstance(criteria, list) or not criteria or
                not all(isinstance(v, str) and v.strip() for v in criteria)):
            return 'Modeling task needs explicit visual design acceptance criteria.'
        if auth['kind'] == 'confirmed_design' or control.get('require_concept_reference'):
            refs = task.get('design_references')
            approved = control.get('approved_design_references', [])
            if (not isinstance(refs, list) or not refs or
                    not all(evidence_ok(root, ref) and ref in approved for ref in refs)):
                return 'Modeling task is missing unchanged approved design references.'
            if (control.get('require_concept_reference') and not any(
                    Path(ref['path']).suffix.lower() in {'.png', '.jpg', '.jpeg', '.webp'}
                    for ref in refs)):
                return 'Modeling task must bind an approved concept image, not only text.'
    return None
