$('controls').innerHTML=options('cohort','Credit history',['All files','Limited history','Established'])+
options('profile','Application',[])+options('order','Show',['Highest risk first','Lowest risk first']);
const labels=['Debt ratio','Cash buffer','Income variability','Loan to income','History length','Late payments','Credit use','Inquiries','Limited history'];
function update(reset=true){
 const group=$('cohort').value,stats=m[group];
 const data=rows.filter(a=>group==='All files'||a.thin_file===(group==='Limited history'?1:0))
   .sort((a,b)=>(a.pd_12m-b.pd_12m)*($('order').value.startsWith('Highest')?-1:1));
 if(reset)$('profile').innerHTML=data.map(a=>`<option>${a.application}</option>`).join('');
 const s=data.find(a=>a.application===+$('profile').value)||data[0];
 cards([['Repayment proxy',pct(s.repayment_proxy),'No default in 12 months'],['Default probability',pct(s.pd_12m),'Application '+s.application],
  ['Cohort ROC AUC',stats.auc.toFixed(3),n(stats.n)+' test records'],['Cohort Brier score',stats.brier.toFixed(3),'Lower indicates better fit']]);
 const bins=Array.from({length:10},(_,i)=>data.slice(Math.floor(data.length*i/10),Math.floor(data.length*(i+1)/10))).sort((a,b)=>a[0].pd_12m-b[0].pd_12m);
 $('primary').innerHTML=heading('Calibration by risk decile','Groups run from lowest to highest predicted risk.')+plot(bins.map((_,i)=>'D'+(i+1)),[
  ['Mean prediction',bins.map(a=>sum(a,'pd_12m')/a.length)],['Observed defaults',bins.map(a=>sum(a,'actual')/a.length)]],v=>pct(v,0))+
 note(`This cohort averaged ${pct(stats.mean_prediction)} predicted risk and ${pct(stats.default_rate)} observed defaults. This simulation is for model evaluation only.`);
 $('secondary').innerHTML=heading('Application '+s.application,'TreeSHAP contributions to default log-odds. Negative values reduce the score.')+
 bars(d.fields.map((k,i)=>[labels[i],s['shap_'+k]]).sort((a,b)=>Math.abs(b[1])-Math.abs(a[1])).slice(0,6),v=>(v>0?'+':'')+v.toFixed(2))+
 chips([s.history_months+' months on file',s.late_rate===null?'Payment rate unavailable':pct(s.late_rate)+' late','Baseline '+s.shap_baseline.toFixed(2)]);
 table('Validation cohort','Unavailable payment histories stay blank in the model. Select an application above for its explanation.',
 ['Application','History','Debt ratio','Late rate','Credit use','Default risk','Observed outcome'],
 data.map(a=>[a.application,a.history_months+' mo',pct(a.debt_ratio),pct(a.late_rate),pct(a.utilization),pct(a.pd_12m),a.actual?'Default':'No default']));
}
$('cohort').onchange=$('order').onchange=()=>update();
$('profile').onchange=()=>update(false);update();
