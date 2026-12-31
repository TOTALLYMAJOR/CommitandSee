/* Preview-only composition. No collector, Git writes, or remote services. */
const previewBaseline = structuredClone(data);
const previewWork = $('work-heading').closest('section');
previewWork.id = 'preview-work';
const previewSummary = document.createElement('section');
previewSummary.className = 'preview-summary';
previewSummary.setAttribute('aria-label', 'Attention and observation coverage');
previewSummary.innerHTML = '<div><h2 id="preview-count" aria-live="polite"></h2><p id="preview-status"></p></div><button id="preview-coverage-button" type="button"></button>';
document.querySelector('.scope-note').after(previewSummary, previewWork);
$('work-heading').textContent = 'Attention queue';
previewWork.querySelector('.panel-sub').textContent = 'Inspect current changes, then decide what needs your attention.';
const previewAnalytics = document.createElement('details');
previewAnalytics.className = 'preview-analytics';
previewAnalytics.id = 'preview-analytics';
previewAnalytics.innerHTML = '<summary>Analytics <span>Commit activity, line changes, and repository history</span></summary>';
previewWork.after(previewAnalytics);
const previewChartControls = document.querySelector('.chart-controls');
previewChartControls.prepend($('range-select').closest('.field'));
previewChartControls.append($('export-button'));
for (const node of [$('metrics'), previewChartControls, document.querySelector('.charts'), $('selection-panel'), $('repos-heading').closest('section'), $('local-insights-panel')]) previewAnalytics.append(node);
const previewCoverage = $('coverage-details');
previewCoverage.id = 'preview-coverage';
previewAnalytics.before(previewCoverage);
$('preview-coverage-button').onclick = () => { previewCoverage.open = true; previewCoverage.scrollIntoView({behavior:'instant', block:'start'}); previewCoverage.querySelector('summary').focus(); };
document.querySelector('.subtitle').textContent = 'A clear view of the work that needs you.';
const previewLabel = document.createElement('label');
previewLabel.htmlFor = 'preview-scenario';
previewLabel.textContent = 'Try a sample state';
const previewScenario = document.createElement('select');
previewScenario.id = 'preview-scenario';
for(const [value,label] of [['mixed','Changes + coverage gap'],['clean','Observed clean'],['unknown','Unavailable observations']]) previewScenario.add(new Option(label,value));
$('demo-banner').append(previewLabel,previewScenario);
$('demo-banner').querySelector('strong').textContent = 'Design preview';
$('demo-banner').querySelector('span').textContent = 'Synthetic data · no live repository connection';
$('refresh-button').hidden = true;
const previewOriginalRender = render;
render = function() {
  previewOriginalRender();
  const repos=selected();
  const dirty=repos.flatMap(r=>asArray(r.worktrees)).filter(w=>w.dirty===true).length;
  const gaps=repos.filter(r=>sourceState(r,'worktrees')!=='ok'||asArray(r.worktrees).some(w=>w.status!=='ok'||typeof w.dirty!=='boolean')).length;
  $('preview-count').textContent = dirty ? dirty+' worktree'+(dirty===1?'':'s')+' need'+(dirty===1?'s':'')+' review' : gaps ? 'Local work is not fully observed' : repos.length ? 'Observed worktrees are clean' : 'No repositories selected';
  $('preview-status').textContent = gaps ? 'Captured changes are shown below. Missing observations may contain more work.' : 'Latest sample snapshot. Observation age does not establish inactivity.';
  $('preview-coverage-button').textContent = gaps ? gaps+' source'+(gaps===1?'':'s')+' need'+(gaps===1?'s':'')+' attention · View coverage' : 'View observation coverage';
};
function previewApplyScenario(){
  data=structuredClone(previewBaseline);
  if(previewScenario.value==='clean') for(const r of data.repositories) for(const w of asArray(r.worktrees)){w.dirty=false;w.staged=0;w.unstaged=0;w.untracked=0;w.conflicts=0;w.files=[];w.loc={net:{added:0,deleted:0}};}
  if(previewScenario.value==='mixed'){
    const r=data.repositories.at(-1);r.status='partial';r.worktrees=[];r.source_status.worktrees='error';r.errors=['Sample local checkout unavailable. Check that its folder is accessible, then retry collection in the live app.'];
  }
  if(previewScenario.value==='unknown') for(const r of data.repositories){r.status='partial';r.worktrees=[];r.source_status.worktrees='error';r.errors=['Sample observation unavailable. Check the local checkout path and retry collection in the live app.'];}
  filters();render();
}
previewScenario.onchange=previewApplyScenario;
// Clearly labeled synthetic diffs make the existing disclosure reviewable offline.
loadFileDiff=async function(detail,body){
 const host=detail.querySelector('.diff-host');
 host.replaceChildren(el('p','change-empty','Illustrative diff only — not repository content.'));
 const sample=el('div');host.append(sample);
 showDiffResult(sample,{additions:2,deletions:1,diff:'--- a/'+body.path+'\n+++ b/'+body.path+'\n@@ -1 +1,2 @@\n-previous sample value\n+updated sample value\n+another sample line'});
};
previewApplyScenario();
