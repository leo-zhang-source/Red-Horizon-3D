#!/usr/bin/env python3
"""Local, read-only view of recorded project progress. No agent/model execution."""
import argparse
import copy
import datetime as dt
import fcntl
import hashlib
import json
import mimetypes
import os
import re
import signal
from pathlib import Path
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from urllib.request import urlopen

BATCH = Path(__file__).resolve().parent.parent
STATIC = BATCH / 'previews'


def project_root():
    for parent in Path(__file__).resolve().parents:
        if (parent / 'AGENTS.md').is_file():
            return parent
    raise RuntimeError('找不到项目入口 AGENTS.md')


def iso(timestamp=None):
    return dt.datetime.fromtimestamp(timestamp or time.time(), dt.timezone.utc).isoformat()


def status_of(raw):
    """Failure takes priority over completed; completion is not acceptance."""
    s = str(raw or '').lower()
    if any(x in s for x in ('failed', 'failure', 'rejected')):
        return 'bad', '未通过'
    if any(x in s for x in ('paused', 'stopped', 'stop_all')):
        return 'pause', '已停下'
    if any(x in s for x in ('blocked', 'unmet', 'not_established')):
        return 'warn', '卡住了'
    if any(x in s for x in ('pending', 'not_started', 'not_implemented', 'deferred', 'prepared')):
        return 'muted', '等待后续工作'
    if any(x in s for x in ('completed', 'finished', 'handoff_complete', 'diagnostic_complete')):
        return 'done', '这轮已结束'
    if any(x in s for x in ('running', 'in_progress', 'executing')) or s.endswith('_active'):
        return 'active', '记录显示进行中'
    if any(x in s for x in ('dispatched', 'released', 'accepted')):
        return 'muted', '已安排，进展待更新'
    return 'muted', '暂无明确记录'


