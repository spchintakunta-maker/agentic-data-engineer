'use strict';
let current=null, tab='Workflow', chosenArtifact=null, chosenVersion=null, selection=null;
let workflow, selectedStage=null, graphObserver=null;
let selectedAgent=null, agentTab='Work', roles=new Map();
const $=id=>document.getElementById(id);
function el(tag,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;}
function button(text,fn,cls=''){const b=el('button',text,cls);b.onclick=()=>Promise.resolve().then(fn).catch(showError);return b;}

function askText(question){return new Promise(resolve=>{const d=el('dialog');const h=el('h2',question);const label=el('label','Your response');const input=el('textarea');input.setAttribute('aria-label','Your response');const finish=value=>{d.close();d.remove();resolve(value);};d.append(h,label,input,button('Cancel',()=>finish(null)),button('Continue',()=>{if(input.value.trim())finish(input.value);},'primary'));d.addEventListener('cancel',e=>{e.preventDefault();finish(null);});document.body.append(d);d.showModal();input.focus();});}
function showError(e){$('notice').textContent=e.message||String(e);}
async function api(action,data={}){const r=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action,...(current?{project_id:current.id}:{}),...data})});const v=await r.json();if(!r.ok||v.error)throw Error(v.error||'Request failed');$('notice').textContent='';return v.result||v;}
async function list(){const ps=await api('list');$('projects').replaceChildren(...ps.map(p=>{const b=el('a',p.goal,'project');b.href='#project/'+p.id;b.append(el('small',`${p.profile} · ${p.stage} · ${p.status}${p.attention?' · '+p.attention+' need attention':''}`));return b;}));return ps;}
function openProject(id){location.hash='project/'+id;}
async function route(){
  const page=location.hash.slice(1) || 'projects';
  const active=()=>page===(location.hash.slice(1) || 'projects');
  graphObserver?.disconnect();current=null;
  const area=$('content');
  area.replaceChildren(); $('tabs').replaceChildren(); $('project-heading').replaceChildren();
  if(page.startsWith('project/')){
    const [project,catalog]=await Promise.all([api('get',{project_id:page.slice(8)}),api('catalog')]);
    if(!active()) return;
    current=project; workflow=catalog.workflow; selectedStage=null; roles=new Map(catalog.agents.map(r=>[r.name,r])); selectedAgent=null; tab='Workflow'; chosenArtifact=null;chosenVersion=null;selection=null;render();return;
  }
  if(['preferences','lessons'].includes(page) || page.startsWith('lessons/')){
    const [data,catalog]=await Promise.all([api('shared_settings'),api('catalog')]);
    if(active()) sharedPage(page,data,area,catalog);
    return;
  }
  const projects=await list();
  if(!active()) return;
  $('project-heading').append(el('h2','Projects'));
  const grid=el('div',undefined,'grid');
  for(const p of projects){
    const c=card(p.goal,p.profile); c.append(badge(p.stage),badge(p.status));
    if(p.attention)c.append(badge(p.attention+' need attention'));
    const link=el('a','Open project');link.href='#project/'+p.id;c.append(link);grid.append(c);
  }
  area.append(projects.length?grid:el('p','Create a project to get started.'));
}
window.addEventListener('hashchange',()=>route().catch(showError));
async function refresh(){const id=current?.id;if(!id)return;const p=await api('get',{project_id:id});if(current?.id!==id)return;current=p;await list();render();}
function badge(text){return el('span',text,'badge '+text);}
function card(title,text){const c=el('div',undefined,'card');c.append(el('h3',title));if(text)c.append(el('p',text));return c;}
function projectIdentity(id){
  const row=el('div',undefined,'toolbar');
  row.append(el('span','Project ID'),el('code',id));
  if(navigator.clipboard){
    const copy=button('Copy ID',async()=>{
      await navigator.clipboard.writeText(id);
      $('notice').textContent='Project ID copied.';
    });
    copy.setAttribute('aria-label','Copy project ID');
    row.append(copy);
  }
  return row;
}
function render(){
  graphObserver?.disconnect();
  if(!current)return;
  $('project-heading').replaceChildren(el('h2',current.goal),projectIdentity(current.id),
    badge(current.profile),badge('Project stage: '+current.stage),badge(current.status),button('Refresh project',refresh));
  $('tabs').replaceChildren(...['Workflow','Agents','Activity'].map(t=>button(t,()=>{tab=t;selectedAgent=null;render();},t===tab?'active':'')));
  const area=$('content');
  if(tab==='Activity'){
    let feed=area.querySelector('.activity-feed');
    if(!feed || feed.dataset.project!==current.id){
      feed=el('section',undefined,'activity-feed');feed.dataset.project=current.id;area.replaceChildren(feed);
    }
    activity(feed);
  }else{
    area.replaceChildren();({Workflow:overview,Agents:agents}[tab])(area);
  }
}
const stageNames={requirements:'Requirements',discover:'Discovery',design:'Design','task-plan':'Task plan',build:'Build',validate:'Validation',release:'Release',retro:'Retrospective'};
const stageName=s=>stageNames[s] || s;
function elapsed(seconds){
  if(!Number.isFinite(seconds) || seconds<0)return 'Time unavailable';
  if(seconds<1)return Math.round(seconds*1000)+' ms';
  if(seconds<60)return seconds.toFixed(1)+' s';
  return Math.floor(seconds/60)+' min '+Math.floor(seconds%60)+' s';
}

