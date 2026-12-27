const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const assert=require('node:assert/strict');
const data=require('../reports/fidelity06.json');
(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true,timeout:120000});
 try{
  for(const width of [1280,390,320]){
   const p=await browser.newPage({viewport:{width,height:820}});
   const errors=[];
   p.on('pageerror',e=>errors.push(e.message));
   await p.goto(pathToFileURL(path.resolve('stage06.html')).href);
   for(let i=0;i<9;i++){
    await p.selectOption('#speed',{index:Math.floor(i/3)});
    await p.selectOption('#steer',{index:i%3});
    for(let diff of [false,true]){
     await p.setChecked('#diff',diff);
     assert.equal(await p.locator('svg:not(#comparison) polyline').count(),5);
     assert.equal(await p.locator('tbody td').nth(1).innerText(),data.models.K02.r[i][99].toFixed(5));
     assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
     assert(!/NaN|Infinity/.test(await p.locator('svg').first().innerHTML()));
    }
   }
   for(let i=0;i<3;i++){
    await p.selectOption('#experiment',{index:i});
    assert.equal(await p.locator('#comparison polyline').count(),[6,4,3][i]);
    assert(!/NaN|Infinity/.test(await p.locator('#comparison').innerHTML()));
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   }
   assert.deepEqual(errors,[]);
   await p.close();
  }
  console.log('Stage 06: 3 widths, 9 conditions, 2 modes, 3 independent panels passed.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
