'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const head='a'.repeat(40);
const row={oid:head,parents:[],time:1700000000,author:'Fixture',subject:'Observe work',refs:['heads/main']};
async function view(t,result,options={}){
  const browser=await chromium.launch({executablePath:process.env.BROWSER_EXECUTABLE});
  t.after(()=>browser.close());
  const page=await browser.newPage({viewport:{width:options.width||390,height:844},deviceScaleFactor:2,reducedMotion:'reduce'});
  page.setDefaultTimeout(6000);
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  t.after(()=>assert.deepEqual(errors,[]));
  const data=JSON.parse(fs.readFileSync('demo.json'));
  Object.assign(data,{live:true,demo:false,collection_running:false});
  data.repositories=data.repositories.slice(0,options.count||1);
  data.repositories.forEach((r,i)=>Object.assign(r,{id:'local-'+i,status:'ok',source_kind:'local'}));
  options.prepare?.(data.repositories[0],data.repositories);
  const html=fs.readFileSync('dashboard.html','utf8').replace('__GIT_DASHBOARD_DATA__',JSON.stringify(data).replaceAll('<','\\u003c'));
  await page.route('**/*',route=>{
    const path=new URL(route.request().url()).pathname;
    if(path==='/')return route.fulfill({contentType:'text/html',body:html});
    if(path==='/api/history-graph')return typeof result==='function'?result(route):route.fulfill({json:result});
    if(path==='/api/snapshot')return route.fulfill({json:data});
    return route.abort();
  });
  await page.goto('http://127.0.0.1:18765/'+(options.preview?'#history-graph':''));
  return page;
}
test('local tip dates, unavailable dates and narrow keyboard selection',async t=>{
  const page=await view(t,{head,rows:[row],branches:[
    {oid:head,name:'main',time:1700000000},{name:'<b>older',oid:'b'.repeat(40),time:null}]});
  await page.click('#graph-load');
  await page.press('#graph-branches summary','Enter');
  const panel=page.locator('#graph-branches');
  assert.match(await panel.innerText(),/2023.*main/s);
  assert.match(await panel.innerText(),/unknown.*outside/s);
  assert.equal(await panel.locator('b').count(),0);
  await panel.locator('button').press('Enter');
  assert.match(await page.innerText('#graph-detail'),/Observe work/);
  assert.ok(await panel.evaluate(n=>n.scrollWidth<=n.clientWidth));
  if(process.env.CAS_CAPTURE)await page.locator('#history-graph').screenshot({path:process.env.CAS_CAPTURE});
});

test('single selected checkout loads once and refresh remains manual',async t=>{
  let calls=0;
  const page=await view(t,route=>{
    assert.deepEqual(route.request().postDataJSON(),{repository:'local-0'});
    calls++;
    return route.fulfill({json:{head,rows:[row]}});
  });
  await page.locator('.graph-row').waitFor();
  assert.equal(calls,1);
  await page.click('#graph-load');
  await page.locator('.graph-row').waitFor();
  assert.equal(calls,2);
});
test('switching the dashboard checkout cancels the previous request',async t=>{
  let release,started;
  const pending=new Promise(resolve=>release=resolve),first=new Promise(resolve=>started=resolve);
  const page=await view(t,async route=>{
    const id=route.request().postDataJSON().repository;
    if(id==='local-0'){started();await pending;}
    await route.fulfill({json:{head,rows:[{...row,subject:id}]}}).catch(()=>{});
  },{count:2});
  await page.selectOption('#repo-select',{index:1});
  await page.waitForFunction(()=>document.getElementById('graph-status').textContent.includes('Reading local history'));
  await Promise.race([first,page.waitForTimeout(4000).then(()=>{throw Error('request missing')})]);
  await page.selectOption('#repo-select',{index:2});
  await page.getByText('local-1',{exact:true}).first().waitFor();
  release();
  await page.waitForLoadState('networkidle');
  assert.match(await page.innerText('#graph-list'),/local-1/);
  assert.doesNotMatch(await page.innerText('#graph-list'),/local-0/);
});

test('task evidence stays at HEAD and preserves native distinctions',async t=>{
  const page=await view(t,{head,rows:[row],tasks:[
    {id:'CAS-1',status:'paused',dependencies:['CAS-2'],source:'backlog.json',evidence:true},
    {id:'CAS-2',status:'completed',dependencies:null,source:'backlog.json',evidence:false},
    {id:'CAS-3',status:'accepted',dependencies:[],source:'backlog.json',evidence:false}
  ],evidence:{source:'Repository backlog',active:0,blocked:0,total:3}});
  await page.press('#graph-tasks summary','Enter');
  const text=await page.innerText('#graph-tasks');
  assert.match(text,/CAS-1.*paused.*CAS-2.*Evidence recorded/s);
  assert.match(text,/CAS-2.*completed.*unknown.*CAS-3.*accepted/s);
  assert.ok(text.includes(head));
});

