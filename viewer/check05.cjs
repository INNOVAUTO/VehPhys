const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true,timeout:120000});
 try{
  for(const width of [1280,390,320]){
   const p=await browser.newPage({viewport:{width,height:860}});
   const errors=[];
   p.on('pageerror',e=>errors.push(e.message));
   await p.goto(pathToFileURL(path.resolve('stage05.html')).href);
   assert.equal(await p.locator('polyline').count(),3);
   const frames=[];
   for(let i=0;i<7;i++){
    await p.selectOption('#case',{index:i});
    await p.locator('#slice').press('Home');
    frames.push(await p.locator('canvas').evaluate(c=>c.toDataURL()));
    await p.locator('#slice').press('End');
    assert.match(await p.innerText('#stats'),/10\.0 m/);
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   }
   assert.equal(frames[0],frames[1]);
   assert.equal(frames[0],frames[3]);
   assert.notEqual(frames[0],frames[2]);
   assert.deepEqual(errors,[]);
   await p.close();
  }
  console.log('Stage 05: 3 widths, 7 layers, branch and restore checks passed.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