function workflowControls(area, config){
  const p=current, jobs=p.jobs.filter(j=>j.stage===p.stage || (p.stage==='build' && j.during_build && ['running','failed','blocked'].includes(j.status)));
  const questions=p.questions.filter(q=>q.answer===null);
  const reviews=p.reviews.filter(r=>(r.status==='submitted' && r.comments.some(c=>c.status!=='resolved')) ||
                                     (r.status==='draft' && r.comments.length));
  const needsDecision=questions.length || reviews.length || p.proposals.some(a=>a.status==='proposed');
  const nextStage=config.stages[config.stages.indexOf(p.stage)+1];
  const pendingGate=config.gates.includes(p.stage) && (!p.approvals[p.stage] || p.approvals[p.stage].stale);
  const ready=p.runnable_jobs ? p.runnable_jobs.map(id=>p.jobs.find(j=>j.id===id)) : jobs.filter(j=>j.status==='queued' && (j.depends_on || []).every(id=>p.jobs.some(x=>x.id===id && x.status==='complete')));
  const priority=j=>j.subject?0:j.priority?1:j.attempts?2:3;
  if(!p.runnable_jobs)ready.sort((a,b)=>priority(a)-priority(b) || a.created_at-b.created_at);
  const actions=el('div',undefined,'toolbar'), status=el('h3');
  const box=el('section',undefined,'card workflow-status');box.append(status,actions);area.append(box);
  const run=async action=>{await api(action);$('notice').textContent='Execution requested.';await refresh();};
  let canApprove=false;
  if(p.status==='done')status.textContent='Project complete';
  else if(p.status==='paused')status.textContent='Project paused';
  else if(needsDecision){
    status.textContent='Waiting for your input';
    for(const q of questions)box.append(button(q.owner+' · '+q.text,()=>openAgent(q.owner,'Questions')));
    for(const r of reviews)box.append(button('Review '+p.artifacts[r.artifact].title,()=>openArtifact(r.artifact,r.version)));
  }else if(jobs.some(j=>j.status==='running'))status.textContent='Running · '+jobs.find(j=>j.status==='running').agent;
  else if(jobs.some(j=>['failed','blocked'].includes(j.status)))status.textContent='Task needs attention · '+jobs.find(j=>['failed','blocked'].includes(j.status)).agent;
  else if(ready.length){
    status.textContent='Next task · '+ready[0].agent;
    box.insertBefore(el('p',ready[0].task),actions);
    for(const input of Object.values(ready[0].validation_inputs || {})){
      for(const file of input.files)box.insertBefore(el('p',file.path+' · v'+file.version),actions);
    }
    actions.append(button('Run next task',()=>run('run'),'primary'),button('Run until input needed',()=>run('drive')));
  }else if(jobs.some(j=>j.status!=='complete'))status.textContent='Waiting for task dependencies';
  else if(p.stage==='validate' && p.missing_validation?.length){
    status.textContent='Waiting for passing test evidence';
    box.append(el('p',p.missing_validation.map(id=>p.artifacts[id]?.title || id).join(', ')));
  }else if(pendingGate){
    canApprove=true;
    status.textContent=p.stage==='validate'?'Validation evidence ready for your review':'Waiting for your approval · '+stageName(p.stage);
    actions.append(button('Approve '+stageName(p.stage).toLowerCase(),async()=>{
      const quote=await askText('Record your approval for '+stageName(p.stage));
      if(quote){await api('approve',{stage:p.stage,quote,recommendation_attempts:Array.from(area.querySelectorAll('[name="endorse"]:checked'),i=>i.value)});await refresh();}
    },'primary'));
  }else if(!nextStage && p.lessons.some(l=>l.status==='proposed')){
    status.textContent='Waiting for lesson decisions';
    actions.append(button('Review lessons',()=>{location.hash='lessons';}));
  }else{
    status.textContent=stageName(p.stage)+' complete';
    actions.append(button(nextStage?'Continue to '+stageName(nextStage).toLowerCase():'Finish project',async()=>{await api('advance');selectedStage=null;await refresh();},'primary'));
  }
  if(p.status!=='done')actions.append(button(p.status==='paused'?'Resume':'Pause',async()=>{await api(p.status==='paused'?'resume':'pause');await refresh();}));
  return canApprove;
}

