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
  const html=fs.readFileSync('dashboard.html','utf8').replace('__GIT_DASHBOARD_DATA__',JSON.stringify(data).replaceAll('<','\\u003c'));
  await page.route('**/*',route=>{
    const path=new URL(route.request().url()).pathname;
    if(path==='/')return route.fulfill({contentType:'text/html',body:html});
    if(path==='/api/history-graph')return typeof result==='function'?result(route):route.fulfill({json:result});
    if(path==='/api/snapshot')return route.fulfill({json:data});
    return route.abort();
  });
  await page.goto('http://127.0.0.1:18765/');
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