class Snapshot:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.cache = {}
        self.assets = {}
        self.sources = {}
        self.warnings = []
        self.lock = threading.RLock()

    def safe(self, relative):
        if not relative or not isinstance(relative, str):
            return None
        path = (self.root / relative).resolve()
        try:
            path.relative_to(self.root)
        except ValueError:
            return None
        if not (relative.startswith('outputs/') or relative.startswith('config/')
                or relative == 'docs/run_registry.json'):
            return None
        return path

    def asset(self, relative):
        path = self.safe(relative)
        if not path or not path.is_file() or path.suffix.lower() not in ('.json', '.md', '.png', '.jpg', '.jpeg', '.webp'):
            return None
        token = hashlib.sha256(relative.encode()).hexdigest()[:24]
        self.assets[token] = relative
        return '/source/' + token

    def read(self, relative):
        path = self.safe(relative)
        if not path:
            self.warnings.append('有一份记录的路径不可读取。')
            return {}
        old = self.cache.get(relative)
        try:
            stat = path.stat()
            stamp = (stat.st_mtime_ns, stat.st_size)
            if old and old['stamp'] == stamp:
                value = old['value']
            else:
                value = json.loads(path.read_text(encoding='utf-8'))
                if not isinstance(value, dict):
                    raise ValueError('记录应为对象')
                self.cache[relative] = {'stamp': stamp, 'value': value, 'mtime': stat.st_mtime}
            self.sources[relative] = {'path': relative, 'updated_at': iso(stat.st_mtime),
                                      'cached': False, 'url': self.asset(relative)}
            return copy.deepcopy(value)
        except (OSError, ValueError) as exc:
            self.warnings.append('记录正在写入或暂时读不到：' + Path(relative).name)
            self.sources[relative] = {'path': relative, 'updated_at': iso(old['mtime']) if old else None,
                                      'cached': True, 'url': self.asset(relative)}
            return copy.deepcopy(old['value']) if old else {}

    def record(self, path):
        value = self.read(path)
        source = self.sources.get(path, {})
        return value, source

    def latest_workflow(self, runs, tag):
        candidates = {k: v for k, v in runs.items() if tag in v.get('tags', [])}
        patterns = {'runtime_candidate': r'^\d{4}-\d\d-\d\d_\d{4}_workflow_runtime_v\d+$',
                    'technical_contract': r'^\d{4}-\d\d-\d\d_\d{4}_(runtime_continuation_plan|s1_runtime_contract)_v\d+$'}
        if tag in patterns:
            for path in (self.root / 'outputs/knowledge/blender_workflow').glob('*'):
                if re.fullmatch(patterns[tag], path.name) and path.is_dir():
                    candidates.setdefault(path.name, {'registration_pending': path.name not in runs})
        for run_id, entry in sorted(candidates.items(), reverse=True):
            base = 'outputs/knowledge/blender_workflow/' + run_id
            path = base + '/data/state.json'
            if self.safe(path) and self.safe(path).is_file():
                state, source = self.record(path)
                source['registration_pending'] = entry.get('registration_pending', False)
                return base, entry, state, source
        return '', {}, {}, {}

    def build(self):
        with self.lock:
            self.sources = {}
            self.warnings = []
            control, ctrl_source = self.record('config/blender_workflow_control.json')
            registry = self.read('docs/run_registry.json')
            runs = registry.get('runs', {})
            paused = control.get('user_pause', {}).get('active') is True or control.get('project_phase') == 'user_paused'
            trial_info = control.get('bounded_trial', {})
            trial_base = str(Path(trial_info.get('plan', {}).get('path', '')).parent.parent)
            trial, trial_source = ({}, {})
            if trial_base.startswith('outputs/'):
                trial, trial_source = self.record(trial_base + '/data/state.json')
            trial_active = trial_info.get('active') is True
            runtime_base, runtime_entry, runtime, runtime_source = self.latest_workflow(runs, 'runtime_candidate')
            plan_base, plan_entry, plan, plan_source = self.latest_workflow(runs, 'implementation_plan')
            pbase, pentry, pstate, psource = self.latest_workflow(runs, 'technical_contract')
            fresh, fresh_source = {}, {}
            fresh_path = runtime_base + '/data/fresh_roles.json'
            if runtime_base and self.safe(fresh_path).is_file():
                fresh, fresh_source = self.record(fresh_path)
            quality = trial.get('quality', {})
            trial_failed = quality.get('stage_passed') is False or status_of(trial.get('status'))[0] == 'bad'
            runtime_kind, runtime_label = status_of(runtime.get('status') or runtime_entry.get('status'))

            if ctrl_source.get('cached') or not control:
                title, subtitle, kind = '当前状态需要核实', '控制记录暂时读不到。下面保留最后读到的内容，不能据此判断已经恢复工作。', 'warn'
            elif trial_active:
                title, subtitle, kind = '登记了限范围试验', '只允许本次试验范围。是否正在执行，要看下面各人的最新记录。', 'warn'
            elif paused:
                title, subtitle, kind = '模型制作已暂停', '上次检查没有通过，候选和检查记录都已保留。现在等待下一步安排。' if trial_failed else '制作开关处于暂停状态。下面显示各分工最后留下的进展。', 'pause'
            else:
                title, subtitle, kind = '查看最新工作记录', '制作开关未暂停。各分工是否正在工作，以近期记录为准。', 'active'

            roles = []
            def add(role_id, name, responsibility, text, source, raw='', thread=None, assignment=None):
                state_kind, label = status_of(raw)
                stale = True
                if source.get('updated_at'):
                    stale = time.time() - dt.datetime.fromisoformat(source['updated_at']).timestamp() > 900
                if paused and not trial_active and role_id != 'D':
                    label, state_kind = '制作暂停中', 'pause'
                elif state_kind == 'active' and stale:
                    label, state_kind = '等待新记录', 'muted'
                if source.get('cached'):
                    label, state_kind = '记录暂时读不到', 'warn'
                roles.append({'id': role_id, 'name': name, 'responsibility': responsibility,
                              'summary': text, 'kind': state_kind, 'label': label, 'raw_status': raw,
                              'source': source, 'thread': thread, 'assignment': assignment, 'old_record': stale})

            add('A', '设计师', '决定做成什么样', '已有确认过的设计，保留原设计要求。' if control.get('authorization', {}).get('kind') == 'confirmed_design' else '设计进展以现有任务文件为准。',
                ctrl_source, 'completed_design' if control.get('authorization', {}).get('kind') == 'confirmed_design' else '', control.get('A_thread'))
            add('P', '计划师', '拆工作、安排交接', '最近已写好流程工具试验的任务说明。' if pstate else ('上一轮试验已收尾；后续工作需要重新安排。' if trial.get('stopped_at') else '负责把设计拆成可交接的工作，分给制作和检查。'),
                psource or trial_source or ctrl_source, pstate.get('status') or trial.get('status', ''), control.get('P_thread'))
            coord_path = control.get('current_planning_ref')
            coord = self.read(coord_path) if coord_path else {}
            known = {'B_SURFACE': ('外壳与装配', '把各部件装进整体'), 'B_WEAPONS': ('武器制作', '制作武器相关部件'), 'B_CORE': ('核心制作', '制作核心与连接部件')}
            assignments = control.get('planning_assignments', {})
            for index, thread in enumerate(control.get('B_threads', [])):
                coord_key = next((k for k in known if isinstance(coord.get(k), dict) and coord[k].get('thread_id') == thread), '')
                name, responsibility = known.get(coord_key, ('制作 ' + str(index + 1), '制作获派的部件'))
                choices = [(k, a) for k, a in assignments.items() if a.get('B_thread_id') == thread]
                aid, assignment = choices[-1] if choices else ('', {})
                base = assignment.get('output_root', '')
                state, source = self.record(base + '/data/state.json') if base else ({}, ctrl_source)
                raw = state.get('status') or state.get('phase') or assignment.get('status', '')
                summary = '上一项工作已留下记录，详细结果可展开查看。'
                if base == trial.get('B_output'):
                    summary = '已有核心部件候选；检查发现结构问题，这轮未通过。' if trial_failed else '已有核心部件候选，验收结果见检查记录。'
                elif base == trial.get('assembly_output'):
                    summary = '已做试装；整体重开和看图检查尚未完成。' if quality.get('context_reopen_and_visuals') == 'not executed' else '负责在整体场景里试装，结果以本轮记录为准。'
                elif 'paused' in str(raw):
                    summary = '武器底座的准备工作已停；这轮没有生成新模型。' if coord_key == 'B_WEAPONS' and state.get('model_used') == 0 else '工作停在上一份任务记录处，等待后续安排。'
                add('B' + str(index + 1), name, responsibility, summary, source, raw, thread, aid)
            cthread = control.get('C_thread')
            choices = [(k, a) for k, a in assignments.items() if a.get('B_thread_id') == cthread]
            caid, ca = choices[-1] if choices else ('', {})
            cstate, csource = self.record(ca['output_root'] + '/data/state.json') if ca.get('output_root') else ({}, ctrl_source)
            add('C', '独立检查', '对照要求检查成品', '这轮模型检查未通过，问题已记录。' if trial_failed else '检查结果以实际模型与图像证据为准。',
                csource, cstate.get('status', ''), cthread, caid)
            add('D', '排障与改进', '找原因、验证改法', '流程工具候选未通过，目前没有启用。' if runtime_kind == 'bad' else '查看最近一次流程改进记录。',
                runtime_source, runtime.get('status', ''), control.get('D_thread'))
            roles[-1]['identity_note'] = '尚未登记独立 D 聊天；此处展示流程改进工作的记录。' if not control.get('D_thread') else ''
            if not control.get('D_thread'):
                roles[-1]['label'] = '控制文件尚未登记'
                roles[-1]['kind'] = 'muted'
                roles[-1]['summary'] = '未读到 D 聊天登记。最近的流程工具试验未通过。' if runtime_kind == 'bad' else '未读到 D 聊天登记。这里汇总已有的流程改进记录。'

            # Newly created visible role chats can precede migration of the production control.
            # Show their handoff work without granting them production authority.
            handoff_markers = {'A': '_a_design_handoff_', 'P': '_fresh_roles_handoff_',
                               'B1': '_b1_surface_handoff_', 'B2': '_b2_weapons_handoff_',
                               'B3': '_b3_core_handoff_', 'C': '_c_review_handoff_', 'D': '_d_boundary_diagnostic_'}
            for role in roles:
                receipt = fresh.get('roles', {}).get(role['id'])
                if not receipt or not receipt.get('id'):
                    continue
                role['thread'] = receipt['id']
                role['identity_note'] = '新聊天已建立，当前仍是只读交接；制作控制尚未迁移。' if fresh.get('control_not_migrated') else '新聊天身份来自角色交接记录。'
                role['assignment'] = None
                role['source'] = fresh_source
                role['raw_status'] = fresh.get('status', '')
                role['kind'], role['label'] = 'warn', '新聊天在交接'
                role['summary'] = '新聊天已建立，正在接续原来的工作记录，尚未开工。'
                marker = handoff_markers[role['id']]
                dirs = sorted((self.root / 'outputs/knowledge/blender_workflow').glob('*' + marker + '*'), reverse=True)
                dirs = [p for p in dirs if p.name[:15] >= Path(runtime_base).name[:15]]
                for directory in dirs[:1]:
                    record_path = next((p for p in (directory / 'data/state.json', directory / 'data/handoff.json', directory / 'data/registry_metadata.json') if p.is_file()), None)
                    if record_path:
                        handoff, source = self.record(str(record_path.relative_to(self.root)))
                        role['source'] = source
                        role['raw_status'] = handoff.get('status', '')
                        ended = any(k in role['raw_status'] for k in ('complete', 'ready'))
                        if ended:
                            role['kind'], role['label'] = 'muted', '已交接，未开工'
                            role['summary'] = '原有成果和问题已整理给新聊天，等待下一份具体任务。'
                            if role['id'] == 'A':
                                role['summary'] = '已接续原设计和确认记录，这次没有制作新模型。'
                            if role['id'] == 'P':
                                role['summary'] = '已整理各分工交接；还没有派发新的模型制作任务。'
                            if role['id'] == 'D':
                                role['summary'] = '已完成一次流程排障分析，具体改法还需要验证。'
                                role['label'] = '排障分析已完成'
                if role['id'] == 'C' and receipt.get('qualified_for_isolated_review') is False:
                    role['summary'] = '新检查聊天已建立，但材料隔离仍未通过验证。'
                    role['label'], role['kind'] = '隔离待验证', 'warn'
                role['old_record'] = bool(role['source'].get('updated_at')) and time.time() - dt.datetime.fromisoformat(role['source']['updated_at']).timestamp() > 900

            steps = [
                {'name': '确定设计', 'note': '已有确认设计' if control.get('authorization', {}).get('kind') == 'confirmed_design' else '确认情况待核实', 'kind': 'done' if control.get('authorization', {}).get('kind') == 'confirmed_design' else 'muted'},
                {'name': '安排工作', 'note': '已有任务安排' if assignments else '等待安排', 'kind': 'done' if assignments else 'muted'},
                {'name': '制作与试装', 'note': '已有候选，尚未验收' if trial.get('candidate') else '查看制作记录', 'kind': 'warn'},
                {'name': '独立检查', 'note': '本轮未通过' if trial_failed else '以检查记录为准', 'kind': 'bad' if trial_failed else 'muted'},
                {'name': '交付给你', 'note': '还未到最终交付' if quality.get('stage_passed') is not True else '阶段通过不等于最终交付', 'kind': 'muted'}]
            issues = []
            if trial_failed:
                issues.append({'title': '模型还需要修正', 'body': '上次检查仍发现结构问题，这份候选不能当成合格成品。', 'kind': 'bad', 'source': trial_source})
            if runtime_kind == 'bad':
                body = '试验中出现停止收尾时，排队工作又启动的问题。候选已停下，未用于正式流程。' if Path(runtime_base).name == '2026-10-09_2158_workflow_runtime_v01' else '最近一轮流程工具候选未通过，具体原因见对应记录。'
                issues.append({'title': '流程工具试验没通过', 'body': body, 'kind': 'bad', 'source': runtime_source})
            elif runtime_kind == 'active':
                issues.append({'title': '流程工具正在继续试验', 'body': '新一轮修正和复核已有进行中的记录，还不能算正式通过。', 'kind': 'warn', 'source': runtime_source})
            if runtime.get('strict_isolation') == 'not_established' or fresh.get('roles', {}).get('C', {}).get('qualified_for_isolated_review') is False:
                issues.append({'title': '检查聊天的隔离还没落实', 'body': '“独立检查”是角色分工；检查者是否只能接触给定材料，还没有完成验证。', 'kind': 'warn', 'source': runtime_source})
            if not issues:
                issues.append({'title': '没有读到新的阻塞记录', 'body': '这只说明当前文件没有记录问题，不代表检查已全部通过。', 'kind': 'muted', 'source': ctrl_source})

            images = []
            for path in trial.get('first_images', {}).get('paths', [])[:3]:
                url = self.asset(path)
                if url:
                    images.append({'url': url, 'name': {'full_core': '核心整体', 'carrier06_top': '部件俯视', 'carrier06_low': '部件低角度'}.get(Path(path).stem, '候选视图')})
            events = []
            if fresh:
                events.append({'time': fresh.get('created_at') or fresh_source.get('updated_at'), 'title': '新角色聊天已经建立，开始交接', 'body': '各分工在接续已有成果；模型制作仍未恢复。' if not fresh.get('production_resume_effective') else '是否可以制作，仍以制作控制记录为准。', 'kind': 'warn', 'source': fresh_source})
            if runtime:
                events.append({'time': runtime.get('last_updated') or runtime_source.get('updated_at'), 'title': '流程工具试验未通过，未启用' if runtime_kind == 'bad' else '流程工具记录有更新', 'body': '这一项是流程工具的结果，不是模型制作的验收结果。', 'kind': runtime_kind, 'source': runtime_source})
            if plan:
                events.append({'time': plan_source.get('updated_at'), 'title': '优化计划记录已更新', 'body': '计划和实施结果分别记录；写好计划不代表已完成实施。', 'kind': 'muted', 'source': plan_source})
            if trial.get('stopped_at'):
                events.append({'time': trial['stopped_at'], 'title': '模型试验结束，保留候选与问题', 'body': '此轮未通过；制作恢复暂停。', 'kind': 'pause', 'source': trial_source})
            events.sort(key=lambda e: e.get('time') or '', reverse=True)
            source_values = list(self.sources.values())
            payload = {'project': 'Red Horizon 3D', 'title': title, 'subtitle': subtitle, 'kind': kind,
                       'paused': paused, 'trial_active': trial_active, 'steps': steps, 'roles': roles,
                       'issues': issues, 'images': images, 'events': events,
                       'sources': source_values, 'warnings': list(dict.fromkeys(self.warnings)),
                       'model_updated_at': trial_source.get('updated_at') or ctrl_source.get('updated_at'),
                       'workflow_updated_at': runtime_source.get('updated_at'),
                       'workflow': {'kind': runtime_kind, 'label': runtime_label, 'source': runtime_source,
                                    'isolation': runtime.get('strict_isolation', 'unknown'), 'promoted': runtime.get('production_promoted')},
                       'next': ('先完成流程工具验证和新聊天交接；制作控制仍处于暂停。' if fresh else '先弄清失败原因，再由 P 安排可执行的下一步。模型恢复仍需你的明确指示。') if paused else '按最新任务安排继续；各分工写入记录后，本页会自动更新。'}
            payload['revision'] = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]
            payload['checked_at'] = iso()
            return payload