function stageGraph(area,p,stage){
  const nodes=[], byJob=new Map();
  const attempts=Object.values(p.attempts || {});
  const starts=new Map(p.events.filter(e=>e.type==='job_started').map(e=>[e.attempt_id,e.attempt]));
  const revisions=new Map(p.events.filter(e=>e.type==='builder_revision_requested').map(e=>[e.attempt_id,e.target_job]));
  for(const job of p.jobs.filter(j=>j.stage===stage || (stage==='build' && j.during_build && j.stage==='validate'))){
    const runs=attempts.filter(a=>a.job_id===job.id).sort((a,b)=>a.started_at-b.started_at);
    const items=runs.map((a,i)=>({job,run:a,id:a.id,title:job.agent,
      detail:'Attempt '+(starts.get(a.id) || i+1)+' · '+elapsed((a.finished_at ?? (a.status==='running'?Date.now()/1000:NaN))-a.started_at),
      status:revisions.has(a.id)?'Revision requested':a.status,parents:[]}));
    if(!items.length || (job.status==='queued' && items.at(-1).run.status!=='running')){
      items.push({job,id:'job-'+job.id,title:job.agent,detail:job.task,status:job.status,parents:[]});
    }
    byJob.set(job.id,items);nodes.push(...items);
  }
  for(const node of nodes){
    const {job,run}=node, items=byJob.get(job.id), previous=items[items.indexOf(node)-1];
    if(previous)node.parents.push(previous);
    for(const dep of new Set([job.assigned_by_job,job.subject,...(job.depends_on || [])])){
      const prior=byJob.get(dep)?.filter(n=>!run || (n.run?.finished_at ?? Infinity)<=run.started_at).at(-1);
      if(prior)node.parents.push(prior);
    }
    if(previous?.run){
      const review=nodes.find(n=>revisions.get(n.id)===job.id && n.run.started_at>=previous.run.started_at &&
        (!run || n.run.started_at<run.started_at));
      if(review)node.parents.push(review);
    }
  }
  for(const q of p.questions){
    const parent=nodes.find(n=>n.id===q.attempt_id) || byJob.get(q.job_id)?.at(-1);
    if(parent || (!q.job_id && stage===p.stage))nodes.push({id:q.id,title:q.owner,detail:q.text,status:q.answer===null?'Needs answer':'Answered',parents:parent?[parent]:[],question:q});
  }
  if(workflow.gates.includes(stage)){
    const approval=p.approvals[stage];
    const pending=stage===p.stage && !approval?.at && nodes.every(n=>!n.question || n.question.answer!==null) &&
      p.jobs.filter(j=>j.stage===stage).every(j=>j.status==='complete');
    const referenced=new Set(nodes.flatMap(n=>n.parents));
    nodes.push({id:'gate-'+stage,title:stageName(stage)+' approval',detail:approval?.quote || 'Human decision',
      status:approval?.stale?'Reopened':approval?'Approved':pending?'Needs approval':'Upcoming',
      parents:nodes.filter(n=>!referenced.has(n))});
  }
  if(!nodes.length){area.append(el('p','No tasks recorded for this stage.','muted'));return;}
  const frame=el('div',undefined,'dag-scroll'), graph=el('div',undefined,'dag');frame.append(graph);area.append(frame);
  const ns='http://www.w3.org/2000/svg', svg=document.createElementNS(ns,'svg');
  svg.setAttribute('aria-hidden','true');graph.append(svg);
  const columns=[], elements=new Map();
  function depth(n,visiting=new Set()){
    if(n.level!==undefined)return n.level;
    if(visiting.has(n))return 0;
    visiting.add(n);
    n.level=Math.max(0,...n.parents.map(x=>depth(x,visiting)+1));
    visiting.delete(n);return n.level;
  }
  for(const n of nodes){
    const level=depth(n);
    while(columns.length<=level){const col=el('div',undefined,'dag-column');columns.push(col);graph.append(col);}
    const item=el('article',undefined,'dag-node');elements.set(n,item);
    item.append(el('strong',n.title),badge(n.status),el('div',n.detail));
    if(n.run)item.append(el('small',n.job.task,'muted'));
    if(n.run?.artifact_id && p.artifacts[n.run.artifact_id])item.append(button('Artifact v'+n.run.version,()=>openArtifact(n.run.artifact_id,n.run.version)));
    if(n.question){
      const q=n.question;
      item.append(el('small','Wait for answer · '+elapsed((q.answered_at ?? (q.answer===null?Date.now()/1000:NaN))-q.at)));
      if(q.answer===null)item.append(button('Answer',()=>openAgent(q.owner,'Questions')));
    }
    columns[level].append(item);
  }
  const draw=()=>{
    const base=graph.getBoundingClientRect();svg.replaceChildren();
    for(const n of nodes)for(const parent of new Set(n.parents)){
      const a=elements.get(parent).getBoundingClientRect(), b=elements.get(n).getBoundingClientRect();
      const x=a.right-base.left,y=a.top+a.height/2-base.top,u=b.left-base.left,v=b.top+b.height/2-base.top,m=(x+u)/2;
      const path=document.createElementNS(ns,'path');
      path.setAttribute('d',`M ${x} ${y} C ${m} ${y}, ${m} ${v}, ${u} ${v} M ${u-6} ${v-3} l 6 3 -6 3`);svg.append(path);
    }
  };
  graphObserver=new ResizeObserver(draw);graphObserver.observe(graph);
}

function workflowMap(area){
  const stage=selectedStage || current.stage, nav=el('div',undefined,'stage-nav');
  for(const s of workflow.stages){
    const b=button(stageName(s)+(s===current.stage?' · Current':''),()=>{selectedStage=s;render();},s===stage?'active':'');
    nav.append(b);
  }
  area.append(nav,el('h3',stageName(stage)+' tasks'));stageGraph(area,current,stage);
}

