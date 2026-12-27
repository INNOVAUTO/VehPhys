const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const {pathToFileURL} = require("node:url");
const path = require("node:path");
(async()=>{
 const browser=await chromium.launch({channel:"msedge",headless:true,timeout:14000});
 try {
  const errors=[];
  for (const width of [1280,390,320]){
   const page=await browser.newPage({viewport:{width,height:930},colorScheme:width===390?"dark":"light"});
   page.on("pageerror",e=>errors.push(e.message));
   page.setDefaultTimeout(4000);
   await page.goto(pathToFileURL(path.resolve("explorer.html")).href);
   assert.deepEqual(errors,[]);
   const fits=async()=>{assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),width+" overflow")};
   await fits();
   assert.equal(await page.locator("polyline").count(),4);
   const txt=await page.locator("#legend").innerText();
   await page.selectOption("#speed","5");
   assert.notEqual(txt,await page.locator("#legend").innerText());
   await page.click("button[data-view=models]");
   await page.fill("#search","W02");
   assert.equal(await page.locator("#items button").count(),1);
   assert.match(await page.innerText("#detail"),/wRR/);
   await fits();
   await page.click("button[data-view=scenes]");
   await page.selectOption("#family",{label:"Planetary surfaces"});
   await page.selectOption("#case","X01");
   assert.match(await page.innerText("#gaps"),/gravity/);
   await fits();
   await page.click("#demand button");
   assert.match(await page.innerText("#detail"),/V10/);
   await page.click("button[data-view=design]");
   await page.locator("#layers button").last().click();
   assert.match(await page.innerText("#layer"),/Verification and release/);
   await fits();
   await page.close();
  }
  assert.deepEqual(errors,[]);
  console.log("UI ok 1280 / 390 dark / 320");
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