class Handler(BaseHTTPRequestHandler):
    server_version = 'ProgressDashboard/1'

    def log_message(self, fmt, *args):
        # Polling is intentionally quiet; errors still go to the server log.
        if len(args) > 1 and str(args[1]) not in ('200', '304'):
            super().log_message(fmt, *args)

    def reply(self, data, content_type, status=200):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; frame-ancestors 'none'")
        self.send_header('Referrer-Policy', 'no-referrer')
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(data)

    def do_HEAD(self):
        self.do_GET()

    def do_POST(self):
        self.reply(b'Read only', 'text/plain', 405)

    do_PUT = do_POST
    do_DELETE = do_POST
    do_PATCH = do_POST

    def do_GET(self):
        host = self.headers.get('Host', '').split(':')[0]
        if host not in ('127.0.0.1', 'localhost'):
            self.reply(b'Local access only', 'text/plain', 403)
            return
        path = urlsplit(self.path).path
        if path == '/api/health':
            self.reply(json.dumps({'service': 'red-horizon-progress', 'batch': BATCH.name}).encode(), 'application/json')
        elif path == '/api/snapshot':
            data = self.server.snapshot.build()
            self.reply(json.dumps(data, ensure_ascii=False).encode(), 'application/json; charset=utf-8')
        elif path in ('/', '/index.html', '/app.js', '/style.css'):
            name = 'index.html' if path == '/' else path[1:]
            self.reply((STATIC / name).read_bytes(), {'html': 'text/html', 'js': 'text/javascript', 'css': 'text/css'}[name.split('.')[-1]] + '; charset=utf-8')
        elif path.startswith('/source/'):
            token = path.removeprefix('/source/') if hasattr(str, 'removeprefix') else path[len('/source/'):]
            with self.server.snapshot.lock:
                relative = self.server.snapshot.assets.get(token)
                file = self.server.snapshot.safe(relative)
            if not file or not file.is_file():
                self.reply(b'Not found', 'text/plain', 404)
                return
            mime = mimetypes.guess_type(str(file))[0] or 'text/plain'
            if file.suffix in ('.md', '.json'):
                mime = 'text/plain; charset=utf-8'
            self.reply(file.read_bytes(), mime)
        else:
            self.reply(b'Not found', 'text/plain', 404)


