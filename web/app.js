'use strict';
let current=null, tab='Workflow', chosenArtifact=null, chosenVersion=null, selection=null;
let workflow, selectedStage=null, graphObserver=null;
let selectedAgent=null, selectedAttempt=null, agentTab='Work', roles=new Map();
let snapshotRequest=0, polling=false;
const startingProjects=new Set();
let renderedUpdatedAt, renderedDashboardRun;
let agentFilter='', showCatalog=false, artifactFilter='', artifactStage='';
const projectTabs=['Workflow','Agents','Artifacts','Evaluations','Activity','Terminal'];
const $=id=>document.getElementById(id);
function el(tag,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;}
function button(text,fn,cls=''){
  const b=el('button',text,cls);
  b.type='button';
  b.onclick=async()=>{
    b.disabled=true;b.setAttribute('aria-busy','true');
    try{await fn();}catch(error){showError(error);}
    finally{b.disabled=false;b.removeAttribute('aria-busy');}
  };
  return b;
}

function askText(question,value=''){return new Promise(resolve=>{const d=el('dialog');const h=el('h2',question);const input=el('textarea');input.setAttribute('aria-label',question);input.value=value;const finish=value=>{d.close();d.remove();resolve(value);};d.append(h,input,button('Cancel',()=>finish(null)),button('Continue',()=>{if(input.value.trim())finish(input.value);},'primary'));d.addEventListener('cancel',e=>{e.preventDefault();finish(null);});document.body.append(d);d.showModal();input.focus();});}
function showError(e){$('notice').textContent=e.message||String(e);}
const readActions=new Set(['get','list','catalog','attempt','shared_settings','evaluation_benchmark','terminal_commands','export_archive']);
async function api(action,data={},download=false){
  const read=readActions.has(action);
  let response, value;
  try{
    response=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json'},
      signal:AbortSignal.timeout(15000),
      body:JSON.stringify({action,...(current?{project_id:current.id}:{}),...data})});
    if(download && response.ok)return await response.blob();
    value=await response.json();
  }catch(error){
    const message=error.name==='TimeoutError'?'The local ADE server took too long to respond.':
      response?'The local ADE server returned an unexpected response.':'Could not reach the local ADE server.';
    throw Error(message+(read?'':' Refresh the project to check whether the action was saved.'));
  }
  if(!response.ok || value.error)throw Error(value.error || 'The request failed (HTTP '+response.status+').');
  if(!read)$('notice').textContent='';
  return value.result ?? value;
}
async function list(){const ps=await api('list');$('projects').replaceChildren(...ps.map(p=>{const b=el('a',p.title || p.goal,'project');b.href='#project/'+p.id;b.append(el('small',`${stageName(p.stage)} · ${p.status}${p.attention?' · '+p.attention+' need attention':''}`));return b;}));return ps;}
function openProject(id){location.hash='project/'+id;}
function artifactLink(artifact, version, label=artifact.title){
  const link=el('a',label);
  const path=['project',current.id,'artifact',artifact.id].map(encodeURIComponent).join('/');
  link.href='#'+path+(version?'/'+version:'');
  return link;
}
async function route(){
  const page=location.hash.slice(1) || 'projects';
  const active=()=>page===(location.hash.slice(1) || 'projects');
  graphObserver?.disconnect();snapshotRequest++;current=null;
  const area=$('content');
  area.replaceChildren(el('p','Loading…','muted')); $('tabs').replaceChildren(); $('project-heading').replaceChildren();
  for(const link of document.querySelectorAll('aside nav a')){
    if(link.hash==='#'+page || (link.hash==='#projects' && page.startsWith('project/')))link.setAttribute('aria-current','page');
    else link.removeAttribute('aria-current');
  }
  if(page.startsWith('project/')){
    const [,id,section,artifactId,version]=page.split('/').map(decodeURIComponent);
    const [project,catalog]=await Promise.all([api('get',{project_id:id}),api('catalog')]);
    if(!active()) return;
    current=project; workflow=catalog.workflow; selectedStage=null; roles=new Map(catalog.agents.map(r=>[r.name,r])); selectedAgent=null; tab='Workflow'; chosenArtifact=null;chosenVersion=null;selection=null;
    agentFilter='';showCatalog=false;artifactFilter='';artifactStage='';
    if(section==='artifact'){
      tab='Artifacts';chosenArtifact=artifactId;chosenVersion=version?Number(version):null;
    }
    render();return;
  }
  if(page==='evaluations'){
    const benchmark=await api('evaluation_benchmark');
    if(active()){area.replaceChildren();benchmarkPage(area,benchmark);}
    return;
  }
  if(['preferences','lessons'].includes(page) || page.startsWith('lessons/')){
    const [data,catalog]=await Promise.all([api('shared_settings'),api('catalog')]);
    if(active()){area.replaceChildren();sharedPage(page,data,area,catalog);}
    return;
  }
  const projects=await list();
  if(!active()) return;
  area.replaceChildren();
  $('project-heading').append(el('h2','Projects'));
  const grid=el('div',undefined,'grid');
  for(const p of projects){
    const c=card(p.title || p.goal); c.append(badge(stageName(p.stage)),badge(p.status));
    if(p.attention)c.append(badge(p.attention+' need attention'));
    const link=el('a','Open project');link.href='#project/'+p.id;c.append(link);grid.append(c);
  }
  area.append(projects.length?grid:el('p','Create a project to get started.'));
}
function routeError(error){
  $('content').replaceChildren(card('Could not open this page',error.message),button('Try again',()=>route().catch(routeError),'primary'));
}
window.addEventListener('hashchange',()=>route().catch(routeError));
async function refresh(updateList=false){
  const id=current?.id;
  if(!id)return;
  const request=++snapshotRequest;
  const project=await api('get',{project_id:id});
  if(snapshotRequest!==request || current?.id!==id)return;
  current=project;
  $('connection').textContent='Connected · local workspace';
  render();
  if(updateList)await list();
}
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
function downloadFile(contents,name){
  const url=URL.createObjectURL(contents);
  const link=el('a');link.href=url;link.download=name;link.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function render(){
  graphObserver?.disconnect();
  if(!current)return;
  renderedUpdatedAt=current.updated_at;
  renderedDashboardRun=current.dashboard_running;
  const header=$('project-heading'), name=el('div',undefined,'project-name');
  name.append(el('h2',current.title || current.goal),button('Rename',async()=>{
    const title=await askText('Short project title',current.title || current.goal);
    if(title){await api('rename',{title});await refresh(true);}
  }));
  const toolbar=el('div',undefined,'toolbar project-meta');
  const runStatus=el('span',undefined,'project-run-status');runStatus.id='project-run-status';
  toolbar.append(badge(stageName(current.stage)),badge(current.status),runStatus,projectIdentity(current.id),button('Refresh project',()=>refresh(true)));
  const projectId=current.id;
  const projectActions=el('details',undefined,'project-actions');
  projectActions.append(el('summary','Project actions'),button('Download project ZIP',async()=>{
    const archive=await api('export_archive',{project_id:projectId},true);
    downloadFile(archive,'ade-project-'+projectId+'.zip');
    $('notice').textContent='Project export is ready.';
  }),button('Start a follow-up project',async()=>{
    const goal=await askText('What should the follow-up project accomplish?');
    if(goal){
      const project=await api('derive',{project_id:projectId,goal,copy_artifacts:true});
      await list();openProject(project.id);
    }
  }));
  header.replaceChildren(name,toolbar,projectActions);
  updateProjectRunStatus();
  $('tabs').replaceChildren(...projectTabs.map(t=>{
    const control=button(t,()=>{
      if(t==='Workflow' && location.hash.includes('/artifact/')){openProject(current.id);return;}
      tab=t;selectedAgent=null;chosenArtifact=null;chosenVersion=null;selection=null;render();
    },t===tab?'active':'');
    control.setAttribute('aria-pressed',String(t===tab));
    return control;
  }));
  const area=$('content');
  if(tab==='Activity'){
    let feed=area.querySelector('.activity-feed');
    if(!feed || feed.dataset.project!==current.id){
      feed=el('section',undefined,'activity-feed');feed.dataset.project=current.id;area.replaceChildren(feed);
    }
    activity(feed);
  }else{
    area.replaceChildren();({Workflow:overview,Agents:agents,Artifacts:projectArtifacts,Evaluations:projectEvaluations,Terminal:terminalPage}[tab])(area);
  }
}
function updateProjectRunStatus(){
  const status=$('project-run-status'), running=current.jobs.find(j=>j.status==='running');
  const text=running?'Running · '+agentName(running.agent):
    current.dashboard_running || startingProjects.has(current.id)?'Starting runner…':'';
  if(status && status.textContent!==text)status.textContent=text;
}
const stageNames={requirements:'Requirements',discover:'Discovery',design:'Design','task-plan':'Task plan',build:'Build',validate:'Validation',release:'Release',retro:'Retrospective'};
const stageName=s=>stageNames[s] || s;
function agentName(id){
  const name=id.replace(/-agent$/,'').replaceAll('-',' ');
  return name.charAt(0).toUpperCase()+name.slice(1);
}
function evaluationResult(value){
  const names={pass:'Pass',revise:'Needs revision',blocked:'Blocked',passed:'Passed',failed:'Failed',
    needs_fix:'Needs fix',queued:'Queued',running:'Running','query complete':'Query completed'};
  const label=el('span',names[value] || value,'badge');
  label.dataset.result=value;
  return label;
}
async function terminalPage(area){
  const section=el('section');
  area.append(section);
  section.append(el('h3','Connect your terminal'),el('p','Run these commands from the ADE checkout. They use the same project ID and local workspace as this dashboard.'),el('p','Loading commands…','muted'));
  try{
    const commands=await api('terminal_commands');
    if(!section.isConnected)return;
    section.lastChild.remove();
    for(const [title,description,command] of [
      ['Open in Claude Code','Launch a Claude Code session for this project. The session uses your Claude Code sign-in.',commands.claude],
      ['Continue from the ADE CLI','Run with the managed runner configured in your terminal.',commands.continue],
      ['Find the worktree','Print the Git working directory for this project.',commands.path]
    ]){
      if(!command)continue;
      const block=card(title,description);
      block.append(el('pre',command));
      if(navigator.clipboard)block.append(button('Copy command',async()=>{
        await navigator.clipboard.writeText(command);$('notice').textContent='Command copied.';
      }));
      section.append(block);
    }
  }catch(error){
    section.lastChild.replaceWith(card('Could not load terminal commands',error.message),button('Try again',render));
  }
}
function benchmarkPage(area,benchmark){
  $('project-heading').append(el('h2','ADE Evaluations'));
  const intro=card('Evaluator benchmark',
    'These synthetic cases check whether a judge identifies problems in a fixed deliverable and its evidence.');
  intro.append(el('p','Dataset validated. Opening this page makes no model calls. The dashboard does not track live benchmark runs.','muted'));
  area.append(intro);
  for(const [split,title] of [['regression','Regression'],['holdout','Holdout']]){
    const cases=benchmark.cases.filter(test=>test.split===split);
    area.append(el('h3',title+' cases · '+cases.length));
    for(const test of cases){
      const item=el('details',undefined,'evaluation-case'), heading=el('summary',test.task);
      heading.append(el('span',' Expected · ','muted'),evaluationResult(test.expected));
      item.append(heading,el('p','Role: '+agentName(test.agent),'muted'),
        el('h4','Candidate response'),el('p',test.candidate),
        el('h4','Supplied evidence'),el('pre',JSON.stringify(test.evidence,null,2)));
      area.append(item);
    }
  }
  const verification=card('Workflow and correctness tests',
    'The automated test suite checks agent routing, approval gates, retries, and data correctness. The scripted orders workshop uses dbt and DuckDB to reproduce and fix a retry bug.');
  verification.append(el('p','These run outside the dashboard. Project evaluations show evidence recorded during an individual project.','muted'));
  area.append(verification);
  const version=el('details');
  version.append(el('summary','Dataset version'),el('code',benchmark.dataset_hash));
  area.append(version);
}

function projectEvaluations(area){
  acceptanceMatrix(area);
  requiredValidation(area);
  const attempts=current.attempts || {};
  const starts=new Map(current.events.filter(event=>event.type==='job_started').map(event=>[event.attempt_id,event]));
  const jobs=new Map([...(current.archived_jobs || []),...current.jobs].map(job=>[job.id,job]));
  const benchmark=el('a','View ADE’s benchmark cases');benchmark.href='#evaluations';
  area.append(el('h3','Deliverable reviews'),
    el('p','Evaluator verdicts apply to the linked attempt. Stage approvals are recorded separately.','muted'));
  const reviews=[];
  for(const run of Object.values(attempts).reverse()){
    const judgement=run.evaluation;
    if(!judgement)continue;
    const review=card(agentName(run.agent)+' · '+stageName(run.stage),run.summary || run.task);
    review.append(evaluationResult(judgement.verdict));
    if(judgement.findings?.length){
      const list=el('ul');
      for(const finding of judgement.findings)list.append(el('li',typeof finding==='string'?finding:JSON.stringify(finding)));
      review.append(list);
    }
    const number=starts.get(run.id)?.attempt;
    review.append(button(number?'View reviewed attempt '+number:'View reviewed attempt',()=>openAgent(run.agent,'Evidence',run.id)));
    if(current.artifacts[judgement.artifact_id]){
      review.append(button('Open evaluator report',()=>openArtifact(judgement.artifact_id,judgement.version)));
    }
    reviews.push(review);
  }
  for(const job of current.jobs){
    if(job.agent!=='evaluation-agent' || attempts[job.subject_attempt]?.evaluation)continue;
    const subject=jobs.get(job.subject);
    const author=subject?agentName(subject.agent):'Deliverable';
    const review=card(author+' · '+stageName(job.stage),job.error || subject?.task || job.task);
    review.append(evaluationResult((job.status==='complete' && job.completion?.verdict) || job.status));
    if(job.attempt_id)review.append(button('View evaluator attempt',()=>openAgent(job.agent,'Evidence',job.attempt_id)));
    if(current.artifacts[job.artifact])review.append(button('Open evaluator report',()=>openArtifact(job.artifact,job.artifact_version)));
    reviews.push(review);
  }
  area.append(...(reviews.length?reviews:[el('p','No deliverable reviews recorded for this project.')]));

  area.append(el('h3','Validation reports and tool results'),
    el('p','Reports show the agent’s stated outcome. Tool results show what ADE executed and the scope of the check.','muted'));
  const toolTitles={validate_fixture:'Fixture data quality',run_incremental_suite:'Incremental replay checks',
    run_sql_fixture:'SQL fixture query',check_workspace:'Generated file syntax',run_publication_suite:'Synthetic publication checks'};
  let count=0;
  for(const event of [...current.events].reverse()){
    const {attempt_id,job,artifact,version,completion,result,tool}=event;
    const run=attempts[attempt_id];
    const assignment=jobs.get(job);
    const agent=run?.agent || event.agent || assignment?.agent;
    const agentLabel=agent?agentName(agent):'Project';
    const meta=[agentLabel,starts.get(attempt_id)?.attempt && 'Attempt '+starts.get(attempt_id).attempt].filter(Boolean).join(' · ');
    if(event.type==='job_finished' && completion?.validation_outcome){
      const report=card('Agent report · '+meta,completion.summary);
      report.append(evaluationResult(completion.validation_outcome));
      if(current.artifacts[artifact])report.append(button('Open report v'+version,()=>openArtifact(artifact,version)));
      area.append(report);count++;
    }else if(['tool_result','tool_failed'].includes(event.type) && Object.hasOwn(toolTitles,tool)){
      const execution=el('details',undefined,'evaluation-case'), heading=el('summary',toolTitles[tool]+' · '+meta);
      const state=event.type==='tool_failed'?'failed':result?.status || 'query complete';
      heading.append(evaluationResult(state));
      execution.append(heading,el('p',result?.scope || event.error || result?.reason || 'Recorded tool response','muted'),
        el('pre',JSON.stringify(result ?? {error:event.error},null,2)));
      if(run)execution.append(button('View attempt evidence',()=>openAgent(run.agent,'Evidence',run.id)));
      area.append(execution);count++;
    }
  }
  if(!count)area.append(el('p','No validation outcomes or executable checks recorded for this project.'));
  area.append(benchmark);
}
function acceptanceMatrix(area){
  const project=current, coverage=project.end_to_end_coverage;
  const section=el('section');
  section.append(el('h3','End-to-end coverage'));
  area.append(section);
  if(!coverage){
    section.append(el('p','Track how each expected outcome and risk is tested across the full workflow.'));
    if(project.stage==='requirements' && project.status==='active'){
      section.append(button('Require end-to-end coverage',async()=>{
        await api('enable_acceptance',{project_id:project.id});await refresh();
      }));
    }
    return;
  }
  const links=el('div',undefined,'toolbar');
  for(const [ref,label] of [[coverage.requirements,'Open requirements'],[coverage.plan,'Open task plan']]){
    if(ref && project.artifacts[ref.artifact_id]){
      links.append(artifactLink(project.artifacts[ref.artifact_id],ref.version,label+' v'+ref.version));
    }
  }
  if(project.status==='active'){
    links.append(button('Reopen requirements',async()=>{
      const reason=await askText('What outcome or risk needs another look?');
      if(reason){await api('revise_acceptance',{project_id:project.id,reason});await refresh();}
    }));
  }
  section.append(links);
  if(!coverage.requirements_ready) section.append(el('p','Waiting for the requirements agent to record the current outcomes and risks.'));
  else if(!coverage.plan_ready) section.append(el('p','Waiting for the task planner to map the current requirements and design to tests.'));
  if(!coverage.items.length)return;

  const statuses={waiting_for_files:'Waiting for published files',not_run:'Awaiting evidence',stale:'Evidence or plan is out of date'};
  const statusLabel=row=>statuses[row.status] || row.status;
  const ids=new Map(coverage.scenarios.map(row=>[row.id,row]));
  const table=el('table'), header=el('tr'), head=el('thead'), body=el('tbody'), scroll=el('div',undefined,'coverage-table');
  for(const title of ['Outcome or risk','Expected behavior','End-to-end tests','Scope'])header.append(el('th',title));
  head.append(header);table.append(head,body);scroll.append(table);section.append(scroll);
  const scopeOpen=project.status==='active' && ['requirements','discover','design','task-plan'].includes(project.stage);
  for(const item of coverage.items){
    const row=el('tr'), label=el('th',item.id+' · '+item.description), tests=el('td'), scope=el('td');
    label.scope='row';
    row.append(label,el('td',item.expected),tests,scope);
    const scenarios=item.scenarios;
    if(item.exclusion)scope.append(el('p',item.exclusion.reason));
    else if(!scenarios.length)tests.append(el('span','No test planned'));
    for(const id of scenarios){
      const scenario=ids.get(id);
      const assertion=scenario.evidence?.checks.find(check=>check.item===item.id);
      const result=scenario.status!=='stale' && assertion?(assertion.passed?'Passed':'Failed'):statusLabel(scenario);
      tests.append(button(id+' · '+result,()=>{
        const target=$('coverage-'+id);target.open=true;target.scrollIntoView({block:'nearest'});
      }));
    }
    if(scopeOpen){
      scope.append(button(item.exclusion?'Restore to scope':'Exclude',async()=>{
        const excluded=!item.exclusion;
        const reason=await askText(excluded?'Why is '+item.id+' outside the project scope?':'Why is '+item.id+' back in scope?');
        if(reason){await api('acceptance_disposition',{project_id:project.id,item_id:item.id,reason,excluded});await refresh();}
      }));
    }else if(!item.exclusion)scope.append(el('span','In scope'));
    body.append(row);
  }
  const plan=project.approvals['task-plan'];
  const readyForEvidence=coverage.plan_ready && plan && !plan.stale &&
    ['build','validate','release','retro'].includes(project.stage) && ['active','paused'].includes(project.status);
  for(const scenario of coverage.scenarios){
    const details=el('details',undefined,'evaluation-case');details.id='coverage-'+scenario.id;
    const title=el('summary',scenario.id+' · '+agentName(scenario.owner)+' · '+scenario.trigger);
    title.append(evaluationResult(statusLabel(scenario)));details.append(title);
    details.append(el('p','Starting state · '+scenario.initial_state),el('p','Verifier · '+scenario.verifier),
      el('p','Environment · '+scenario.environment));
    if(!scenario.evidence?.checks.length || scenario.status==='stale'){
      details.append(el('p','Expected observations'),el('pre',JSON.stringify(scenario.expected,null,2)));
    }
    const published=new Map(scenario.inputs.map(input=>[input.path,input]));
    for(const path of scenario.paths){
      const input=published.get(path);
      details.append(input?artifactLink(project.artifacts[input.artifact_id],input.version,path+' · v'+input.version):
        el('span',path+' · awaiting publication'),el('br'));
    }
    const proof=scenario.evidence;
    if(proof){
      details.append(el('p',(scenario.status==='stale'?'Earlier result · ':'Recorded result · ')+proof.status+' · '+proof.environment));
      if(/^https:\/\/[^\s]+$/i.test(proof.reference)){
        const link=el('a','Open execution evidence');link.href=proof.reference;details.append(link);
      }else details.append(el('p',proof.reference,'muted'));
      if(proof.blocked_reason)details.append(el('p',proof.blocked_reason));
      for(const check of proof.checks){
        const comparison=el('div',undefined,'card');
        comparison.append(el('h3',check.item),evaluationResult(check.passed?'passed':'failed'),
          el('p','Expected'),el('pre',JSON.stringify(check.expected,null,2)),
          el('p','Observed'),el('pre',JSON.stringify(check.actual,null,2)));
        details.append(comparison);
      }
    }
    if(readyForEvidence && scenario.inputs.length===scenario.paths.length){
      const entry=el('details');entry.append(el('summary','Record an external test run'));
      const environment=el('input'),reference=el('input'),observations=el('textarea'),blocked=el('textarea');
      environment.placeholder=scenario.environment;
      observations.placeholder=JSON.stringify(Object.fromEntries(Object.keys(scenario.expected).map(id=>[id,null])),null,2);
      entry.append(field('Execution environment',environment),field('Execution report URL or run reference',reference),
        field('Observed values by ID (JSON)',observations),field('Reason if execution was blocked',blocked),
        button('Save evidence',async()=>{
          const reason=blocked.value.trim();
          if(reason && observations.value.trim())throw Error('Provide observations or a blocked reason for this run.');
          let actual;
          if(!reason){
            try{actual=JSON.parse(observations.value);}catch{throw Error('Enter a JSON object with an observed value for each ID.');}
          }
          await api('record_acceptance',{project_id:project.id,scenario_id:scenario.id,scope:scenario.scope,inputs:scenario.inputs,
            environment:environment.value.trim(),reference:reference.value,observations:actual,blocked_reason:reason || undefined});
          await refresh();
          $('coverage-'+scenario.id)?.setAttribute('open','');
        },'primary'));
      details.append(entry);
    }
    section.append(details);
  }
}
function requiredValidation(area){
  const project=current;
  const checks=project.validation_requirements || [];
  const kinds=project.validation_kinds || {};
  const section=el('section');
  section.append(el('h3','Required validation'));
  if(!checks.length)section.append(el('p','No project-specific checks have been added.'));
  for(const check of checks){
    const item=card(kinds[check.kind],check.scenario);
    const statuses={waiting_for_files:'Waiting for published files',not_run:'Awaiting evidence',stale:'Evidence is for an earlier version'};
    item.append(evaluationResult(statuses[check.status] || check.status),
      el('p','Expected · '+check.expected),el('p','Required environment · '+check.environment,'muted'));
    for(const input of check.inputs){
      const artifact=project.artifacts[input.artifact_id];
      item.append(artifactLink(artifact,input.version,input.path+' · v'+input.version),el('br'));
    }
    if(check.evidence){
      item.append(el('p','Human-recorded evidence · '+check.evidence.environment),
        el('p',check.evidence.observed));
      const reference=check.evidence.reference;
      if(/^https:\/\/[^\s]+$/i.test(reference)){
        const link=el('a','Open evidence');link.href=reference;item.append(link);
      }else item.append(el('p',reference,'muted'));
    }
    if(project.status!=='done'){
      if(check.inputs.length===check.paths.length){
        const entry=el('details');entry.append(el('summary','Record observed result'));
        const status=selectOptions([['passed','Passed'],['failed','Failed'],['blocked','Blocked']],'blocked');
        const environment=el('input');environment.placeholder=check.environment;
        const observed=el('textarea'),reference=el('input');
        entry.append(field('Result',status),field('Execution environment',environment),
          field('Observed behavior or blocker',observed),field('Evidence URL or run reference',reference),
          button('Save evidence',async()=>{
            await api('record_validation',{project_id:project.id,check_id:check.id,inputs:check.inputs,
              status:status.value,environment:environment.value,observed:observed.value,reference:reference.value});
            await refresh();
          },'primary'));
        item.append(entry);
      }
      item.append(button('Withdraw check',async()=>{
        const reason=await askText('Why is this check no longer required?');
        if(reason){await api('withdraw_validation',{project_id:project.id,check_id:check.id,reason});await refresh();}
      }));
    }
    section.append(item);
  }
  if(project.status!=='done' && Object.keys(kinds).length){
    const add=el('details',undefined,'project-brief');add.append(el('summary','Add required check'));
    const kind=selectOptions(Object.entries(kinds),'sequence'), paths=el('textarea');
    const scenario=el('input'), expected=el('textarea'),environment=el('input');
    add.append(field('Check type',kind),field('Published workspace paths, one per line',paths),
      field('Scenario',scenario),field('Expected behavior',expected),field('Required environment',environment),
      button('Add check',async()=>{
        await api('require_validation',{project_id:project.id,kind:kind.value,
          paths:paths.value.split('\n').map(path=>path.trim()).filter(Boolean),
          scenario:scenario.value,expected:expected.value,environment:environment.value});
        await refresh();
      },'primary'));
    section.append(add);
  }
  area.append(section);
}
function elapsed(seconds){
  if(!Number.isFinite(seconds) || seconds<0)return 'Time unavailable';
  if(seconds<1)return Math.round(seconds*1000)+' ms';
  if(seconds<60)return seconds.toFixed(1)+' s';
  return Math.floor(seconds/60)+' min '+Math.floor(seconds%60)+' s';
}

function approvalEvidence(project){
  const refs=new Map();
  for(const assignment of project.jobs){
    if(assignment.stage!==project.stage)continue;
    if(assignment.artifact)refs.set(assignment.artifact,assignment.artifact_version);
    for(const input of Object.values(assignment.validation_inputs || {})){
      for(const file of input.files)refs.set(file.artifact_id,file.version);
    }
  }
  for(const artifact of Object.values(project.artifacts)){
    if(artifact.stage===project.stage && !artifact.origin && !refs.has(artifact.id)){
      refs.set(artifact.id,artifact.versions.at(-1).version);
    }
  }
  const list=el('ul',undefined,'review-links');
  for(const [id,version] of refs){
    const artifact=project.artifacts[id];
    if(!artifact)continue;
    const item=el('li');
    item.append(artifactLink(artifact,version,artifact.title+(version?' · v'+version:'')),
      el('small',agentName(artifact.owner),'muted'));
    list.append(item);
  }
  return list;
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
  const run=async action=>{
    if(startingProjects.has(p.id))return;
    startingProjects.add(p.id);render();
    try{await api(action,{project_id:p.id});if(current?.id===p.id)await refresh();}
    finally{
      startingProjects.delete(p.id);
      if(current?.id===p.id)render();
    }
  };
  const running=p.jobs.find(j=>j.status==='running');
  const failed=jobs.find(j=>['failed','blocked'].includes(j.status));
  const lastRequest=p.events.findLast(e=>['execution_requested','execution_request_failed','job_started'].includes(e.type));
  const callerBusy=p.dashboard_running || startingProjects.has(p.id);
  if(needsDecision){
    const inbox=el('section',undefined,'card decision-inbox');
    inbox.append(el('h3','Needs your input'));
    for(const q of questions){
      const row=el('div',undefined,'decision-row');
      row.append(el('span',q.text),button('Answer '+agentName(q.owner),()=>{
        openAgent(q.owner,'Questions');
        document.getElementById('question-'+q.id)?.querySelector('textarea')?.focus();
      }));
      inbox.append(row);
    }
    for(const r of reviews){
      const artifact=p.artifacts[r.artifact];
      if(!artifact)continue;
      const row=el('div',undefined,'decision-row');
      const label=r.status==='draft'?'Submit draft feedback':'Review open comments';
      row.append(el('span',label),artifactLink(artifact,r.version,artifact.title+' · v'+r.version));
      inbox.append(row);
    }
    if(p.proposals.some(a=>a.status==='proposed')){
      const link=button('Review proposed specialists',()=>$('proposed-specialists')?.scrollIntoView({block:'start'}));
      inbox.append(link);
    }
    area.append(inbox);
  }
  let canApprove=false;
  if(p.status==='done')status.textContent='Project complete';
  else if(p.status==='paused'){
    status.textContent='Project paused';
    if(running){
      box.append(el('p','An attempt is still marked as running. Requeue it after its worker exits.'));
      const recover=button('Requeue interrupted task',async()=>{
        if(await window.confirm('Has the worker stopped? This will abandon its current attempt and requeue the task.')){
          await api('recover');await refresh();
        }
      });
      recover.disabled=Boolean(callerBusy);
      actions.append(recover);
    }
  }
  else if(running){
    status.textContent=agentName(running.agent)+' is running';
    box.insertBefore(el('p',running.task),actions);
    const attempt=el('p',undefined,'muted');
    attempt.append(document.createTextNode('Attempt '+running.attempts+' · '),runTime(running.started_at));
    box.insertBefore(attempt,actions);
    actions.append(button('View agent',()=>openAgent(running.agent)));
  }else if(callerBusy){
    status.textContent='Preparing the next task';
    box.insertBefore(el('p','ADE is starting the runner or moving to the next assignment.'),actions);
  }
  else if(needsDecision){
    status.textContent='Waiting for your input';
  }else if(failed){
    status.textContent=agentName(failed.agent)+' needs attention';
    box.insertBefore(el('p',failed.error || failed.task),actions);
    actions.append(button('Inspect task and retry',()=>openAgent(failed.agent)));
  }
  else if(ready.length){
    status.textContent='Ready to run · '+agentName(ready[0].agent);
    box.insertBefore(el('p',ready[0].task),actions);
    for(const input of Object.values(ready[0].validation_inputs || {})){
      for(const file of input.files)box.insertBefore(el('p',file.path+' · v'+file.version),actions);
    }
    actions.append(button('Run next task',()=>run('run'),'primary'),button('Run until input needed',()=>run('drive')));
    if(lastRequest?.type==='execution_request_failed'){
      box.insertBefore(el('p',lastRequest.error,'run-error'),actions);
    }
  }else if(p.stage==='design' && p.technical_spec_pending){
    status.textContent='Technical specification ready to draft';
    actions.append(button('Draft technical specification',()=>run('run'),'primary'));
  }else if(jobs.some(j=>j.status!=='complete'))status.textContent='Waiting for task dependencies';
  else if(p.coverage_blockers?.length){
    status.textContent='End-to-end coverage needs attention';
    for(const gap of p.coverage_blockers)box.append(el('p',gap));
    actions.append(button('Open coverage',()=>{tab='Evaluations';render();}));
  }else if((p.stage==='validate' && p.missing_validation?.length) ||
          (['validate','release'].includes(p.stage) && p.validation_requirements?.some(check=>check.status!=='passed'))){
    status.textContent='Waiting for passing test evidence';
    const missing=(p.missing_validation || []).map(id=>p.artifacts[id]?.title || id);
    if(missing.length)box.append(el('p',missing.join(', ')));
    for(const check of (p.validation_requirements || []).filter(check=>check.status!=='passed')){
      box.append(el('p',p.validation_kinds[check.kind]+' · '+check.scenario));
    }
    actions.append(button('Review required validation',()=>{tab='Evaluations';render();}));
  }else if(pendingGate){
    canApprove=true;
    status.textContent=p.stage==='validate'?'Validation evidence ready for your review':'Waiting for your approval · '+stageName(p.stage);
    const spec=p.stage==='design'?p.technical_spec:null;
    if(spec){
      const artifact=p.artifacts[spec.artifact_id];
      status.textContent='Technical specification ready for review';
      box.insertBefore(artifactLink(artifact,spec.version,'Review technical specification · v'+spec.version),actions);
    }
    actions.append(button('Approve '+stageName(p.stage).toLowerCase(),async()=>{
      const quote=await askText('Record your approval for '+stageName(p.stage));
      if(quote){
        await api('approve',{stage:p.stage,quote,recommendation_attempts:Array.from(area.querySelectorAll('[name="endorse"]:checked'),i=>i.value)});
        await refresh();
        $('notice').textContent=stageName(p.stage)+' approved.';
      }
    },'primary'));
    if(!spec){
      const links=approvalEvidence(p);
      if(links.childElementCount)box.insertBefore(links,actions);
    }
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
function runTime(start){
  const clock=el('span',elapsed(Date.now()/1000-start));
  if(Number.isFinite(start))clock.dataset.runningSince=start;
  return clock;
}

function stageGraph(area,p,stage){
  const nodes=[], byJob=new Map();
  const ready=p.status==='active' && !p.jobs.some(j=>j.status==='running') &&
    !p.questions.some(q=>q.answer===null) && !p.dashboard_running;
  const attempts=Object.values(p.attempts || {});
  const starts=new Map(p.events.filter(e=>e.type==='job_started').map(e=>[e.attempt_id,e.attempt]));
  const revisions=new Map(p.events.filter(e=>e.type==='builder_revision_requested').map(e=>[e.attempt_id,e.target_job]));
  for(const job of p.jobs.filter(j=>j.stage===stage || (stage==='build' && j.during_build && j.stage==='validate'))){
    const runs=attempts.filter(a=>a.job_id===job.id).sort((a,b)=>a.started_at-b.started_at);
    const items=runs.map((a,i)=>({job,run:a,id:a.id,title:agentName(job.agent),
      detail:'Attempt '+(starts.get(a.id) || i+1)+' · '+elapsed((a.finished_at ?? (a.status==='running'?Date.now()/1000:NaN))-a.started_at),
      status:revisions.has(a.id)?'Revision requested':a.status,parents:[]}));
    if(!items.length || (job.status==='queued' && items.at(-1).run.status!=='running')){
      const status=job.status==='queued' && ready && p.runnable_jobs?.includes(job.id)?'Ready':job.status;
      items.push({job,id:'job-'+job.id,title:agentName(job.agent),detail:job.task,status,parents:[]});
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
    item.append(n.job?button(n.title,()=>openAgent(n.job.agent,n.run?'Evidence':'Work',n.run?.id),'dag-agent'):el('strong',n.title),
      badge(n.status),el('div',n.detail));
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
    const jobs=current.jobs.filter(j=>j.stage===s || (s==='build' && j.stage==='validate' && j.during_build));
    const completed=jobs.filter(j=>j.status==='complete').length;
    const b=button(stageName(s),()=>{selectedStage=s;render();},s===stage?'active':'');
    const count=jobs.length?completed+'/'+jobs.length+' done':'No tasks';
    b.append(el('small',(s===current.stage?'Current · ':'')+count));
    b.setAttribute('aria-pressed',String(s===stage));
    nav.append(b);
  }
  area.append(nav,el('h3',stageName(stage)+' tasks'));stageGraph(area,current,stage);
  const assignments=current.jobs.filter(job=>job.stage===stage || (stage==='build' && job.during_build));
  if(assignments.length){
    const details=el('details',undefined,'project-brief');
    const byId=new Map(current.jobs.map(job=>[job.id,job]));
    details.append(el('summary','Task list · '+assignments.length));
    for(const job of assignments){
      const row=el('div',undefined,'decision-row');
      const label=el('div');
      label.append(el('strong',agentName(job.agent)),el('p',job.task,'muted'));
      const parent=byId.get(job.assigned_by_job);
      if(parent)label.append(el('small','Assigned by '+agentName(parent.agent),'muted'));
      const links=el('div',undefined,'toolbar');
      links.append(badge(job.status),button('View task',()=>openAgent(job.agent,job.attempt_id?'Evidence':'Work',job.attempt_id)));
      if(current.artifacts[job.artifact])links.append(artifactLink(current.artifacts[job.artifact],job.artifact_version,'Open output'));
      row.append(label,links);details.append(row);
    }
    area.append(details);
  }
}

function overview(area){
  const canApprove=workflowControls(area,workflow);
  workflowMap(area);
  const brief=el('details',undefined,'project-brief');
  brief.append(el('summary','Project goal'),el('p',current.goal));
  if (current.worktree) {
    const tree = current.worktree;
    brief.append(el('p', 'Git branch: ' + tree.branch), el('code', tree.path));
  }
  area.append(brief);
const candidates=current.jobs.filter(j=>j.stage===current.stage && j.status==='complete' && j.attempt_id && j.agent!=='evaluation-agent');
if(canApprove && candidates.length){const choices=el('details');choices.append(el('summary','Recommendations you endorse with this approval (optional)'));
for(const j of candidates){const row=el('label');const input=el('input');input.type='checkbox';input.name='endorse';input.value=j.attempt_id;row.append(input,document.createTextNode(j.agent+' · '+(j.completion?.summary || j.task)));choices.append(row,el('br'));}area.append(choices);}
const ask=card('Talk to your coordinator');const input=el('textarea');input.setAttribute('aria-label','Message to the coordinator');input.placeholder='Ask a question, clarify the goal, or request a change…';ask.append(input,button('Send to coordinator',async()=>{if(!input.value.trim()){input.focus();throw Error('Enter a message for the coordinator.');}await api('ask',{text:input.value});await refresh();$('notice').textContent='Message sent to the coordinator.';},'primary'));area.append(ask);
const approvals=current.events.filter(e=>e.type==='gate_approved');
if(approvals.length){const history=card('Human stage approvals');for(const e of approvals)history.append(el('p',e.stage),el('blockquote',e.quote));area.append(history);}
const proposals=el('section');proposals.id='proposed-specialists';
for(const p of current.proposals.filter(p=>p.status==='proposed')){const c=card('Proposed specialists',p.agents.join(', ')+' — '+p.reason);for(const decision of ['accept','reject'])c.append(button(decision,async()=>{const reason=await askText('Reason:');if(reason){await api('proposal_decide',{proposal_id:p.id,decision,reason});await refresh();}}));proposals.append(c);}
area.append(proposals);}
function openAgent(name,section='Work',attempt=null){
  tab='Agents';selectedAgent=name;selectedAttempt=attempt;agentTab=section;chosenArtifact=null;chosenVersion=null;selection=null;render();
}
function openArtifact(id,version=null){
  if(!current.artifacts[id])throw Error('This artifact is no longer available.');
  if(tab!=='Agents'){tab='Artifacts';selectedAgent=null;}
  else{selectedAgent=current.artifacts[id].owner;agentTab='Artifacts';}
  chosenArtifact=id;chosenVersion=version;selection=null;render();
}
function searchBox(label,value,update){
  const input=el('input');input.type='search';input.value=value;
  input.oninput=()=>update(input.value);
  return field(label,input);
}
function projectAgentNames(){
  return new Set([...current.jobs.map(j=>j.agent),...(current.archived_jobs || []).map(j=>j.agent),
    ...Object.values(current.artifacts).map(a=>a.owner),...current.questions.map(q=>q.owner),
    ...Object.values(current.attempts || {}).map(run=>run.agent)]);
}

function agents(area){
  const assigned=projectAgentNames();
  if(selectedAgent){
    area.append(button('Back to agents',()=>{selectedAgent=null;render();}),el('h2',agentName(selectedAgent)));
    const details=roles.get(selectedAgent);
    if(details){
      area.append(el('p',details.description));
      if(details.parent)area.append(button('Reports to '+agentName(details.parent),()=>openAgent(details.parent)));
      const reports=[...roles.values()].filter(role=>role.parent===selectedAgent);
      if(reports.length){
        const team=el('details',undefined,'project-brief');
        team.append(el('summary','Specialists and reports · '+reports.length));
        for(const role of reports)team.append(button(agentName(role.name)+(assigned.has(role.name)?'':' · Unassigned'),()=>openAgent(role.name)));
        area.append(team);
      }
    }
    const sections={Work:work,Artifacts:artifacts,Questions:questions,Decisions:decisions,Evidence:evidence};
    const nav=el('nav');nav.setAttribute('aria-label','Agent records');
    for(const name of Object.keys(sections))nav.append(button(name,()=>{agentTab=name;selectedAttempt=null;render();},agentTab===name?'active':''));
    const body=el('section');area.append(nav,body);sections[agentTab](body);return;
  }
  const grid=el('div',undefined,'grid directory-grid');
  function results(){
    grid.replaceChildren();
    const query=agentFilter.trim().toLowerCase();
    const names=showCatalog?new Set([...roles.keys(),...assigned]):assigned;
    for(const name of names){
      const role=roles.get(name);
      if(![name,agentName(name),role?.description,role?.parent].join(' ').toLowerCase().includes(query))continue;
      const jobs=current.jobs.filter(j=>j.agent===name);
      const count=Object.values(current.artifacts).filter(a=>a.owner===name).length;
      const pending=current.questions.filter(q=>q.owner===name && q.answer===null).length;
      const c=card(agentName(name),role?.description);
      c.append(el('p',assigned.has(name)?jobs.length+' current tasks · '+count+' artifacts':'Unassigned in this project','muted'));
      if(role?.parent)c.append(el('p','Reports to '+agentName(role.parent),'muted'));
      if(jobs.some(j=>j.status==='running'))c.append(badge('Running'));
      if(pending)c.append(badge(pending+' unanswered'));
      c.append(button('Open '+agentName(name),()=>openAgent(name)));grid.append(c);
    }
    if(!grid.children.length)grid.append(el('p','No agents match your search.'));
  }
  const controls=el('div',undefined,'toolbar');
  for(const [label,all] of [['Project agents · '+assigned.size,false],['Full catalog · '+roles.size,true]]){
    const control=button(label,()=>{showCatalog=all;render();},showCatalog===all?'active':'');
    control.setAttribute('aria-pressed',String(showCatalog===all));controls.append(control);
  }
  area.append(el('h3','Agents'),controls,searchBox('Search agents',agentFilter,value=>{agentFilter=value;results();}),grid);
  results();
}
function work(area){
  const jobs=current.jobs.filter(j=>j.agent===selectedAgent);
  if(!jobs.length)area.append(el('p','No current assignments for this agent.'));
  const byId=new Map([...(current.archived_jobs || []),...current.jobs].map(j=>[j.id,j]));
  for(const j of jobs){
    const c=card(stageName(j.stage),j.task);
    c.append(badge(j.status),el('p',j.attempts?'Attempts: '+j.attempts:'Awaiting first attempt','muted'));
    if(j.error)c.append(el('p',j.error));
    const assigner=byId.get(j.assigned_by_job);
    if(assigner)c.append(button('Assigned by '+agentName(assigner.agent),()=>openAgent(assigner.agent)));
    for(const id of j.depends_on || []){
      const dependency=byId.get(id);
      if(dependency)c.append(button('Depends on '+agentName(dependency.agent),()=>openAgent(dependency.agent)));
    }
    const delegated=current.jobs.filter(job=>job.assigned_by_job===j.id);
    if(delegated.length){
      const details=el('details');details.append(el('summary','Delegated tasks · '+delegated.length));
      for(const job of delegated){
        const task=el('p',job.task+' ');
        task.append(button(agentName(job.agent)+' · '+job.status,()=>openAgent(job.agent)));details.append(task);
      }
      c.append(details);
    }
    if(j.artifact)c.append(button('Open artifact',()=>openArtifact(j.artifact,j.artifact_version)));
    if(['failed','blocked'].includes(j.status))c.append(button('Authorize retry',async()=>{
      const reason=await askText('Why retry? This resets the attempt budget.');
      if(reason){await api('retry',{job_id:j.id,reason});await refresh();}
    }));
    area.append(c);
  }
}
function projectArtifacts(area){
  const artifact=current.artifacts[chosenArtifact];
  if(artifact){
    const workflowLink=el('a','Back to workflow');workflowLink.href='#project/'+current.id;
    area.append(button('Back to project artifacts',()=>{chosenArtifact=null;selection=null;render();}),
      location.hash.includes('/artifact/')?workflowLink:button('Back to workflow',()=>{tab='Workflow';render();}),
      el('h3',artifact.title),button('View producing agent',()=>{
        tab='Agents';selectedAgent=artifact.owner;agentTab='Artifacts';selection=null;render();
      }));
    artifactDetail(area,artifact);return;
  }
  if(chosenArtifact)area.append(el('p','The linked artifact is unavailable in this project.','run-error'));
  const all=Object.values(current.artifacts).sort((a,b)=>b.versions.at(-1).at-a.versions.at(-1).at);
  area.append(el('h3','Project artifacts'));
  if(!all.length){area.append(el('p','Artifacts appear here as agents write them.'));return;}
  const rows=el('div',undefined,'artifact-list');
  function results(){
    const query=artifactFilter.trim().toLowerCase();
    rows.replaceChildren();
    for(const a of all){
      if(artifactStage && a.stage!==artifactStage)continue;
      if(![a.title,a.workspace_path,a.owner,agentName(a.owner),stageName(a.stage)].join(' ').toLowerCase().includes(query))continue;
      const latest=a.versions.at(-1);
      const row=el('article',undefined,'artifact-row');
      const label=el('div');
      label.append(el('h4',a.title),el('p',agentName(a.owner)+' · '+stageName(a.stage)+' · v'+latest.version,'muted'));
      if(a.workspace_path)label.append(el('code',a.workspace_path));
      row.append(label,button('Open '+a.title,()=>openArtifact(a.id)));rows.append(row);
    }
    if(!rows.children.length)rows.append(el('p','No artifacts match these filters.'));
  }
  const phases=selectOptions([['','All stages'],...workflow.stages.map(s=>[s,stageName(s)])],artifactStage);
  phases.onchange=()=>{artifactStage=phases.value;results();};
  const filters=el('div',undefined,'toolbar artifact-filters');
  filters.append(searchBox('Search by title, file, or agent',artifactFilter,value=>{artifactFilter=value;results();}),field('Stage',phases));
  area.append(filters,rows);results();
}
function artifacts(area){const all=Object.values(current.artifacts).filter(a=>a.owner===selectedAgent);if(!all.length){area.append(el('p','This agent has no artifacts yet.','empty'));return;}
const picker=el('select');picker.setAttribute('aria-label','Artifact');for(const a of all){const o=el('option',a.title+' · '+a.owner);o.value=a.id;picker.append(o);}chosenArtifact=all.some(a=>a.id===chosenArtifact)?chosenArtifact:all[0].id;picker.value=chosenArtifact;picker.onchange=()=>{chosenArtifact=picker.value;chosenVersion=null;selection=null;render();};area.append(picker);
artifactDetail(area,current.artifacts[chosenArtifact]);}
function artifactDetail(area,a){
const latest=a.versions.at(-1);const v=chosenVersion?a.versions.find(v=>v.version===chosenVersion):latest;const versions=el('select');versions.setAttribute('aria-label','Artifact version');for(const x of [...a.versions].reverse()){const o=el('option','Version '+x.version);o.value=x.version;versions.append(o);}versions.value=v?.version ?? '';versions.onchange=()=>{chosenVersion=Number(versions.value);selection=null;render();};area.append(versions,el('p',agentName(a.owner)+' · '+stageName(a.stage),'muted'));
if(!v){area.append(el('p','This artifact version is unavailable. Choose an available version.','run-error'));return;}
area.append(button('Download this version',()=>{
  const file=(a.workspace_path || (a.title+'.md')).split('/').pop().replace(/[^a-z0-9._-]+/gi,'-');
  const dot=file.lastIndexOf('.');
  const name=dot>0?file.slice(0,dot)+'-v'+v.version+file.slice(dot):file+'-v'+v.version;
  downloadFile(new Blob([v.body],{type:'application/octet-stream'}),name);
}));
if(v.spec_sources?.length){
  const sources=el('details'), list=el('ul');
  sources.append(el('summary','Supporting artifacts · '+v.spec_sources.length));
  for(const ref of v.spec_sources){
    const source=current.artifacts[ref.artifact_id];
    if(source){
      const item=el('li');
      item.append(artifactLink(source,ref.version,ref.title+' · v'+ref.version));list.append(item);
    }
  }
  sources.append(list);area.append(sources);
}
if(v.version>1){const details=el('details');details.append(el('summary','Compare with previous version'),el('pre',simpleDiff(a.versions[v.version-2].body,v.body)));area.append(details);}
const pre=el('pre',v.body);pre.id='artifact-body';pre.tabIndex=0;pre.setAttribute('aria-label',v.version===latest.version?'Artifact text. Select text to comment.':'Historical artifact text.');const capture=()=>{const s=window.getSelection();if(!s||!s.rangeCount||s.isCollapsed)return;const r=s.getRangeAt(0);if(!pre.contains(r.commonAncestorContainer))return;const before=document.createRange();before.selectNodeContents(pre);before.setEnd(r.startContainer,r.startOffset);const start=Array.from(before.toString()).length;const quote=r.toString();selection={start,end:start+Array.from(quote).length,quote};$('selection-label').textContent='Selected: '+quote.slice(0,160);};if(v.version===latest.version){pre.onmouseup=capture;pre.onkeyup=capture;}area.append(pre);
const pane=el('div',undefined,'review-pane');pane.append(el('h3','Review in chunks'));const label=el('p','Select a passage above, then add a comment.','muted');label.id='selection-label';pane.append(label);const text=el('textarea');text.placeholder='What should change, or what needs clarification?';const draftKey='ade-draft-'+current.id+'-'+a.id+'-'+v.version;text.value=sessionStorage.getItem(draftKey)||'';text.oninput=()=>sessionStorage.setItem(draftKey,text.value);pane.append(text);
let review=[...current.reviews].reverse().find(r=>r.artifact===a.id&&r.version===v.version&&r.status==='draft');const save=button('Save draft comment',async()=>{if(v.version!==latest.version)throw Error('Start feedback on the current version.');if(!selection||!text.value.trim())throw Error('Select text and enter your feedback.');if(!review)review=await api('review_start',{artifact_id:a.id,version:v.version});await api('comment',{review_id:review.id,...selection,text:text.value});sessionStorage.removeItem(draftKey);selection=null;await refresh();});pane.append(save,el('p','Draft comments are saved to the project. Agents act only after you submit the review.','muted'));
const decision=selectOptions([['','Choose a decision'],['approve','Approve artifact'],['request_changes','Request changes'],['questions','Ask questions']],'');
decision.required=true;
const submit=button('Submit review',async()=>{
  if(text.value.trim())throw Error('Save your current draft comment first.');
  if(!decision.value){decision.reportValidity();return;}
  const quote=await askText('What should be recorded with your review decision?');
  if(!quote)return;
  if(!review)review=await api('review_start',{artifact_id:a.id,version:v.version});
  await api('review_submit',{review_id:review.id,decision:decision.value,quote});
  await refresh();
  $('notice').textContent=decision.value==='approve'?'Artifact approved.':'Review submitted.';
},'primary');
pane.append(field('Review decision',decision),submit);
if(v.version===latest.version)area.append(pane);
else area.append(el('p','This is a historical version. Open the latest version to submit a new review.','muted'));
for(const r of current.reviews.filter(r=>r.artifact===a.id)){const c=card(`Review · v${r.version} · ${r.status}`,r.human_quote);for(const item of r.comments){c.append(el('blockquote',item.quote),el('p',item.text),badge(item.status));if(item.response)c.append(el('p','Agent response: '+item.response),el('p','Evidence: '+JSON.stringify(item.evidence),'muted'));if(item.status==='addressed')c.append(button('Mark resolved',async()=>{await api('resolve',{comment_id:item.id});await refresh();}));}area.append(c);}}
function simpleDiff(before,after){const a=before.split('\n'),b=after.split('\n');let i=0;while(i<a.length&&i<b.length&&a[i]===b[i])i++;let endA=a.length,endB=b.length;while(endA>i&&endB>i&&a[endA-1]===b[endB-1]){endA--;endB--;}return [...a.slice(Math.max(0,i-2),i).map(x=>'  '+x),...a.slice(i,endA).map(x=>'- '+x),...b.slice(i,endB).map(x=>'+ '+x),...b.slice(endB,endB+2).map(x=>'  '+x)].join('\n')||'No text change.';}
function evidence(area){
  const records=Object.values(current.attempts || {}).filter(run=>run.agent===selectedAgent).reverse();
  if(!records.length) area.append(el('p','No attempt records. Older runs have job-level activity only.'));
  for(const run of records){
    const item=el('details');
    const start=current.events.find(e=>e.type==='job_started' && e.attempt_id===run.id);
    const summary=(start?'Attempt '+start.attempt:'Attempt '+run.id)+' · '+stageName(run.stage)+' · '+run.status;
    item.append(el('summary',summary));
    item.ontoggle=async()=>{
      if(!item.open || item.children.length>1) return;
      try{
        const trace=await api('attempt',{attempt_id:run.id});
        item.append(el('p',trace.summary || trace.task));
        if(run.error)item.append(el('p',run.error,'run-error'));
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
    item.open=run.id===selectedAttempt;
    area.append(item);
  }
}
function questions(area){const owned=current.questions.filter(q=>q.owner===selectedAgent);for(const q of owned){const c=card(q.text);c.id='question-'+q.id;c.append(badge(q.answer===null?'Pending':'Answered'));if(q.answer!==null)c.append(el('p','Your answer: '+q.answer));else{const input=el('textarea');input.setAttribute('aria-label','Your answer to '+q.text);for(const option of q.options)c.append(button(option+(q.recommended===option?' (recommended)':''),()=>{input.value=option;input.focus();}));c.append(input,button('Submit answer',async()=>{if(!input.value.trim()){input.focus();throw Error('Enter or select an answer.');}await api('answer',{question_id:q.id,answer:input.value});await refresh();$('notice').textContent='Answer saved.';},'primary'));}area.append(c);}if(!owned.length)area.append(el('p','This agent has no recorded questions.','empty'));}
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
    if(event.type==='artifact_written' && current.artifacts[event.artifact]){
      row.insertBefore(button('Open artifact v'+event.version,()=>openArtifact(event.artifact,event.version)),row.lastChild);
    }
    feed.prepend(row);
  }
}
$('new').onclick=async()=>{try{const goal=await askText('What would you like to accomplish?');if(goal){const p=await api('create',{goal,require_e2e:true});await list();await openProject(p.id);}}catch(e){showError(e);}};
async function start(){
  if(location.hash && location.hash !== '#projects')list().catch(showError);
  await route();
  $('connection').textContent='Connected · local workspace';
}
start().catch(error=>{$('connection').textContent='Connection interrupted';routeError(error);});
async function pollProject(){
  if(!current || polling)return;
  const {id,updated_at}=current;
  const generation=snapshotRequest;
  polling=true;
  try{
    const project=await api('get',{project_id:id,if_updated_at:updated_at});
    if(current?.id!==id || generation!==snapshotRequest)return;
    $('connection').textContent='Connected · local workspace';
    if(project.unchanged)current.dashboard_running=project.dashboard_running;
    else current=project;
    updateProjectRunStatus();
    const changed=renderedUpdatedAt!==current.updated_at || renderedDashboardRun!==current.dashboard_running;
    const editing=document.querySelector('dialog[open], [name=endorse]:checked') ||
      document.activeElement?.matches('textarea, input, select');
    const reading=(tab==='Artifacts' && chosenArtifact) || tab==='Terminal' ||
      (tab==='Evaluations' && document.querySelector('.evaluation-case[open]')) ||
      (tab==='Agents' && selectedAgent && agentTab!=='Work');
    if(changed && !editing && !reading)render();
    for(const clock of document.querySelectorAll('[data-running-since]')){
      clock.textContent=elapsed(Date.now()/1000-Number(clock.dataset.runningSince));
    }
  }catch(error){
    if(current?.id===id && generation===snapshotRequest)$('connection').textContent=error.message+' Reconnecting…';
  }finally{
    polling=false;
  }
}
setInterval(pollProject,3000);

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
