"""Exercise outer-task gating with an inert fake executable, never Blender."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
from blender_workflow_guard import preflight, command_hash


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.asset = self.root / 'outputs/art/assets/mantis_lux/test'
        self.asset.mkdir(parents=True)
        (self.root / 'config').mkdir()
        (self.root / 'AGENTS.md').write_text('Test fixture only')
        (self.root / 'tools').mkdir()
        for name in ['project_journal.py', 'blender_workflow_guard.py']:
            shutil.copy2(TOOLS / name, self.root / 'tools' / name)
        self.marker = self.root / 'executed'
        self.exe = self.root / 'bin/Blender'
        self.exe.parent.mkdir()
        self.exe.write_text('#!' + sys.executable + '\nfrom pathlib import Path\n'
                            'Path(' + repr(str(self.marker)) + ').write_text("executed")\n')
        self.exe.chmod(0o755)
        self.worker = self.asset / 'worker.py'
        self.worker.write_text('# inert fixture, no Blender API\n')
        self.command = [str(self.exe), '--python', str(self.worker)]
        self.log = self.asset / 'logs/check.log'
        for name in ['contract.md', 'user.md', 'design.md', 'brief.md', 'concept.png']:
            (self.root / name).write_text('Test evidence: ' + name)
        self.auth = {'id': 'approval1', 'kind': 'confirmed_design',
                     'scope_revision': 'r1', 'user_quote': 'fixture approval',
                     'source': 'synthetic test, not real user approval',
                     'evidence': self.ev('user.md'), 'design': self.ev('design.md')}
        self.task = {'operation': 'module', 'role': 'B', 'thread_id': 'B1',
                     'writes_model': True, 'write_scope': 'isolated_module',
                     'design_contract': self.ev('brief.md'),
                     'design_references': [self.ev('design.md'), self.ev('concept.png')],
                     'visual_acceptance': ['Compare main silhouette and support to approved concept'],
                     'scope_revision': 'r1', 'authorization_id': 'approval1',
                     'task_evidence': self.ev('contract.md'),
                     'inputs': [self.ev(self.worker)],
                     'commands_sha256': [command_hash(self.command)]}
        self.control = {'schema_version': 1, 'project_phase': 'production',
                        'scope_revision': 'r1', 'authorization': self.auth,
                        'tasks': {'task1': self.task}, 'A_thread': 'A1',
                        'B_threads': ['B1'], 'C_thread': 'C1'}
        self.control.update(approved_design_briefs=[self.ev('brief.md')],
                            approved_design_references=copy.deepcopy(self.task['design_references']),
                            require_concept_reference=True, mother_scene_writer=None)
        self.save()

    def ev(self, name):
        p = self.root / name
        return {'path': str(p.relative_to(self.root)),
                'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}

    def save(self):
        (self.root / 'config/blender_workflow_control.json').write_text(json.dumps(self.control))

    def decision(self, task_id='task1', command=None):
        self.save()
        return preflight(self.root, command or self.command, self.log, task_id)

    def test_authorized_module_and_repeated_run(self):
        self.assertIsNone(self.decision())
        self.assertIsNone(self.decision())

    def test_proposal_denies_old_next_action_and_quality_pass(self):
        self.control.update(project_phase='proposal', next_action='build',
                            author_checks='passed', candidate='old.blend')
        self.assertIn('proposal', self.decision())

    def test_proposal_denies_even_an_old_permit(self):
        self.control['project_phase'] = 'proposal'
        self.assertIsNotNone(self.decision())

    def test_proposal_without_task_denies(self):
        self.control.update(project_phase='proposal', tasks={})
        self.assertIsNotNone(self.decision(None))

    def test_inspection_is_bound_and_read_only(self):
        self.control.update(project_phase='proposal', authorization=None)
        self.task.update(operation='inspect', writes_model=False, role='A', thread_id='A1')
        self.assertIsNone(self.decision())
        self.task['writes_model'] = True
        self.assertIsNotNone(self.decision())

    def test_no_authorization_denies(self):
        self.control['authorization'] = None
        self.assertIsNotNone(self.decision())

    def test_no_task_denies(self):
        self.assertIsNotNone(self.decision(None))

    def test_new_scope_rejects_old_task(self):
        self.control['scope_revision'] = 'r2'
        self.assertIsNotNone(self.decision())

    def test_changed_confirmed_design_denies(self):
        (self.root / 'design.md').write_text('changed')
        self.assertIsNotNone(self.decision())

    def test_changed_script_denies_same_command(self):
        self.worker.write_text('changed implementation')
        self.assertIsNotNone(self.decision())

    def test_command_change_denies(self):
        self.assertIsNotNone(self.decision(command=self.command + ['--python-expr', 'bad']))

    def test_author_role_cannot_take_module_work(self):
        self.task.update(role='A', thread_id='A1')
        self.assertIsNotNone(self.decision())

    def test_unregistered_B_thread_denies(self):
        self.task['thread_id'] = 'not_a_real_B'
        self.assertIsNotNone(self.decision())

    def test_B_assembly_requires_registered_writer(self):
        self.control['project_phase'] = 'assembly'
        self.task.update(operation='assembly', write_scope='mother_scene')
        self.assertIsNotNone(self.decision())
        self.control['mother_scene_writer'] = 'B1'
        self.assertIsNone(self.decision())

    def test_C_cannot_assemble_even_if_registered_as_writer(self):
        self.control['project_phase'] = 'assembly'
        self.control['mother_scene_writer'] = 'C1'
        self.task.update(operation='assembly', role='C', thread_id='C1')
        self.assertIsNotNone(self.decision())

    def test_only_B_can_make_overall_blockout(self):
        self.control.update(project_phase='blockout', mother_scene_writer='B1')
        self.task.update(operation='blockout', write_scope='mother_scene')
        self.assertIsNone(self.decision())
        for role in ['A', 'C']:
            with self.subTest(role=role):
                self.task.update(role=role, thread_id=role+'1')
                self.control['mother_scene_writer'] = role+'1'
                self.assertIsNotNone(self.decision())

    def test_A_cannot_render_or_export_models(self):
        self.control['project_phase'] = 'assembly'
        self.task.update(role='A', thread_id='A1', writes_model=False)
        for op in ['render', 'export', 'check']:
            with self.subTest(operation=op):
                self.task['operation'] = op
                self.assertIsNotNone(self.decision())

    def test_C_checks_and_view_renders_are_readonly(self):
        self.task.update(role='C', thread_id='C1')
        for op in ['check', 'render', 'inspect']:
            with self.subTest(operation=op):
                self.task.update(operation=op, writes_model=False)
                self.assertIsNone(self.decision())
                for flag in [True, None]:
                    self.task['writes_model'] = flag
                    self.assertIsNotNone(self.decision())

    def test_B_export_is_assigned_and_cannot_save_model(self):
        self.control['project_phase'] = 'assembly'
        self.task.update(operation='export', writes_model=False)
        self.assertIsNone(self.decision())
        self.task['writes_model'] = True
        self.assertIsNotNone(self.decision())

    def test_model_writes_require_explicit_flag_and_scope(self):
        self.task.pop('writes_model')
        self.assertIsNotNone(self.decision())
        self.task['writes_model'] = True
        self.task.pop('write_scope')
        self.assertIsNotNone(self.decision())

    def test_effect_brief_must_be_unchanged_and_assigned_by_A(self):
        self.control['approved_design_briefs'] = []
        self.assertIsNotNone(self.decision())
        self.control['approved_design_briefs'] = [self.ev('brief.md')]
        (self.root/'brief.md').write_text('changed effect')
        self.assertIsNotNone(self.decision())

    def test_missing_or_empty_visual_criteria_denies(self):
        for invalid in [None, [], [''], 'count passed']:
            self.task['visual_acceptance'] = invalid
            self.assertIsNotNone(self.decision())

    def test_confirmed_design_requires_actual_approved_reference(self):
        self.task['design_references'] = []
        self.assertIsNotNone(self.decision())
        self.task['design_references'] = [self.ev('contract.md')]
        self.assertIsNotNone(self.decision())

    def test_text_only_or_changed_concept_denies(self):
        self.task['design_references'] = [self.ev('design.md')]
        self.assertIsNotNone(self.decision())
        self.task['design_references'].append(self.ev('concept.png'))
        (self.root/'concept.png').write_text('unapproved shape')
        self.assertIsNotNone(self.decision())

    def test_explicit_direct_modeling_does_not_need_design_file(self):
        self.auth['kind'] = 'explicit_direct_modeling'
        self.auth.pop('design')
        self.control['require_concept_reference'] = False
        self.task.pop('design_references')
        self.assertIsNone(self.decision())

    def release_planner_assignment(self):
        (self.root/'plan.md').write_text('P fixture module plan and self/independent checks')
        plan=self.ev('plan.md')
        self.control.update(P_thread='P1', planner_required=True,
                            approved_planning_contracts=[plan])
        self.control['planning_assignments']={'module1':{
            'status':'released','planner_thread_id':'P1','B_thread_id':'B1',
            'project_phase':'production','operations':['module'],
            'write_scope':'isolated_module','planning_contract':plan,
            'design_contract':self.ev('brief.md'),'module_ids':['hull'],
            'output_root':'outputs/art/assets/mantis_lux/test'}}
        self.task.update(planning_assignment_id='module1',planning_contract=plan)

    def test_P_only_readonly_inspection_not_modeling(self):
        self.control['P_thread']='P1'
        self.task.update(role='P',thread_id='P1')
        for op in ['blockout','module','assembly','render','check','export']:
            self.task['operation']=op
            self.assertIsNotNone(self.decision())
        self.task.update(operation='inspect',writes_model=False)
        self.assertIsNone(self.decision())

    def test_immediate_transition_blocks_old_B_build_until_P_assigns(self):
        self.control.update(planner_required=True,P_thread='P1')
        self.assertIsNotNone(self.decision())
        self.task.update(operation='check',writes_model=False)
        self.assertIsNone(self.decision())

    def test_B_released_P_module_plan_runs(self):
        self.release_planner_assignment()
        self.assertIsNone(self.decision())

    def test_changed_P_plan_and_unreleased_assignment_deny(self):
        self.release_planner_assignment()
        assignment=self.control['planning_assignments']['module1']
        assignment['status']='draft'
        self.assertIsNotNone(self.decision())
        assignment['status']='released'
        (self.root/'plan.md').write_text('changed plan')
        self.assertIsNotNone(self.decision())

    def test_wrong_planner_modeler_phase_or_scope_deny(self):
        self.release_planner_assignment()
        assignment=self.control['planning_assignments']['module1']
        for key,value in [('planner_thread_id','A1'),('B_thread_id','B2'),
                          ('project_phase','blockout'),('write_scope','mother_scene'),
                          ('operations',['assembly']),('module_ids',[]),('output_root','')]:
            with self.subTest(field=key):
                old=assignment[key];assignment[key]=value
                self.assertIsNotNone(self.decision());assignment[key]=old

    def test_multiple_isolated_B_modules_can_share_blockout_phase(self):
        self.release_planner_assignment()
        self.control.update(project_phase='blockout',B_threads=['B1','B2'])
        a=self.control['planning_assignments']['module1'];a['project_phase']='blockout'
        self.assertIsNone(self.decision())
        self.control['planning_assignments']['module2']={**a,'B_thread_id':'B2','module_ids':['core'],'output_root':'other_module'}
        self.task.update(thread_id='B2',planning_assignment_id='module2')
        self.assertIsNone(self.decision())

    def test_early_assembly_still_requires_P_and_single_B_writer(self):
        self.release_planner_assignment()
        self.control.update(project_phase='blockout',mother_scene_writer='B1')
        self.control['planning_assignments']['module1'].update(project_phase='blockout',operations=['assembly'],write_scope='mother_scene')
        self.task.update(operation='assembly',write_scope='mother_scene')
        self.assertIsNone(self.decision())
        self.control['mother_scene_writer']='B2'
        self.assertIsNotNone(self.decision())

    def test_same_scope_fix_reuses_existing_approval(self):
        auth_before = copy.deepcopy(self.auth)
        self.worker.write_text('reviewed local fix')
        self.task['inputs'] = [self.ev(self.worker)]
        self.assertIsNone(self.decision())
        self.assertEqual(auth_before, self.auth)

    def test_missing_control_denies_scoped_command(self):
        (self.root / 'config/blender_workflow_control.json').unlink()
        self.assertIsNotNone(preflight(self.root, self.command, self.log))

    def test_malformed_control_denies(self):
        (self.root / 'config/blender_workflow_control.json').write_text('[]')
        self.assertIsNotNone(preflight(self.root, self.command, self.log))

    def test_unrelated_commands_unchanged(self):
        self.assertIsNone(preflight(self.root, ['python3', str(self.worker)], self.log))
        self.assertIsNone(preflight(self.root, [str(self.exe), '--version'], self.root/'log.txt'))
        self.assertIsNone(preflight(self.root, [str(self.exe), 'outputs/art/assets/other/x.blend'], self.root/'other.log'))

    def journal(self, log, task=True, command=None):
        cmd = [sys.executable, str(self.root/'tools/project_journal.py'),
               '--store', str(self.root/'journal'), 'run', '--log', str(log)]
        if task:
            cmd += ['--blender-task', 'task1']
        return subprocess.run(cmd + ['--'] + (command or self.command),
                              cwd=self.root, capture_output=True, text=True)

    def test_real_entry_blocks_before_executable_and_preserves_log(self):
        self.control['project_phase'] = 'proposal'
        self.save()
        result = self.journal(self.log)
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertFalse(self.marker.exists())
        original = self.log.read_bytes()
        self.assertIn(b'WORKFLOW_BLOCKED', original)
        again = self.journal(self.log)
        self.assertNotEqual(again.returncode, 0)
        self.assertEqual(self.log.read_bytes(), original)

    def test_real_entry_executes_authorized_inert_command(self):
        result = self.journal(self.log)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(self.marker.exists())

    def test_journal_unrelated_command_and_error_capture(self):
        good = self.journal(self.root/'ordinary.log', False, [sys.executable, '-c', 'print("ok")'])
        self.assertEqual(good.returncode, 0)
        bad = self.journal(self.root/'ordinary_error.log', False, [sys.executable, '-c', 'raise SystemExit(7)'])
        self.assertEqual(bad.returncode, 7)
        self.assertIn('exit_code=7', (self.root/'journal/ERROR_LOG.md').read_text())


if __name__ == '__main__':
    unittest.main(verbosity=2)