def make_server(root, port=0):
    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    server.daemon_threads = True
    server.snapshot = Snapshot(root)
    return server


def healthy(url):
    try:
        with urlopen(url + 'api/health', timeout=1) as response:
            result = json.load(response)
            return result.get('service') == 'red-horizon-progress' and result.get('batch') == BATCH.name
    except (OSError, ValueError):
        return False


def start(open_browser=False):
    # A rapid double-click must not create two servers.
    with (BATCH / 'data/launcher.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return start_locked(open_browser)


def start_locked(open_browser=False):
    info_path = BATCH / 'data/server.json'
    if info_path.exists():
        try:
            info = json.loads(info_path.read_text())
            if healthy(info['url']):
                print(info['url'])
                if open_browser:
                    subprocess.run(['open', info['url']], check=True)
                return
        except (OSError, ValueError, KeyError):
            pass
    token = str(time.time_ns())
    ready = BATCH / ('data/ready_' + token + '.json')
    log = (BATCH / ('logs/server_' + token + '.log')).open('ab')
    subprocess.Popen([sys.executable, str(Path(__file__).resolve()), 'serve', '--ready', str(ready)],
                     cwd=str(project_root()), stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True)
    log.close()
    for _ in range(60):
        if ready.exists():
            info = json.loads(ready.read_text())
            if healthy(info['url']):
                info_path.write_text(json.dumps(info, indent=2) + '\n')
                print(info['url'])
                if open_browser:
                    subprocess.run(['open', info['url']], check=True)
                return
        time.sleep(.1)
    raise RuntimeError('网站启动未在 6 秒内就绪，请查看本批次 logs/server 日志')


def stop():
    path = BATCH / 'data/server.json'
    if not path.exists():
        print('没有记录正在运行的网站服务。')
        return
    info = json.loads(path.read_text())
    if not healthy(info['url']):
        print('网站服务已停止。')
        return
    command = subprocess.run(['ps', '-p', str(info['pid']), '-o', 'command='], capture_output=True, text=True, check=False).stdout
    if str(Path(__file__).resolve()) not in command or ' serve ' not in command:
        raise RuntimeError('进程身份与本网站不一致，未停止任何进程')
    os.kill(info['pid'], signal.SIGTERM)
    for _ in range(30):
        if not healthy(info['url']):
            print('本网站服务已停止；模型和其他任务未受影响。')
            return
        time.sleep(.1)
    raise RuntimeError('已发送停止请求，但服务仍可访问')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['start', 'stop', 'serve', 'snapshot'])
    parser.add_argument('--open', action='store_true')
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--ready')
    args = parser.parse_args()
    if args.action == 'start':
        start(args.open)
    elif args.action == 'stop':
        stop()
    elif args.action == 'snapshot':
        print(json.dumps(Snapshot(project_root()).build(), ensure_ascii=False, indent=2))
    else:
        try:
            server = make_server(project_root(), args.port)
        except OSError:
            server = make_server(project_root(), 0)
        url = 'http://127.0.0.1:%d/' % server.server_port
        if args.ready:
            Path(args.ready).write_text(json.dumps({'pid': os.getpid(), 'url': url, 'started_at': iso()}, indent=2))
        print(url, flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()


if __name__ == '__main__':
    main()
