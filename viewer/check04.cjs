const {chromium}=require("playwright");
const {pathToFileURL}=require("node:url");
const path=require("node:path");
const assert=require("node:assert/strict");
(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true,timeout:120000});
 try{
  for(const width of [1280,390,320]){
   const p=await browser.newPage({viewport:{width,height:920}});
   const errors=[];
   p.on("pageerror",e=>errors.push(e.message));
   await p.goto(pathToFileURL(path.resolve("stage04.html")).href);
   for(const k of ["chain","port","mine","farm","rocker"]){
    await p.selectOption("#model",k);
    assert.equal(await p.locator("polygon").count(),k==="chain"?246:82);
    for(const key of ["Home","End"]){
     await p.locator("#frame").press(key);
     assert((await p.innerText("#position")).startsWith(key==="Home"?"0.0":"8.0"));
     await p.locator("#load").press(key);
     assert((await p.innerText("#ratio")).includes(key==="Home"?"47.20%":"33.30%"));
     assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
    }
   }
   assert.deepEqual(errors,[]);
   await p.close();
  }
  console.log("Stage 04: 3 widths, 5 layouts, 2 endpoints and load splits passed.");
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
