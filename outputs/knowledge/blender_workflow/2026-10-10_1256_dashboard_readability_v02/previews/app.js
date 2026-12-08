'use strict';
const $ = selector => document.querySelector(selector);
let snapshot = null, revision = null, busy = false, timer = null, lastSuccess = null;
const escapeHTML = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const date = value => value ? new Intl.DateTimeFormat('zh-CN', {timeZone:'America/Los_Angeles',month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit',hour12:false}).format(new Date(value)) : '暂无时间';
const clock = value => new Intl.DateTimeFormat('zh-CN',{timeZone:'America/Los_Angeles',hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false}).format(new Date(value));
const age = value => {
  if (!value) return '时间未记录';
  const minutes = Math.max(0, Math.floor((Date.now()-Date.parse(value))/60000));
  if (minutes < 1) return '刚刚更新';
  if (minutes < 60) return `${minutes} 分钟前记录`;
  if (minutes < 1440) return `${Math.floor(minutes/60)} 小时前记录`;
  return `${Math.floor(minutes/1440)} 天前记录`;
};
const badge = (kind, text) => `<span class="badge ${escapeHTML(kind)}">${escapeHTML(text)}</span>`;
function roleExplanation(role) {
  const label = role.label || '';
  if (role.source.cached) return '这份记录暂时读不到，先保留上次的内容；等文件恢复后，这里会自动更新。';
  if (label === '隔离待验证') return '还要确认这个检查聊天只能接触本次交给它的材料，不会受到旧聊天和项目积累的影响。这一步没有验证好，就不能把它当成已经隔离的检查者。';
  if (label === '排障分析已完成') return '这表示问题分析已经做过了。改法是否有效，还要看实际试验和检查结果；光有分析报告，不代表问题已经修好。';
  if (label === '已交接，未开工') {
    if (role.id === 'A') return '后续制作要继续对照已经确认的设计。涉及外形、比例或连接关系的变化，仍由设计师判断。';
    if (role.id === 'P') return '接下来要把具体做什么、允许改哪里、由谁检查说清楚，再交给对应的制作聊天。';
    if (role.id === 'B1') return '接下来等计划师明确：这轮改哪些外壳或推进部件，怎样装进整体，以及装配后要检查什么。拿到交接资料，还不等于开始制作。';
    if (role.id === 'B2') return '接下来等计划师明确：这轮处理哪些武器部件，原有尺寸和连接要保留什么，以及做完后怎样复查。';
    return '接下来要等计划师给出明确任务：改哪个部件、保留哪些东西、做好后怎么检查。拿到交接资料，还不等于开始制作。';
  }
  if (label === '新聊天在交接') return '交接就是把旧成果、已发现的问题和还没做完的事情交给新聊天。这里尚未收到开工记录；具体做到哪一步，要以新的任务记录为准。';
  if (label.includes('暂停') || label === '已停下') return '这份记录保留的是停下来之前的进展。后续恢复、修正和检查，需要继续按具体任务安排进行。';
  if (role.kind === 'bad') return '这一轮仍有问题没有通过检查，需要先处理对应问题再复验，不能把现有结果直接当成合格成品。';
  if (role.kind === 'active') return '记录里显示这项工作正在推进。后续有新的成果、问题或检查结果写下来，这张卡片就会跟着更新。';
  return '下面的时间是这份工作记录最后更新的时间。点开卡片，可以核对对应任务和原始记录。';
}
function issueExplanation(issue) {
  if (issue.title === '模型还需要修正') return '接下来要针对检查发现的问题做局部修正，再重新检查。已经保留的设计、候选和检查依据，可以继续用于对照。';
  if (issue.title === '检查聊天的隔离还没落实') return '需要实际确认它能读什么、不能读什么。仅仅新开一个聊天，还不能证明它已经独立、干净。';
  if (issue.title === '流程工具正在继续试验') return '要等这轮修正和复核留下明确结果，才能判断工具是否可以正式使用。';
  if (issue.title === '流程工具试验没通过') return '先查清这次失败的原因，再根据后续任务决定怎么修，不能把试验结束算成问题解决。';
  return '';
}
function sourceHTML(source) {
  if (!source || !source.path) return '<p>没有读到对应的记录文件。</p>';
  return `<div class="dialog-source"><p>文件最后更新：${escapeHTML(date(source.updated_at))}（洛杉矶时间）</p>${source.registration_pending ? '<p>这是一份刚产生的新记录，还在等待总目录登记。</p>' : ''}${source.cached ? '<p>这次未能读取最新文件，显示的是上次成功读取的记录。</p>' : ''}<div class="record-box"><code>${escapeHTML(source.path)}</code></div>${source.url ? `<a class="source-link" href="${escapeHTML(source.url)}" target="_blank" rel="noopener">查看原始记录 ↗</a>` : ''}</div>`;
}
function detail(title, html) {
  $('#detail-title').textContent = title;
  $('#detail-content').innerHTML = html;
  if (!$('#detail-dialog').open) $('#detail-dialog').showModal();
}
function render(data) {
  $('#hero-title').textContent = data.title;
  $('#hero-description').textContent = data.subtitle;
  $('#hero-status').className = 'badge ' + data.kind;
  $('#hero-status').textContent = data.kind === 'pause' ? '暂停中' : data.kind === 'warn' ? '需要留意' : '查看记录';
  $('#next-step').textContent = data.next;
  $('#model-time').textContent = '模型记录更新于 ' + date(data.model_updated_at);
  $('#workflow-time').textContent = '流程改进记录更新于 ' + date(data.workflow_updated_at) + ' · 洛杉矶时间';
  $('#steps').innerHTML = data.steps.map((s,i)=>`<div class="step ${escapeHTML(s.kind)}"><span class="step-number">0${i+1}${s.kind==='done'?' ✓':''}</span><h3><i class="step-dot"></i>${escapeHTML(s.name)}</h3><p>${escapeHTML(s.note)}</p></div>`).join('');
  $('#roles').innerHTML = data.roles.map(role=>`<button class="role-card" data-role="${escapeHTML(role.id)}" aria-label="查看${escapeHTML(role.name)}的工作记录"><div class="role-head"><span class="role-letter">${escapeHTML(role.id)}</span>${badge(role.kind,role.label)}</div><h3>${escapeHTML(role.name)}</h3><div class="role-responsibility">${escapeHTML(role.responsibility)}</div><p class="role-summary">${escapeHTML(role.summary)}</p><p class="role-explanation">${escapeHTML(roleExplanation(role))}</p><div class="role-footer"><span>${escapeHTML(age(role.source.updated_at))}</span><span>查看记录 ↗</span></div></button>`).join('');
  $('#roles').querySelectorAll('button').forEach(button=>button.addEventListener('click',()=>showRole(button.dataset.role)));
  $('#issues').innerHTML = data.issues.map((issue,i)=>`<article class="issue ${escapeHTML(issue.kind)}"><h3>${escapeHTML(issue.title)}</h3><p>${escapeHTML(issue.body)}</p>${issueExplanation(issue)?`<p>${escapeHTML(issueExplanation(issue))}</p>`:''}<button class="source-button" data-issue="${i}">查看依据 ↗</button></article>`).join('');
  $('#issue-count').textContent = data.issues.length;
  $('#issues').querySelectorAll('button').forEach(button=>button.addEventListener('click',()=>{const issue=snapshot.issues[Number(button.dataset.issue)];detail(issue.title,`<p>${escapeHTML(issue.body)}</p><p>${escapeHTML(issueExplanation(issue))}</p>`+sourceHTML(issue.source));}));
  $('#events').innerHTML = data.events.length ? data.events.map(e=>`<article class="event"><i class="event-dot ${escapeHTML(e.kind)}"></i><div><time>${escapeHTML(date(e.time))}</time><h3>${escapeHTML(e.title)}</h3><p>${escapeHTML(e.body)}</p></div></article>`).join('') : '<p class="event">还没有读到近期记录。</p>';
  $('#preview-section').hidden = !data.images.length;
  $('#previews').innerHTML = data.images.map((image,i)=>`<button class="preview-card" data-image="${i}" aria-label="放大${escapeHTML(image.name)}"><img src="${escapeHTML(image.url)}" alt="${escapeHTML(image.name)}：历史候选，未通过验收" loading="lazy"><span>${escapeHTML(image.name)}<i>放大查看 ↗</i></span></button>`).join('');
  $('#previews').querySelectorAll('button').forEach(button=>button.addEventListener('click',()=>{const image=snapshot.images[Number(button.dataset.image)];$('#large-image').src=image.url;$('#image-title').textContent=image.name+' · 历史候选';$('#image-dialog').showModal();}));
}
function showRole(id) {
  const role = snapshot.roles.find(item=>item.id===id);
  detail(role.id+' · '+role.name, `${badge(role.kind,role.label)}<p>${escapeHTML(role.summary)}</p><p>${escapeHTML(roleExplanation(role))}</p><p>这个分工负责：${escapeHTML(role.responsibility)}。</p>${role.identity_note?`<p>${escapeHTML(role.identity_note)}</p>`:''}${role.old_record?'<p>这份记录已有一段时间没有更新，不能仅凭它判断聊天现在正在做什么。</p>':''}${role.assignment?`<div class="record-box">对应任务：<code>${escapeHTML(role.assignment)}</code><br>原始状态：<code>${escapeHTML(role.raw_status)}</code></div>`:''}${sourceHTML(role.source)}`);
}
function showAbout() {
  detail('这页的信息从哪里来', '<p>网站每两秒读取一次项目的制作开关、任务文件和检查记录。文件发生变化，这里就会更新。它不会发消息催促其他聊天，也不会开工或暂停模型任务。</p><p>它能显示“记录里做到哪了”，暂时不能直接看到每个聊天此刻在想什么。长时间没有写入的新进展，会显示为旧记录。</p><p>绿色连接提示只表示网页连得上本机服务，不代表任务通过。所有时间按洛杉矶时间显示。</p><p>目前读取的记录：</p>'+ (snapshot ? snapshot.sources.map(sourceHTML).join('') : '<p>还在等第一次读取。</p>'));
}
async function poll() {
  if (busy) return;
  busy = true; $('#refresh-button').disabled = true;
  const abort = new AbortController();
  const deadline = setTimeout(()=>abort.abort(),6000);
  try {
    const response = await fetch('/api/snapshot',{cache:'no-store',signal:abort.signal});
    if (!response.ok) throw new Error('HTTP '+response.status);
    const data=await response.json(); snapshot=data;
    if (revision !== data.revision) { render(data); revision=data.revision; }
    data.roles.forEach(role => {
      const footer = document.querySelector(`[data-role="${role.id}"] .role-footer span`);
      if (footer) footer.textContent = age(role.source.updated_at);
    });
    lastSuccess=data.checked_at;
    $('#connection').classList.remove('offline');
    $('#connection span').textContent = data.warnings.length ? '已连接 · 部分记录待核实' : '已连接 · 每 2 秒更新';
    $('#last-checked').textContent='刚才读取：'+clock(lastSuccess);
    $('#data-warning').hidden=!data.warnings.length;
    $('#data-warning').textContent=data.warnings.length?'有记录暂时读不到，部分内容保留上次结果。请展开详情核对，网站会继续尝试。':'';
  } catch (error) {
    $('#connection').classList.add('offline');$('#connection span').textContent='连接中断 · 正在重试';
    $('#data-warning').hidden=false;
    $('#data-warning').textContent='暂时连不上本机网站服务。'+(lastSuccess?'下面保留 '+clock(lastSuccess)+' 读取的旧记录。':'如果刚重启电脑，请双击“打开进度网站.command”。');
  } finally {
    clearTimeout(deadline);busy=false;$('#refresh-button').disabled=false;
    clearTimeout(timer);timer=setTimeout(poll,2000);
  }
}
$('#refresh-button').addEventListener('click',poll);
$('#about-button').addEventListener('click',showAbout);
document.querySelectorAll('.close-dialog').forEach(button=>button.addEventListener('click',()=>button.closest('dialog').close()));
document.querySelectorAll('dialog').forEach(dialog=>dialog.addEventListener('click',event=>{if(event.target===dialog){const r=dialog.getBoundingClientRect();if(event.clientX<r.left||event.clientX>r.right||event.clientY<r.top||event.clientY>r.bottom)dialog.close();}}));
document.querySelectorAll('.nav-link').forEach(link=>link.addEventListener('click',()=>{document.querySelectorAll('.nav-link').forEach(a=>a.classList.remove('selected'));link.classList.add('selected');}));
document.addEventListener('visibilitychange',()=>{if(!document.hidden)poll();});
poll();