function overview(area){
  if (current.worktree) {
    const tree = current.worktree;
    area.append(el('p', 'Git branch: ' + tree.branch), el('code', tree.path));
  }
const canApprove=workflowControls(area,workflow);
workflowMap(area);
const candidates=current.jobs.filter(j=>j.stage===current.stage && j.status==='complete' && j.attempt_id && j.agent!=='evaluation-agent');
if(canApprove && candidates.length){const choices=el('details');choices.append(el('summary','Recommendations you endorse with this approval (optional)'));
for(const j of candidates){const row=el('label');const input=el('input');input.type='checkbox';input.name='endorse';input.value=j.attempt_id;row.append(input,document.createTextNode(j.agent+' · '+(j.completion?.summary || j.task)));choices.append(row,el('br'));}area.append(choices);}
const ask=card('Talk to your coordinator');const input=el('textarea');input.placeholder='Ask a question, clarify the goal, or request a change…';ask.append(input,button('Send to coordinator',async()=>{if(!input.value.trim())return;await api('ask',{text:input.value});await refresh();},'primary'));area.append(ask);
const approvals=current.events.filter(e=>e.type==='gate_approved');
if(approvals.length){const history=card('Human stage approvals');for(const e of approvals)history.append(el('p',e.stage),el('blockquote',e.quote));area.append(history);}
const recent=current.jobs.filter(j=>j.completion && j.agent!=='evaluation-agent').slice(-4).reverse();for(const j of recent)area.append(card(j.agent,j.completion.summary));
for(const p of current.proposals.filter(p=>p.status==='proposed')){const c=card('Proposed specialists',p.agents.join(', ')+' — '+p.reason);for(const decision of ['accept','reject'])c.append(button(decision,async()=>{const reason=await askText('Reason:');if(reason){await api('proposal_decide',{proposal_id:p.id,decision,reason});await refresh();}}));area.append(c);}}
function openAgent(name,section='Work'){
  tab='Agents'; selectedAgent=name; agentTab=section; chosenArtifact=null; chosenVersion=null; selection=null;render();
}
function openArtifact(id,version=null){
  tab='Agents';selectedAgent=current.artifacts[id].owner;agentTab='Artifacts';
  chosenArtifact=id;chosenVersion=version;selection=null;render();
}
function agents(area){
  if(selectedAgent){
    area.append(button('All project agents',()=>{selectedAgent=null;render();}),el('h2',selectedAgent));
    const details=roles.get(selectedAgent);
    if(details)area.append(el('p',details.description));
    const sections={Work:work,Artifacts:artifacts,Questions:questions,Decisions:decisions,Evidence:evidence};
    const nav=el('nav');nav.setAttribute('aria-label','Agent records');
    for(const name of Object.keys(sections))nav.append(button(name,()=>{agentTab=name;render();},agentTab===name?'active':''));
    const body=el('section');area.append(nav,body);sections[agentTab](body);return;
  }
  const names=new Set([...current.jobs.map(j=>j.agent),...Object.values(current.artifacts).map(a=>a.owner),
    ...current.questions.map(q=>q.owner),...Object.values(current.attempts || {}).map(run=>run.agent)]);
  const grid=el('div',undefined,'grid');
  for(const name of names){
    const jobs=current.jobs.filter(j=>j.agent===name);
    const count=Object.values(current.artifacts).filter(a=>a.owner===name).length;
    const pending=current.questions.filter(q=>q.owner===name && q.answer===null).length;
    const c=card(name,roles.get(name)?.description);
    c.append(el('p',jobs.length+' jobs · '+count+' artifacts'));
    if(pending)c.append(badge(pending+' unanswered'));
    c.append(button('Open agent',()=>openAgent(name)));grid.append(c);
  }
  area.append(grid);
}
function work(area){
  const jobs=current.jobs.filter(j=>j.agent===selectedAgent);
  if(!jobs.length)area.append(el('p','No current jobs for this agent.'));
  for(const j of jobs){
    const c=card('Stage: '+j.stage,j.task===current.goal?undefined:j.task);
    c.append(badge(j.status),el('p',j.attempts?'Attempts: '+j.attempts:'Awaiting first attempt','muted'));
    if(j.error)c.append(el('p',j.error));
    if(j.artifact)c.append(button('Open artifact',()=>openArtifact(j.artifact,j.artifact_version)));
    if(['failed','blocked'].includes(j.status))c.append(button('Authorize retry',async()=>{
      const reason=await askText('Why retry? This resets the attempt budget.');
      if(reason){await api('retry',{job_id:j.id,reason});await refresh();}
    }));
    area.append(c);
  }
}
function artifacts(area){const all=Object.values(current.artifacts).filter(a=>a.owner===selectedAgent);if(!all.length){area.append(el('p','This agent has no artifacts yet.','empty'));return;}
const picker=el('select');picker.setAttribute('aria-label','Artifact');for(const a of all){const o=el('option',a.title+' · '+a.owner);o.value=a.id;picker.append(o);}chosenArtifact=all.some(a=>a.id===chosenArtifact)?chosenArtifact:all[0].id;picker.value=chosenArtifact;picker.onchange=()=>{chosenArtifact=picker.value;chosenVersion=null;selection=null;render();};area.append(picker);
const a=current.artifacts[chosenArtifact];const latest=a.versions.at(-1);const v=chosenVersion?a.versions.find(v=>v.version===chosenVersion)||latest:latest;const versions=el('select');versions.setAttribute('aria-label','Artifact version');for(const x of [...a.versions].reverse()){const o=el('option','Version '+x.version);o.value=x.version;versions.append(o);}versions.value=v.version;versions.onchange=()=>{chosenVersion=Number(versions.value);selection=null;render();};area.append(versions,el('p',`${a.owner} · ${a.stage} · ${v.hash.slice(0,12)}`,'muted'));
area.append(button('Download this version',()=>{
  const url=URL.createObjectURL(new Blob([v.body],{type:'application/octet-stream'}));
  const link=document.createElement('a');link.href=url;
  const file=(a.workspace_path || (a.title+'.md')).split('/').pop().replace(/[^a-z0-9._-]+/gi,'-');
  const dot=file.lastIndexOf('.');
  link.download=dot>0?file.slice(0,dot)+'-v'+v.version+file.slice(dot):file+'-v'+v.version;
  link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}));
if(v.version>1){const details=el('details');details.append(el('summary','Compare with previous version'),el('pre',simpleDiff(a.versions[v.version-2].body,v.body)));area.append(details);}
const pre=el('pre',v.body);pre.id='artifact-body';pre.tabIndex=0;pre.setAttribute('aria-label','Artifact text. Select text to comment.');const capture=()=>{const s=window.getSelection();if(!s||!s.rangeCount||s.isCollapsed)return;const r=s.getRangeAt(0);if(!pre.contains(r.commonAncestorContainer))return;const before=document.createRange();before.selectNodeContents(pre);before.setEnd(r.startContainer,r.startOffset);const start=Array.from(before.toString()).length;const quote=r.toString();selection={start,end:start+Array.from(quote).length,quote};$('selection-label').textContent='Selected: '+quote.slice(0,160);};pre.onmouseup=capture;pre.onkeyup=capture;area.append(pre);
const pane=el('div',undefined,'review-pane');pane.append(el('h3','Review in chunks'));const label=el('p','Select a passage above, then add a comment.','muted');label.id='selection-label';pane.append(label);const text=el('textarea');text.placeholder='What should change, or what needs clarification?';const draftKey='ade-draft-'+current.id+'-'+a.id+'-'+v.version;text.value=sessionStorage.getItem(draftKey)||'';text.oninput=()=>sessionStorage.setItem(draftKey,text.value);pane.append(text);
let review=[...current.reviews].reverse().find(r=>r.artifact===a.id&&r.version===v.version&&r.status==='draft');const save=button('Save draft comment',async()=>{if(v.version!==latest.version)throw Error('Start feedback on the current version.');if(!selection||!text.value.trim())throw Error('Select text and enter your feedback.');if(!review)review=await api('review_start',{artifact_id:a.id,version:v.version});await api('comment',{review_id:review.id,...selection,text:text.value});sessionStorage.removeItem(draftKey);selection=null;await refresh();});pane.append(save,el('p','Draft comments are saved to the project. Agents act only after you submit the review.','muted'));
const decision=el('select');for(const [value,label] of [['request_changes','Request changes'],['questions','Ask questions'],['approve','Approve artifact']]){const o=el('option',label);o.value=value;decision.append(o);}pane.append(decision,button('Submit review',async()=>{if(text.value.trim())throw Error('Save your current draft comment first.');if(!review)review=await api('review_start',{artifact_id:a.id,version:v.version});const quote=await askText('Your review decision, recorded verbatim:');if(quote){await api('review_submit',{review_id:review.id,decision:decision.value,quote});await refresh();}},'primary'));area.append(pane);
for(const r of current.reviews.filter(r=>r.artifact===a.id)){const c=card(`Review · v${r.version} · ${r.status}`,r.human_quote);for(const item of r.comments){c.append(el('blockquote',item.quote),el('p',item.text),badge(item.status));if(item.response)c.append(el('p','Agent response: '+item.response),el('p','Evidence: '+JSON.stringify(item.evidence),'muted'));if(item.status==='addressed')c.append(button('Mark resolved',async()=>{await api('resolve',{comment_id:item.id});await refresh();}));}area.append(c);}}
function simpleDiff(before,after){const a=before.split('\n'),b=after.split('\n');let i=0;while(i<a.length&&i<b.length&&a[i]===b[i])i++;let endA=a.length,endB=b.length;while(endA>i&&endB>i&&a[endA-1]===b[endB-1]){endA--;endB--;}return [...a.slice(Math.max(0,i-2),i).map(x=>'  '+x),...a.slice(i,endA).map(x=>'- '+x),...b.slice(i,endB).map(x=>'+ '+x),...b.slice(endB,endB+2).map(x=>'  '+x)].join('\n')||'No text change.';}
function evidence(area){
  const records=Object.values(current.attempts || {}).filter(run=>run.agent===selectedAgent).reverse();
  if(!records.length) area.append(el('p','No attempt records. Older runs have job-level activity only.'));
  for(const run of records){
    const item=el('details');
    item.append(el('summary',run.agent+' · '+run.stage+' · '+run.status+' · '+run.id));
    item.ontoggle=async()=>{
      if(!item.open || item.children.length>1) return;
      try{
        const trace=await api('attempt',{attempt_id:run.id});
        item.append(el('p',trace.summary || trace.task));
        for(const [title,rows] of [['Asked',trace.questions_asked],['Received',trace.answers_supplied]])
          for(const q of rows) item.append(el('p',title+' · '+q.id+' · '+q.text+' — '+(q.answer ?? 'Awaiting answer')));
        for(const d of trace.decisions || []) item.append(el('p',d.choice+' — '+d.reason),el('small','Citations: '+JSON.stringify([...(d.answer_ids || []), ...(d.artifacts || [])])));
        for(const e of trace.tool_events){
          const details=el('details');
          const source=current.events.find(event=>event.id===e.event_id);
          details.append(el('summary',e.tool+' · '+e.type),el('pre',JSON.stringify(source || e,null,2)));
          item.append(details);
        }
        for(const record of [...(trace.shared_memory?.preferences || []),...(trace.shared_memory?.lessons || [])])
          item.append(el('p','Supplied · v'+record.version+' · '+record.text));
        if(trace.evaluation) item.append(el('p','Evaluation: '+trace.evaluation.verdict+' · '+JSON.stringify(trace.evaluation.findings)));
        for(const approval of trace.approvals) item.append(el('blockquote',approval.quote));
        if(trace.artifact_id) item.append(button('Open output v'+trace.version,()=>openArtifact(trace.artifact_id,trace.version)));
      }catch(e){showError(e);}
    };
    area.append(item);
  }
}
function questions(area){const owned=current.questions.filter(q=>q.owner===selectedAgent);for(const q of owned){const c=card(q.owner,q.text);c.append(badge(q.answer===null?'Pending':'Answered'));if(q.answer!==null)c.append(el('p','Your answer: '+q.answer));else{const input=el('textarea');input.placeholder='Your answer';for(const option of q.options)c.append(button(option+(q.recommended===option?' (recommended)':''),()=>{input.value=option;}));c.append(input,button('Submit answer',async()=>{await api('answer',{question_id:q.id,answer:input.value});await refresh();},'primary'));}area.append(c);}if(!owned.length)area.append(el('p','This agent has no recorded questions.','empty'));}
function decisions(area){
  for(const e of current.events.filter(e=>e.type==='review_submitted' &&
    current.artifacts[current.reviews.find(r=>r.id===e.review)?.artifact]?.owner===selectedAgent)){
    const c=card(e.stage || 'Artifact review',e.quote);c.append(badge('Human decision'));area.append(c);
  }
  for(const run of Object.values(current.attempts || {}).filter(run=>run.agent===selectedAgent)){
    for(const d of run.decisions || []){
      const c=card(d.choice,d.reason);c.append(badge(run.agent));
      for(const id of d.answer_ids || []){
        const q=current.questions.find(q=>q.id===id);
        if(q)c.append(el('p',q.text),el('blockquote',q.answer));
      }
      for(const r of d.artifacts || [])c.append(button('Open '+r.artifact_id+' v'+r.version,()=>{
        openArtifact(r.artifact_id,r.version);
      }));
      area.append(c);
    }
  }
  if(!area.children.length)area.append(el('p','No decisions recorded yet.'));
}
function activityLabels(project){
  const attempts=new Map(), writes=new Map(), handoffs=new Map();
  const questions=new Map(project.questions.map(q=>[q.id,q]));
  const jobs=new Map([...(project.archived_jobs || []),...project.jobs].map(j=>[j.id,j]));
  const artifactKey=(id,version)=>JSON.stringify([id,version]);
  const rememberWrite=(id,version,attempt)=>{
    const key=artifactKey(id,version);
    if(!writes.has(key))writes.set(key,attempt);
  };
  for(const e of project.events){
    if(e.type==='job_started' && e.attempt_id)attempts.set(e.attempt_id,e);
    if(e.type==='handoff_requested')handoffs.set(e.request.id,e.request);
    // Older artifact events can be linked by the exact version returned to the writer.
    if(e.type==='job_finished' && e.attempt_id)rememberWrite(e.artifact,e.version,e.attempt_id);
    if(e.type==='tool_result' && e.tool==='write_workspace' && e.result?.artifact_id && e.attempt_id){
      rememberWrite(e.result.artifact_id,e.result.version,e.attempt_id);
    }
  }
  return e=>{
    const human=e.actor==='human';
    const request=e.request || handoffs.get(e.handoff_id);
    const attemptId=e.attempt_id || request?.source_attempt ||
      (e.type==='question_asked' && questions.get(e.question)?.attempt_id) ||
      (e.type==='artifact_written' && writes.get(artifactKey(e.artifact,e.version)));
    const start=attempts.get(attemptId);
    const role=start?.agent || e.assigned_by || request?.source || e.agent || e.owner || jobs.get(e.job)?.agent;
    const actor=human ? 'Human' : role || 'Project';
    const number=start?.attempt ?? e.attempt;
    const attempt=human ? '' : number!=null ? 'Attempt '+number : attemptId ? 'Attempt '+attemptId : '';
    const action=e.type.replaceAll('_',' ');
    let subject='';
    if(e.tool)subject=e.tool;
    if(e.type==='artifact_written')subject=(project.artifacts[e.artifact]?.title || e.artifact)+' · v'+e.version;
    if(e.type==='work_assigned')subject=e.owner;
    if(request?.target)subject=request.target;
    if(e.type==='builder_revision_requested')subject=jobs.get(e.target_job)?.agent || '';
    return {actor,attempt,action:action.charAt(0).toUpperCase()+action.slice(1),subject};
  };
}
function activity(feed){
  const recent=current.events.slice(-100);
  const label=activityLabels(current);
  const existing=new Map(Array.from(feed.children,row=>[row.dataset.event,row]));
  const visible=new Set(recent.map(event=>event.id));
  for(const [id,row] of existing){
    if(!visible.has(id) && !row.open)row.remove();
  }
  // Events are append-only. Prepend new rows without replacing open details or their selection.
  for(const event of recent){
    if(existing.has(event.id))continue;
    const row=el('details');row.dataset.event=event.id;
    const {actor,attempt,action,subject}=label(event);
    const summary=el('summary');
    summary.append(el('strong',actor));
    if(attempt)summary.append(el('span',attempt,'activity-attempt'));
    summary.append(document.createTextNode(' · '+action+(subject ? ' · '+subject : '')),
                   el('small',new Date(event.at*1000).toLocaleString(),'activity-time'));
    row.append(summary,el('pre',JSON.stringify(event,null,2)));
    feed.prepend(row);
  }
}
$('new').onclick=async()=>{try{const goal=await askText('What would you like to accomplish?');if(goal){const p=await api('create',{goal});await list();await openProject(p.id);}}catch(e){showError(e);}};
async function start(){
  if(location.hash && location.hash !== '#projects')await list();
  await route();
  $('connection').textContent='Connected · local workspace';
}
start().catch(error=>{$('connection').textContent='Connection interrupted';showError(error);});
setInterval(async()=>{if(!current)return;try{const id=current.id;const p=await api('get',{project_id:id});if(current?.id!==id)return;$('connection').textContent=`Connected · ${p.stage} · ${p.jobs.filter(j=>j.status==='running').length} running`;const changed=current.updated_at!==p.updated_at;current=p;if(!document.querySelector('dialog[open]') && ((tab==='Workflow' && changed && !document.querySelector('[name=endorse]:checked')) || tab==='Activity' || (tab==='Agents' && (!selectedAgent || agentTab==='Work')))&&!['TEXTAREA','INPUT','SELECT'].includes(document.activeElement.tagName)){current=p;render();}}catch(e){$('connection').textContent='Connection interrupted';}},3000);

