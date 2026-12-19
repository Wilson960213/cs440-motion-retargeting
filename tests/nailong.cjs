// Run after python scripts/nailong.py. This smoke test requires Playwright and WebGL 2.
const { chromium } = require(process.env.RUNTIME_NODE_MODULES ? process.env.RUNTIME_NODE_MODULES+'/playwright' : 'playwright');
const path=require('node:path'), {pathToFileURL}=require('node:url'), assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH,
  args:['--disable-background-networking','--enable-unsafe-swiftshader']});
 try {
 const url=process.argv[2]||pathToFileURL(path.resolve('dist/Nailong_Motion_Lab.html')).href;
 const p=await browser.newPage({viewport:{width:1440,height:900},offline:url.startsWith('file:')});
 const errors=[];
 p.on('pageerror',e=>{console.error(e.message.slice(0,200));errors.push(e.message.slice(0,150))});
 p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith('http://127.0.0.1:'))errors.push('external request')});
 p.on('console',m=>{if(m.type()==='error'){console.log(m.text().slice(0,280));errors.push(m.text().slice(0,90))}});
 await p.goto(url); p.setDefaultTimeout(12000);
 await p.waitForSelector('#loading',{state:'hidden'});
 await p.waitForFunction(()=>Number(document.querySelector('#seek').value)>0);
 const click=id=>p.locator('#'+id).click();
 const shot=async name=>{await p.waitForTimeout(180);await p.screenshot({path:'dist/'+name+'.png'})};
 const seek=async frac=>p.locator('#seek').evaluate((el,f)=>{el.value=f*Number(el.max);el.dispatchEvent(new Event('input'))},frac);
 await seek(.15);await shot('cover');
 assert.equal(await p.locator('[data-clip]').count(),10);
 const clips=await p.locator('[data-clip]').evaluateAll(a=>a.map(b=>b.dataset.clip));
 for (const [i,n] of clips.entries()){
  await p.locator('[data-clip="'+n+'"]').click();await seek(.35);
  assert.equal(await p.locator('#shown').innerText(),'0.0 mm');
  console.log(n,await p.locator('#frame').innerText(),await p.locator('#raw').innerText());
  if(process.env.SNAPSHOTS)await shot('motion'+i);
  await click('ground');assert.equal(await p.locator('#shown').innerText(),await p.locator('#raw').innerText());
  await click('ground');
 }
 await p.locator('[data-clip=walk]').click();await seek(.26);
 for(const id of ['legs','arms','head']){await p.locator('#'+id).press('End');assert.ok(Number(await p.locator('#'+id).inputValue())>1)}
 const at=await p.locator('#seek').inputValue();
 assert.equal(await p.locator('#play').getAttribute('aria-label'),'Play');
 assert.equal(await p.locator('#avoid').getAttribute('aria-checked'),'true');
 await shot('max');
 const adjusted=await p.locator('#canvas').screenshot();
 await click('original');await shot('original');
 assert.equal(await p.locator('#legs').inputValue(),'1');
 assert.ok(!adjusted.equals(await p.locator('#canvas').screenshot()));
 await click('edited');
 assert.equal(await p.locator('#legs').inputValue(),'1.65');
 assert.equal(await p.locator('#arms').inputValue(),'1.45');
 assert.equal(await p.locator('#head').inputValue(),'1.2');
 assert.equal(await p.locator('#seek').inputValue(),at);
 assert.ok(adjusted.equals(await p.locator('#canvas').screenshot()),'comparison did not restore the adjusted frame');
 await p.keyboard.press('c');assert.equal(await p.locator('#avoid').getAttribute('aria-checked'),'false');
 await shot('raw');
 assert.ok(!adjusted.equals(await p.locator('#canvas').screenshot()));
 await p.keyboard.press('c');assert.equal(await p.locator('#avoid').getAttribute('aria-checked'),'true');
 await click('rig');await click('language');await shot('bones');await click('rig');
 await click('reset');assert.equal(await p.locator('#legs').inputValue(),'1');
 await click('next');const x=Number(await p.locator('#seek').inputValue());await click('prev');
 assert.ok(Number(await p.locator('#seek').inputValue())<x);
 await p.mouse.move(428,438);await p.mouse.down();await p.mouse.move(535,416,{steps:5});await p.mouse.up();
 await click('resetView');await p.selectOption('#rate','.5');
 await p.setViewportSize({width:1366,height:768});await shot('laptop');
 await p.locator('[data-clip=idle]').click();
 const bar=await p.locator('#legs').boundingBox();
 await p.mouse.move(bar.x+bar.width*.35,bar.y+bar.height/2);await p.mouse.down();
 await p.mouse.move(bar.x+bar.width-1,bar.y+bar.height/2,{steps:4});await p.mouse.up();
 assert.equal(await p.locator('#play').getAttribute('aria-label'),'Play');
 assert.equal(await p.locator('#legs').inputValue(),'1.65');
 await p.keyboard.press('Space');await p.waitForFunction(()=>+document.querySelector('#seek').value>.2);
 await seek(.3);await click('reset');
 await p.setViewportSize({width:390,height:844});await p.evaluate(()=>scrollTo(0,0));await shot('phone');
 assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=390));assert.deepEqual(errors,[]);
 console.log('PASS',url.slice(0,12));
 }finally{await browser.close()}
})().catch(e=>{console.error(String(e).slice(0,400));process.exitCode=1});
