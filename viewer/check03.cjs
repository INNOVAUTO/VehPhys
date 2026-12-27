const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const assert=require('node:assert/strict');
const runs=require('../reports/stage03.json').runs;
(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true,timeout:120000});
 try{
  for (const width of [1280,390,320]){
   const page=await browser.newPage({viewport:{width,height:860}});
   const errors=[];
   page.on('pageerror',e=>errors.push(e.message));
   await page.goto(pathToFileURL(path.resolve('stage03.html')).href);
   for(let i=0;i<3;i++){
    await page.selectOption('select',{index:i});
    assert.equal(await page.locator('polyline').count(),16);
    const lines=await page.locator('polyline').evaluateAll(all=>all.map(p=>p.getAttribute('points')));
    assert(lines.every(s=>s.trim().split(' ').length===120&&!/NaN|Infinity/.test(s)));
    for(const key of ['Home','End']){
     await page.locator('#slider').press(key);
     const row=runs[i].rows[key==='Home'?0:119];
     assert((await page.locator('output').innerText()).includes(row[1].toFixed(1)+' N'));
    }
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   }
   assert.deepEqual(errors,[]);
   await page.close();
  }
  console.log('OK 1280 390 320 x 3 time steps, 16 series x 120 samples');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