test('history entry focuses the keyboard picker',async t=>{
  const page=await view(t,{head,rows:[row]},{count:2,width:1280});
  await page.press('#history-link','Enter');
  assert.ok(await page.locator('#graph-repo').evaluate(n=>n===document.activeElement));
});

test('working changes retain zero and unknown counts separately',async t=>{
  const page=await view(t,{head,rows:[row]},{prepare:r=>Object.assign(r,{
    collected_at:'2026-11-09T18:00:00Z',source_status:{worktrees:'ok'},
    worktrees:[{path:r.path,status:'ok',dirty:true,staged:0,unstaged:2,untracked:null}]
  })});
  await page.locator('.graph-row').waitFor();
  assert.match(await page.innerText('#graph-status'),/0 staged.*2 unstaged.*unknown untracked.*observed Nov/i);
});

test('independent coverage for concurrent local work',async t=>{
  const page=await view(t,{head,rows:[row]},{count:2,prepare:(a,all)=>{
    Object.assign(a,{worktrees:[{dirty:true,status:'ok',path:a.path}],source_status:{worktrees:'ok'}});
    Object.assign(all[1],{status:'partial',worktrees:[],source_status:{worktrees:'pending'}});
  }});
  await page.press('#graph-projects summary','Enter');
  const text=await page.innerText('#graph-projects');
  assert.match(text,/1 changed of 1 observed/);
  assert.match(text,/Work unknown.*worktrees pending/);
  assert.doesNotMatch(text,/0 changed/);
});

test('filters combine and keyboard cycles matching commits',async t=>{
  const second={...row,oid:'b'.repeat(40),subject:'Other',refs:['tags/v2']};
  const page=await view(t,{head,rows:[row,second,{...row,subject:'Merge',oid:'c'.repeat(40),parents:[head,second.oid]}]});
  const search=page.locator('#graph-search'),detail=page.locator('#graph-detail');
  await search.fill('author:fixture');
  await search.press('Enter');
  assert.match(await detail.innerText(),/Other/);
  for(const [query,expected] of [['is:merge',/Merge/],['is:tag ref:v2 hash:bbbb',/Other/],['is:merge is:tag',/No matching/]]){
    await search.fill(query);
    assert.match(await detail.innerText(),expected);
  }
});

test('distribution separates exact history from merges and unknown changes',async t=>{
  const other='b'.repeat(40);
  const page=await view(t,{head,rows:[row,{...row,oid:other},{...row,oid:'c'.repeat(40),parents:[head,other]}]},
    {prepare:r=>{r.history.events=[{sha:head,added:3,deleted:2,binary_changes:1,epoch:row.time}];}});
  for(const [i,expected] of [/3 added.*2 deleted.*1 binary/,/Line changes unknown/,/Merge · line changes not counted/].entries()){
    await page.locator('.graph-row').nth(i).click();
    assert.match(await page.innerText('#graph-detail'),expected);
  }
});

test('dense history retains high DPI lanes and a keyboard path beyond the bound',async t=>{
  const oid=i=>i.toString(16).padStart(40,'0');
  const rows=Array.from({length:200},(_,i)=>({...row,oid:oid(i+1),parents:[oid(i+2)],subject:'Revision '+(i+1)}));
  const page=await view(t,{head:oid(1),rows,limited:true});
  await page.locator('.graph-row').last().waitFor();
  assert.equal(await page.locator('.graph-row').count(),200);
  assert.match(await page.innerText('#graph-status'),/limited to 200/);
  assert.equal(await page.locator('#graph-lines').evaluate(n=>n.height),14800);
  await page.fill('#graph-search',oid(200));
  await page.press('#graph-search','Enter');
  assert.ok((await page.innerText('#graph-detail')).includes(oid(201)));
  assert.ok(await page.locator('#graph-scroll').evaluate(n=>n.scrollTop>0));
});

test('revision links reject matching prefixes and ignore unverified actor and release fields',async t=>{
  const other=head.slice(0,39)+'b';
  const page=await view(t,{head,rows:[row,{...row,oid:other}],
    tasks:[{id:'TASK-1',status:'paused',dependencies:null,source:'backlog.json',evidence:true}],
    evidence:{source:'Repository backlog',active:0,blocked:0,total:1},
    agent:{repository:'foreign',revision:head,name:'Fake Actor'},checks:[{revision:other,status:'approved'}]});
  await page.locator('.graph-row').first().click();
  const detail=page.locator('#graph-detail');
  await detail.locator('button').press('Enter');
  assert.ok(await page.locator('#graph-tasks').evaluate(n=>n.open));
  await page.locator('.graph-row').last().click();
  assert.equal(await detail.locator('button').count(),0);
  assert.match(await detail.innerText(),/different revision.*Agent activity unavailable.*Release checks unavailable/s);
  assert.doesNotMatch(await detail.innerText(),/Fake Actor|approved/);
});

test('preview jump leads to the local history picker',async t=>{
  const page=await view(t,{head,rows:[row]},{preview:true});
  await page.locator('.graph-row').waitFor();
  assert.ok(await page.locator('#graph-repo').evaluate(n=>n===document.activeElement));
});
