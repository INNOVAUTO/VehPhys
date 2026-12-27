const {chromium}=require('playwright'),assert=require('node:assert/strict');
const runs=require('../reports/field_runs.json').cases;
(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true,timeout:120000});
 try{
 for(const width of [1280,390,320]){
 const p=await browser.newPage({viewport:{width,height:840}}),errors=[];
 p.on('pageerror',e=>errors.push(e.message));
 await p.goto(require('node:url').pathToFileURL(require('node:path').resolve('audit.html')).href);
 assert.deepEqual(errors,[]);
 assert.equal(await p.locator('#catalog tbody tr').count(),68);
 assert.equal(await p.locator('#jac tbody tr').count(),23);
 for(let i=0;i<6;i++){
  await p.selectOption('#sample',{index:i});
  assert.equal(await p.locator('#soilplot polyline').count(),2);
  assert(!/NaN|Infinity/.test(await p.locator('#soilplot').innerHTML()));
  assert.match(await p.locator('#soilstat').innerText(),/kPa/);
 }
 await p.selectOption('#level','Step');assert.equal(await p.locator('#catalog tbody tr').count(),34);
 await p.selectOption('#view',{index:1});assert.equal(await p.locator('#catalog tbody tr').count(),31);
 await p.fill('#search','ice');assert(await p.locator('#catalog tbody tr').count()>=2);
 for(const [k,v] of Object.entries(runs)){
 await p.selectOption('#run',k);
 const points=await p.evaluate(()=>{const f=document.querySelector('#feature');for(let i=0;i<f.options.length;i++){f.selectedIndex=i;f.onchange();if(/NaN|Infinity/.test(document.querySelector('svg').innerHTML))throw Error('invalid points')} f.value='x';f.onchange();return traces});
 assert(points.some(line=>JSON.stringify(line)===JSON.stringify(v.trace.map(a=>a.state[0]))));
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),k+' overflow '+width);
 }
 await p.selectOption('#run','moon_rock');
 await p.locator('#cursor').fill('60');
 assert.match(await p.locator('#readout').innerText(),/rejected/);
 assert.deepEqual(errors,[]);
 console.log(width,'16 runs, 68 entries, 31 scenarios, 6 soil curves, failed interval and horizontal layout passed');
 await p.close();
 }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
