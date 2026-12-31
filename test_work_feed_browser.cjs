// Real local server and disposable Git checkout; no provider calls or user data.
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const net=require('node:net');
const {spawn,execFileSync}=require('node:child_process');
const {test,before,after}=require('node:test');
const playwright=require(process.env.PLAYWRIGHT_MODULE||'playwright');
let root,repo,server,browser,origin,lastSnapshot,errors=[],serverOutput='';

async function until(check,timeout=30000){
  const end=Date.now()+timeout;
  while(Date.now()<end){const value=await check();if(value)return value;await new Promise(r=>setTimeout(r,150));}
  throw new Error('Timed out waiting for live fixture: '+serverOutput.slice(-1000)+' snapshot: '+JSON.stringify(lastSnapshot).slice(-2500));
}
async function snapshot(){try{const r=await fetch(origin+'/api/snapshot');lastSnapshot=r.ok?await r.json():{http:r.status};return lastSnapshot;}catch(e){lastSnapshot={error:e.message};return null;}}
before(async()=>{
  root=fs.mkdtempSync(path.join(os.tmpdir(),'commitandsee-feed-'));
  repo=path.join(root,'repository');fs.mkdirSync(repo);
  const configPath=path.join(root,'gitconfig');
  fs.writeFileSync(configPath,'[safe]\n\tdirectory = '+repo.replaceAll('\\','/')+'\n');
  const env={...process.env,GIT_CONFIG_GLOBAL:configPath,GIT_CONFIG_NOSYSTEM:'1',GIT_AUTHOR_NAME:'Fixture',GIT_COMMITTER_NAME:'Fixture',GIT_AUTHOR_EMAIL:'test@example.invalid',GIT_COMMITTER_EMAIL:'test@example.invalid'};
  const git=(...args)=>execFileSync('git',['-C',repo,...args],{env,stdio:'pipe'});
  git('init','-b','main');fs.writeFileSync(path.join(repo,'work.txt'),'baseline\n');git('add','.');git('commit','-m','fixture baseline');
  fs.writeFileSync(path.join(repo,'work.txt'),'baseline\nunfinished\n');
  const tasks=path.join(root,'tasks.json'),old=new Date(Date.now()-8*86400000).toISOString();
  fs.writeFileSync(tasks,JSON.stringify([{id:'T-1',title:'Fixture task',status:'doing',activity:old,updated:old,event:'native-event-1'}]));
  const config={repositories:[{name:'Disposable work feed',product:'Fixture',path:repo}],work_feed:{enabled:true,github:false,journal:null,thresholds:{worktree:1},task_sources:[{id:'fixture-tasks',path:tasks,repository:repo,
    history_complete_since:new Date(Date.now()-9*86400000).toISOString(),fields:{id:'id',title:'title',state:'status',updated_at:'updated',last_activity_at:'activity',event_id:'event'},states:{doing:'active'}}]}};
  const appConfig=path.join(root,'config.json');fs.writeFileSync(appConfig,JSON.stringify(config));
  const probe=net.createServer();await new Promise(r=>probe.listen(0,'127.0.0.1',r));const port=probe.address().port;await new Promise(r=>probe.close(r));origin='http://127.0.0.1:'+port;
  server=spawn(process.env.PYTHON||'python',['-B','git_dashboard.py','serve','--config',appConfig,'--state',path.join(root,'state.json'),'--interval','5','--port',String(port)],{cwd:__dirname,env,stdio:['ignore','pipe','pipe'],windowsHide:true});
  server.stdout.on('data',b=>serverOutput+=b.toString());server.stderr.on('data',b=>serverOutput+=b.toString());
  await until(async()=>{const s=await snapshot();return s?.work_feed?.report&&s;});
  const executablePath=process.env.BROWSER_EXECUTABLE||process.env.CHROMIUM_EXECUTABLE;
  browser=await playwright.chromium.launch({headless:true,...(executablePath?{executablePath}:{})});
});
after(async()=>{
  await browser?.close();
  if(server&&server.exitCode===null){server.kill();await new Promise(r=>server.once('exit',r));}
  if(root&&path.basename(root).startsWith('commitandsee-feed-')&&path.dirname(root)===os.tmpdir())fs.rmSync(root,{recursive:true,force:true});
});

test('live work feed preserves accounting, expands evidence, refreshes and fits mobile',async()=>{
  const context=await browser.newContext({viewport:{width:1440,height:1000},reducedMotion:'reduce'});
  const page=await context.newPage();page.on('pageerror',e=>errors.push(e.message));
  await page.goto(origin);await page.locator('#work-feed-title').waitFor();
  assert.equal(await page.locator('#feed-analytics').getAttribute('open'),null,'analytics starts collapsed');
  const first=await snapshot();assert.equal(first.work_feed.report.cumulative_totals.commit,1);
  assert.ok(first.work_feed.findings.some(f=>f.kind==='task'&&f.state==='active'),'configured native task is joined');
  assert.ok(first.work_feed.sources.some(s=>s.status==='unknown'),'missing provider remains unknown');
  await page.locator('#feed-findings summary').first().click();
  assert.match(await page.locator('#feed-findings details[open]').textContent(),/Native authority|Native.*state/);
  const openId=await page.locator('#feed-findings details[open]').getAttribute('data-finding');
  const repeated=await until(async()=>{const s=await snapshot();return s?.work_feed?.report.revision>first.work_feed.report.revision&&s;});
  assert.deepEqual(repeated.work_feed.report.cumulative_totals,first.work_feed.report.cumulative_totals,'polls do not add activity');
  await page.locator('#refresh-button').click();
  await until(async()=>await page.locator('#feed-summary').textContent().then(s=>s.includes('revision '+repeated.work_feed.report.revision)));
  assert.equal(await page.locator('#feed-findings details[open]').getAttribute('data-finding'),openId);
  fs.writeFileSync(path.join(repo,'work.txt'),'baseline\nunfinished\nnew work\n');
  const changed=await until(async()=>{const s=await snapshot();return s?.work_feed?.report.cumulative_totals.worktree_change===1&&s;});
  assert.equal(changed.work_feed.report.cumulative_totals.commit,1);
  const netLoc=changed.work_feed.loc.find(r=>r.measure==='net');assert.equal(netLoc.values.added,2);
  const download=page.waitForEvent('download');await page.locator('#feed-export').click();const audit=await download;
  assert.equal(audit.suggestedFilename(),'commitandsee-work-audit.txt');
  await page.locator('#feed-sources > summary').click();assert.match(await page.locator('#feed-source-list').textContent(),/unknown/);
  const output=path.join(__dirname,'output','playwright');fs.mkdirSync(output,{recursive:true});
  await page.screenshot({path:path.join(output,'work-feed-desktop.png')});
  await page.setViewportSize({width:390,height:844});
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'no mobile overflow');
  await page.locator('#work-feed-title').scrollIntoViewIfNeeded();
  await page.screenshot({path:path.join(output,'work-feed-mobile.png')});
  await page.locator('#feed-loc > summary').focus();await page.keyboard.press('Enter');
  assert.equal(await page.locator('#feed-loc').getAttribute('open'),'','keyboard opens baselines');
  assert.deepEqual(errors,[],'no page errors');await context.close();
});
