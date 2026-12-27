const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('node:fs');
const source=require('../reports/replay11.json');
(async()=>{
 const b=await chromium.launch({channel:'msedge',headless:true,timeout:120000});
 try{
 for(const width of [1280,390,320]){
 const p=await b.newPage({viewport:{width,height:850}}),err=[];
 p.on('pageerror',e=>err.push(e.message));
 await p.goto(require('node:url').pathToFileURL(require('node:path').resolve('lab.html')).href);
 assert.deepEqual(err,[]);
 assert.equal(await p.locator('#model option').count(),Object.keys(require('../reports/cards.json')).length);
 assert.deepEqual(await p.evaluate(()=>D.replay11),source);
 for(let i=0;i<6;i++){
 await p.locator('#tabs button').nth(i).click();
 for(let j=0;j<await p.locator('#mode option').count();j++){
 await p.selectOption('#mode',{index:j});
 if(!i)await p.evaluate(()=>{document.getElementById('time').value=137;document.getElementById('time').dispatchEvent(new Event('input'))});
 if(!i)assert((await p.locator('#value').innerText()).includes(source[137].x[3].toFixed(3)));
 assert(!/NaN|undefined/.test(await p.locator('body').innerText()));
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'overflow '+width+' '+i);
 }
 }
 await p.locator('#tabs button').first().click();
 const promise=p.waitForEvent('download');
 await p.click('#save');const dl=await promise;
 assert.deepEqual(JSON.parse(fs.readFileSync(await dl.path(),'utf8')),JSON.parse(JSON.stringify(source)));
 assert.deepEqual(err,[]);console.log(width,'all panels and replay export passed');await p.close();
 }
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
