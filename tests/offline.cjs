const {chromium}=require(process.env.RUNTIME_NODE_MODULES ? process.env.RUNTIME_NODE_MODULES+'/playwright' : 'playwright');
const assert=require('node:assert/strict'),path=require('node:path'),{pathToFileURL}=require('node:url');
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true,args:['--disable-background-networking']});
 try{
 const p=await b.newPage({viewport:{width:1366,height:768},offline:true});const errors=[];p.setDefaultTimeout(9000);
 p.on('pageerror',e=>errors.push(e.message));
 const go=async name=>p.goto(pathToFileURL(path.resolve(process.argv[2],'CS440_'+name+'.html')).href);
 const key=k=>p.keyboard.press(k);
 await go('Stage');await p.click('#normal');
 for(let n=1;n<=12;n++){
  await p.waitForFunction(n=>document.querySelector('#slide').alt==='CS440 '+n+' / 12'&&document.querySelector('#slide').naturalWidth>0,n);
  if([1,2,3,4,6,9,10,11].includes(n)){
    await p.waitForFunction(()=>document.querySelector('#loop').naturalWidth>0);
    let x=await p.locator('#loop').screenshot(); await p.waitForTimeout(360);
    let y=await p.locator('#loop').screenshot();assert(!x.equals(y),'static '+n)
  }
  if([2,7].includes(n)){
    await key('Space');await p.waitForFunction(()=>document.querySelector('#movie').currentTime>.12);
    const dur=await p.locator('video').evaluate(v=>v.duration);assert.equal(Math.round(dur),22);
    await key('s');await key('Space');assert(await p.locator('video').evaluate(v=>v.paused&&v.playbackRate===.5));
    const old=await p.locator('video').evaluate(v=>v.currentTime);await key('.');assert(await p.locator('video').evaluate(v=>v.currentTime)>old);
    await p.locator('video').evaluate(v=>{v.currentTime=v.duration-.20});await key('Space');await p.waitForSelector('video',{state:'hidden'});
    console.log('video',n,dur,'paused, step, half-speed, return');
  }
  await key('Space');
 }
 await p.goto(pathToFileURL(path.resolve(process.argv[2],'archive/CS440_Prompter.html')).href);await p.click('#go');await p.waitForFunction(()=>document.querySelector('#audio').currentTime>.1);
 await p.selectOption('#jump','5');assert((await p.textContent('#who')).includes('Luo'));
 await p.click('#recall');assert(!await p.isVisible('#now'));await p.click('#q');assert.equal(await p.locator('details').count(),6);
 console.log('prompter',await p.locator('audio').evaluate(a=>[a.currentTime,a.duration]));
 await go('Field');
 const results=await p.evaluate(()=>{
   const obs=id=>valid({version,id,type:'observe',data:Object.fromEntries(keys.map(k=>[k,dataset.obs[k].map(()=>[0,1])]))});
   const ballot=(id,swap)=>valid({version,id,type:'blind',data:groups.map(key=>({key,swap,choice:[swap,1-swap]}))});
   let dup=false;try{summarize([obs('aa'),obs('aa')])}catch(e){dup=true}
   return [summarize([obs('aa'),obs('bb')]).split('\n').at(-2),summarize([ballot('xx',0),ballot('yy',1)]).split('\n').slice(0,2),dup,budgets.reduce((a,b)=>a+b),budgets.slice(0,5).reduce((a,b)=>a+b)]
 });
 console.log('synthetic checks only',results);assert(results[0].includes('170 / 170')&&results[0].includes('1.000'));assert(results[1][1].includes('2 / 0 / 0 / 0')&&results[1][1].includes('0 / 2 / 0 / 0'));assert(results[2]&&results[3]===567&&results[4]===230);
 assert.deepEqual(errors,[]);console.log('PASS offline controls')
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