function selectOptions(entries, value){
  const select=el('select');
  for(const [id,label] of entries){
    const option=el('option',label);option.value=id;select.append(option);
  }
  select.value=value;return select;
}
function field(title,control){const label=el('label',title);label.append(control);return label;}
function sharedPage(page,data,area,catalog){
  const preferences=page==='preferences';
  $('project-heading').append(el('h2',preferences?'User preferences':'Agent long-term memory'));
  area.append(el('p',preferences?'Choose which projects and agents receive each preference.':
    'Review proposed lessons here. Once you approve a lesson, ADE supplies it to the agents and projects you select.'));
  const ids=new Map(data.projects.map(p=>[p.id,p.goal]));
  const parents=new Map((catalog?.agents || []).map(role=>[role.name,role.parent]));
  function rolePath(role){
    if(role==='all')return 'All agents';
    const labels=[];
    for(let name=role;name;name=parents.get(name)){
      const words=name.replace(/-agent$/,'').replaceAll('-',' ').replace(/\bsql\b/g,'SQL');
      labels.unshift(words.charAt(0).toUpperCase()+words.slice(1));
    }
    return labels.join(' › ');
  }
  function selectedProjects(record){
    return record.projects ?? (record.project ? [record.project] : []);
  }
  function selectedAgents(record){
    return record.agents ?? (record.scope && record.scope !== 'all' ? [record.scope] : []);
  }
  function scopePicker(noun, options, selected, teams){
    const group=el('fieldset',undefined,'scope-picker');
    group.append(el('legend',noun));
    const grid=el('div',undefined,'scope-options');group.append(grid);
    function toggle(label,pressed){
      const item=el('button',label);
      item.type='button';
      item.setAttribute('aria-pressed',String(pressed));
      grid.append(item);
      return item;
    }
    const all=toggle('All '+noun.toLowerCase(),!selected.length);
    const picked=new Set(selected);
    const choices=new Map();
    const updateTeams=[];
    for(const [id,name] of options){
      const item=toggle(name,picked.has(id));
      choices.set(id,item);
      item.onclick=()=>{
        if(picked.has(id))picked.delete(id);
        else picked.add(id);
        item.setAttribute('aria-pressed',String(picked.has(id)));
        all.setAttribute('aria-pressed','false');
        for(const update of updateTeams)update();
      };
    }
    for(const [label,members] of teams || []){
      const section=el('details',undefined,'preference-team');
      const heading=el('summary',label);
      const count=el('small');heading.append(count);
      const bulk=el('button');bulk.type='button';
      const tiles=el('div',undefined,'scope-options');
      for(const id of members)tiles.append(choices.get(id));
      function update(){
        const n=members.filter(id=>picked.has(id)).length;
        count.textContent=n+' of '+members.length+' selected';
        bulk.textContent=n===members.length?'Clear selection':'Select all in phase';
      }
      bulk.onclick=()=>{
        const include=members.some(id=>!picked.has(id));
        for(const id of members){
          if(include)picked.add(id);
          else picked.delete(id);
          choices.get(id).setAttribute('aria-pressed',String(include));
        }
        all.setAttribute('aria-pressed','false');
        update();
      };
      update();updateTeams.push(update);
      section.open=members.some(id=>picked.has(id));
      section.append(heading,bulk,tiles);group.append(section);
    }
    all.onclick=()=>{
      picked.clear();
      for(const update of updateTeams)update();
      for(const item of choices.values())item.setAttribute('aria-pressed','false');
      all.setAttribute('aria-pressed',String(all.getAttribute('aria-pressed')!=='true'));
    };
    if(!choices.size)group.append(el('p','No '+noun.toLowerCase()+' are available yet.','muted'));
    return {group,values:()=>{
      if(!picked.size && all.getAttribute('aria-pressed')!=='true'){
        all.focus();
        throw Error('Select at least one option under '+noun+'.');
      }
      return [...picked];
    }};
  }
  function editor(record){
    const form=el('form',undefined,'settings-form');
    const text=el('textarea');text.value=record.text || '';text.required=true;text.maxLength=4000;
    const project=selectOptions([['','All projects'],...ids],record.project || '');
    const scope=selectOptions([['all','All agents'],...data.roles.map(r=>[r,preferences?r:rolePath(r)]).sort((a,b)=>a[1].localeCompare(b[1]))],record.scope || 'all');
    const states=preferences?[['on','Enabled'],['off','Disabled']]:
      [['proposed','Pending approval'],['approve','Approved'],['reject','Rejected'],['defer','Deferred']];
    const status=selectOptions(states,preferences?(record.enabled===false?'off':'on'):record.status);
    let title,projects,agents;
    if(preferences){
      title=el('input');title.required=true;title.maxLength=160;
      title.value=record.title ?? (record.text || '').slice(0,160);
      projects=scopePicker('Projects',ids,selectedProjects(record));
      const root=catalog.agents.find(role=>!role.parent).name;
      const phaseNames=new Map([
        [root,'Coordination & Support'],
        ['discovery-lead-agent','Discovery'],
        ['architect-agent','Architecture'],
        ['development-lead-agent','Development'],
        ['testing-lead-agent','Testing']
      ]);
      const leads=new Set(catalog.agents.filter(role=>role.parent===root && [...parents.values()].includes(role.name)).map(role=>role.name));
      const teams=new Map();
      for(const id of data.roles){
        let lead=id;
        while(parents.get(lead) && !leads.has(lead))lead=parents.get(lead);
        const label=phaseNames.get(lead) ?? rolePath(lead).split(' › ').pop();
        if(!teams.has(label))teams.set(label,[]);
        teams.get(label).push(id);
      }
      agents=scopePicker('Agents',data.roles.map(id=>[id,rolePath(id).split(' › ').pop()]),
                         selectedAgents(record),new Map([...phaseNames.values(),...teams.keys()].filter(label=>teams.has(label)).map(label=>[label,teams.get(label)])));
      form.classList.add('preference-form');
      form.append(field('Title',title),field('Preference',text),projects.group,agents.group);
    }else{
      form.append(field('Lesson',text),field('Applies to projects',project),field('Applies to agents',scope));
    }
    form.append(field('Status',status));
    const reason=el('input');
    if(!preferences){reason.required=true;form.append(field('Reason for this change',reason));}
    const save=el('button','Save changes','primary');save.type='submit';form.append(save);
    form.onsubmit=async e=>{
      e.preventDefault();save.disabled=true;
      try{
        const change={id:record.id,version:record.version,text:text.value};
        if(preferences)await api('preference_save',{...change,title:title.value,projects:projects.values(),agents:agents.values(),enabled:status.value==='on'});
        else await api('lesson_update',{...change,scope:scope.value,project:project.value || null,source_project:record.source_project,status:status.value,reason:reason.value});
        await route();$('notice').textContent='Changes saved.';
      }catch(error){showError(error);}finally{save.disabled=false;}
    };
    return form;
  }
  if(preferences){
    const create=el('details',undefined,'card');create.append(el('summary','Add a preference'),editor({}));area.append(create);
  }
  let records=data.preferences;
  if(page==='lessons'){
    const search=el('input');search.type='search';search.placeholder='Name, lead, or responsibility';
    area.append(field('Search agents',search));
    const grid=el('div',undefined,'grid memory-grid');
    const counts=new Map();
    for(const lesson of data.lessons)counts.set(lesson.scope,(counts.get(lesson.scope) || 0)+1);
    const descriptions=new Map(catalog.agents.map(r=>[r.name,r.description]));
    descriptions.set('all','Lessons shared across agent roles.');
    const names=[...new Set(['all',...catalog.agents.map(r=>r.name),...counts.keys()])];
    const tiles=names.map(name=>{
      const count=counts.get(name) || 0;
      const path=rolePath(name), description=descriptions.get(name) || '';
      const tile=card(path.split(' › ').pop(),description);
      if(parents.get(name))tile.append(el('small',rolePath(parents.get(name)),'muted'));
      tile.append(el('p',count+' '+(count===1?'lesson':'lessons')));
      const link=el('a','Open memory');link.href='#lessons/'+encodeURIComponent(name);
      tile.append(link);grid.append(tile);
      return {tile,terms:[name,path,description].join(' ').toLowerCase()};
    });
    const empty=el('p','No agents match your search.');empty.hidden=true;
    search.oninput=()=>{
      const query=search.value.trim().toLowerCase();
      for(const {tile,terms} of tiles)tile.hidden=!terms.includes(query);
      empty.hidden=tiles.some(({tile})=>!tile.hidden);
    };
    area.append(grid,empty);return;
  }
  if(!preferences){
    const name=decodeURIComponent(page.slice('lessons/'.length));
    const back=el('a','Back to agents');back.href='#lessons';area.append(back,el('h3',rolePath(name)));
    records=data.lessons.filter(record=>record.scope===name);
  }
  if(!records.length)area.append(el('p',preferences?'No saved preferences.':'No lessons in this scope yet.','empty'));
  for(const record of records){
    const c=preferences && record.title ? card(record.title,record.text) : card(record.text);
    c.append(badge(preferences?(record.enabled?'Enabled':'Disabled'):record.status));
    const projects=selectedProjects(record), agents=selectedAgents(record);
    for(const label of projects.length ? projects.map(id=>ids.get(id) || id) : ['All projects'])c.append(badge(label));
    for(const label of agents.length ? agents : ['All agents'])c.append(badge(label));
    if(!preferences){
      const link=el('a',ids.get(record.source_project));link.href='#project/'+record.source_project;
      c.append(el('p','Proposed in'),link,el('p','Evidence: '+record.evidence),el('p','Exceptions: '+record.counterexample));
      if(record.reason)c.append(el('p','Last decision: '+record.reason));
    }
    const edit=el('details');edit.append(el('summary',preferences?'Edit preference':'Review or edit lesson'),editor(record));
    c.append(edit);
    if(preferences){
      const confirm=el('div');
      confirm.hidden=true;
      const remove=button('Delete preference',()=>{
        remove.hidden=true;confirm.hidden=false;cancel.focus();
      });
      const cancel=button('Cancel',()=>{
        confirm.hidden=true;remove.hidden=false;remove.focus();
      });
      const errorMessage=el('p');errorMessage.setAttribute('role','alert');errorMessage.hidden=true;
      const accept=button('Delete',async()=>{
        accept.disabled=true;
        try{
          await api('preference_delete',{id:record.id,version:record.version});
          await route();$('notice').textContent='Preference deleted.';
        }catch(error){
          errorMessage.textContent=error.message.includes('Unknown action: preference_delete')
            ? 'This server is running an older version of ADE. Open the updated dashboard to delete this preference.'
            : error.message;
          errorMessage.hidden=false;
        }finally{accept.disabled=false;}
      });
      confirm.append(el('p','Delete this preference for all its projects and agents?'),cancel,accept,errorMessage);
      c.append(remove,confirm);
    }
    area.append(c);
  }
}
