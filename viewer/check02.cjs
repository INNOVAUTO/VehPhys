const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true,timeout:120000});
 try{
  for (const width of [1280,390,320]){
   const page=await browser.newPage({viewport:{width,height:860}});
   const errors=[];
   page.on('pageerror',e=>errors.push(e.message));
   await page.goto(pathToFileURL(path.resolve('stage02.html')).href);
   assert.equal(await page.locator('polyline').count(),5);
   assert.equal(await page.locator('circle').count(),5);
   const input=page.locator('#slider');
   for(const key of ['Home','End']){
    await input.press(key);
    assert.match(await page.locator('#info').innerText(),key==='Home'?/^0\.00/:/^4\.00/);
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   }
   assert.deepEqual(errors,[]);
   await page.close();
  }
  console.log('Stage 02 UI passed 1280 390 320');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
