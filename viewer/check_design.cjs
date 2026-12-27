const {chromium}=require('playwright'),assert=require('node:assert/strict');
const file=name=>require('node:url').pathToFileURL(require('node:path').resolve(name+'.html')).href;
(async()=>{
 const b=await chromium.launch({channel:'msedge',headless:true,timeout:120000});
 try {
 const p=await b.newPage({viewport:{width:980,height:880}}),errors=[];
 p.on('pageerror',e=>errors.push(e.message));
 for(const name of ['lab','stage04','audit','explorer','stage02','stage03','stage05','stage06']){
   await p.goto(file(name));
   assert.deepEqual(errors,[]);
   const img=p.locator('.vpbrand img');
   assert(await img.evaluate(i=>i.complete && i.naturalWidth>0));
   if(name==='lab'){
    await p.locator('.vpbrand').screenshot({path:'reports/brand.png'});
    for(let i=0;i<2;i++){
     await p.selectOption('#mode',{index:i});
     await p.locator('#scene').screenshot({path:'reports/car'+i+'.png'});
    }
   }
   if(name==='stage04'){
     await p.selectOption('#model','mine');
     assert(await p.locator('#path rect').count()>10);
     await p.locator('#path').screenshot({path:'reports/haul.png'});
   }
   for(const width of [1280,390,320]){
    await p.setViewportSize({width,height:900});
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),name+' overflow '+width)
   }
   await p.setViewportSize({width:980,height:880});
   console.log(name,'passed')
 }
 assert.deepEqual(errors,[])
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
