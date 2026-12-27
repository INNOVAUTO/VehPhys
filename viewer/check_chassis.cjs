const {chromium}=require('playwright'),assert=require('node:assert/strict'),path=require('node:path');
(async()=>{
const b=await chromium.launch({channel:'msedge',headless:true,timeout:120000});
try{
 for(const width of [1280,390,320]){
 const p=await b.newPage({viewport:{width,height:900}}),errors=[];p.on('pageerror',e=>errors.push(e.message));
 await p.goto(require('node:url').pathToFileURL(path.resolve('index.html')).href);
 await p.click('a[href="chassis.html"]');
 assert.equal(await p.locator('#model option').count(),34);
 await p.evaluate(()=>{
 const show=(id,i)=>{let s=document.getElementById(id);s.selectedIndex=i;s.dispatchEvent(new Event(id==='trial'||id==='signal'?'input':'change'))};
 const check=()=>{if(document.documentElement.scrollWidth>innerWidth+1||/NaN|undefined|Infinity/.test(document.body.innerText+document.getElementById('plot').innerHTML))throw Error('invalid display at '+innerWidth)};
 for(let i=0;i<5;i++){show('trial',i);for(let j=0;j<6;j++){show('signal',j);check()}}
 for(let i=0;i<34;i++){show('model',i);check()}
 });
 await p.selectOption('#model','A05');await p.selectOption('#fleet','port');assert.match(await p.innerText('#size'),/18 states/);
 await p.selectOption('#trial','2');await p.selectOption('#signal','loads');
 await p.locator('#cursor').press('Home');await p.click('#play');await p.waitForFunction(()=>Number(document.querySelector('#cursor').value)>1);await p.click('#play');await p.locator('#cursor').press('End');
 assert.match(await p.innerText('#clock'),/0.400/);
 assert.deepEqual(errors,[]);console.log(width,'passed 34 layouts, 5 maneuvers, 6 signals and playback');await p.close()
 }
}finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
