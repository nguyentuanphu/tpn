import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import type {Browser} from 'playwright';
import {open,clear,noWelcome} from './harness.mts';
// (11 Dec 2026 release review, CLAUDE.md "One screen, big clear text") while a child chooses which horse to move (the
// classic game, every horse still in the stable, so four "Out of the stable" moves; and the gentle board), on a phone, a
// tablet upright and sideways and a computer, in Vietnamese and English: every move button and fold is wholly on the
// screen with no scrolling, the owl in the bottom corner covers none of them, every horse stays inside the board's frame
// and no stable box lies over a square of the track
const LAYOUT_SIZES=[['phone',375,812,true],['tablet-upright',768,1024,true],['tablet-sideways',1024,768,true],['computer',1440,900,false]]as const;
export async function horseLayoutCheck(browser:Browser){
 const rows:string[]=[],bad:string[]=[];await fs.mkdir('out/horse-layout',{recursive:true});
 for(const[device,w,h,touch]of LAYOUT_SIZES){
  const P=await open(browser,{w,h,touch,lang:'vi',settings:{voice:false,sound:false,autoPack:false,online:false,countPlayers:false}});
  try{await clear(P.page);await noWelcome(P.page);
   for(const lang of['vi','en'])for(const little of[false,true]){
    if(await P.page.locator('.gl .gl-x').count()){await P.page.locator('.gl .gl-x').click();await P.page.locator('.gl').waitFor({state:'detached'});}
    await P.page.evaluate(async({lang,little})=>{const G=window.__sv as any,S=await import(String('/js/state.js'));S.settings.lang=lang;const p=G.heroes[0].profile,d=little?'easy':'medium';p.age=little?'little':'big';p.difficulty=d;p.gameDiff={...p.gameDiff,cacuangua:d};void G.playGame(0,'cacuangua','replay');},{lang,little});
    await P.page.locator('.horse-race[data-mode]').waitFor();
    // play the child's turns (the helper plays its own) until the child is choosing: in the classic game, with all four
    // horses still in the stable (the most moves a child is ever shown)
    let ready=false;
    for(let n=0;n<400&&!ready;n++){
     await P.page.waitForTimeout(100);
     const s=await P.page.evaluate(()=>{const r=document.querySelector('.horse-race') as HTMLElement;return {phase:r.dataset.phase,turn:r.dataset.turn,mode:r.dataset.mode,busy:r.classList.contains('rolling')||!!r.querySelector('.sv-press,.sv-spring'),moves:r.querySelectorAll('.horse-moves button:not([disabled]):not(.horse-move-spare)').length};});
     if(s.busy||s.turn!=='0')continue;
     if(s.phase==='choose'&&(s.mode==='beginner'||s.moves===4)){ready=true;break;}
     if(s.phase==='choose')await P.page.locator('.horse-moves button:not([disabled])').first().click();
     else{const roll=P.page.locator('[data-horse-roll]:not([disabled])');if(await roll.count())await roll.click();}
    }
    const name=`${device} ${lang} ${little?'gentle':'classic'}`;
    if(!ready){bad.push(name+': the child never came to choose a horse');continue;}
    await P.page.waitForTimeout(600);
    const r=await P.page.evaluate(()=>{
     const W=innerWidth,H=innerHeight,box=(e:Element)=>e.getBoundingClientRect(),cut=(a:DOMRect,b:DOMRect)=>Math.min(a.right,b.right)-Math.max(a.left,b.left)>.5&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>.5;
     const owl=box(document.querySelector('.gl > .mascot')!),stage=document.querySelector('.gl-stage') as HTMLElement,board=document.querySelector('.horse-board')!,b=box(board),bs=getComputedStyle(board),bw=parseFloat(bs.borderLeftWidth);
     const inner={left:b.left+bw-.5,top:b.top+bw-.5,right:b.right-bw+.5,bottom:b.bottom-bw+.5};
     const tag=(e:Element)=>((e as HTMLElement).dataset.horseChoice!=null?'move '+(e as HTMLElement).dataset.horseChoice:e.tagName.toLowerCase()+' '+(e.textContent||'').trim().slice(0,24));
     const controls=[...document.querySelectorAll('.horse-moves button:not(.horse-move-spare),[data-horse-roll],.horse-race summary')];
     const off=controls.filter(e=>{const r=box(e);return r.left< -.5||r.top< -.5||r.right>W+.5||r.bottom>H+.5;}).map(tag);
     const covered=controls.filter(e=>cut(box(e),owl)).map(tag);
     const out=[...document.querySelectorAll('.horse-board .horse-token')].filter(t=>{const r=box(t);return r.left<inner.left||r.top<inner.top||r.right>inner.right||r.bottom>inner.bottom;}).map(t=>'horse '+(t as HTMLElement).dataset.seat+'/'+(t as HTMLElement).dataset.horse);
     const cells=[...document.querySelectorAll('.horse-cell')].map(box),tokens=[...document.querySelectorAll('.horse-cell .horse-token')].map(box);
     const homes=[...document.querySelectorAll('.horse-home')].filter(e=>{const r=box(e);return cells.some(c=>cut(r,c))||tokens.some(t=>cut(r,t));}).map(e=>(e.querySelector('b')?.textContent||''));
     const scroll=Math.max(0,stage.scrollHeight-stage.clientHeight-2);
     return {moves:document.querySelectorAll('.horse-moves button:not(.horse-move-spare)').length,off,covered,out,homes,scroll};
    });
    await P.page.screenshot({path:`out/horse-layout/${device}-${lang}-${little?'gentle':'classic'}.png`});
    rows.push(`${name}: ${r.moves} moves`);
    if(r.off.length)bad.push(`${name}: off the screen ${JSON.stringify(r.off)}`);
    if(r.covered.length)bad.push(`${name}: under the owl ${JSON.stringify(r.covered)}`);
    if(r.out.length)bad.push(`${name}: outside the board's frame ${JSON.stringify(r.out)}`);
    if(r.homes.length)bad.push(`${name}: stable box over the track ${JSON.stringify(r.homes)}`);
    if(r.scroll)bad.push(`${name}: the game scrolls ${r.scroll}px`);
   }
   assert.deepEqual(P.errors,[]);
  }finally{await P.ctx.close();}
 }
 assert.deepEqual(bad,[],'horse layout while choosing (pictures in tests/out/horse-layout): '+bad.join('; '));
 return `choosing a horse at ${LAYOUT_SIZES.map(s=>`${s[0]} ${s[1]}x${s[2]}`).join(', ')}, Vietnamese and English, classic and gentle: every move button and fold on the screen and clear of the owl, no scrolling, horses inside the frame, stables off the track (${rows.length} layouts)`;
}
export async function horseBrowserCheck(browser:Browser){
 const P=await open(browser,{w:390,h:844,touch:true,lang:'vi',settings:{voice:false,autoPack:false,online:false,countPlayers:false}});await clear(P.page);await noWelcome(P.page);
 const start=async(little:boolean,lang:string,diff='easy')=>{
  if(await P.page.locator('.gl-win').count())await P.page.locator('.gl-win').waitFor({state:'detached',timeout:10000});
  if(await P.page.locator('.gl .gl-x').count()){await P.page.locator('.gl .gl-x').click();await P.page.locator('.gl').waitFor({state:'detached'});}
  await P.page.evaluate(async({little,lang,diff})=>{const G=window.__sv as unknown as import('../js/main.js').SvMain,S=await import(String('/js/state.js'));S.settings.lang=lang;G.heroes[0].profile.age=little?'little':'big';G.heroes[0].profile.difficulty=diff;G.heroes[0].profile.gameDiff={...G.heroes[0].profile.gameDiff,cacuangua:diff};void G.playGame(0,'cacuangua','replay');},{little,lang,diff});
  await P.page.locator('.horse-race').waitFor();await P.page.waitForFunction(()=>!!document.querySelector('.horse-race[data-mode]'));
  await P.page.waitForFunction(()=>{const layer=document.querySelector('.gl[data-game-id=cacuangua]');return !!layer&&getComputedStyle(layer).opacity==='1';});
 };
 try{
  // (owner, 30 Oct 2026 AEDT) the level picks the rules for every age: Hard is the classic 56-square game, Easy the gentle track
  await start(true,'vi','hard');assert.equal(await P.page.locator('.horse-cell').count(),56,'Hard gives the classic game');
  await start(true,'vi');assert.equal(await P.page.locator('.horse-cell').count(),16);
  // A child uses the real controls while the helper takes its own complete turns.
  let actions=0;const until=Date.now()+150000;
  while(!await P.page.locator('.gl-win').count()&&Date.now()<until&&actions<250){
   const choice=P.page.locator('.horse-moves button:not([disabled])').first(),roll=P.page.locator('[data-horse-roll]:not([disabled])');
   if(await choice.count()){await choice.click();actions++;}else if(await roll.count()){await roll.click();actions++;}else await P.page.waitForTimeout(100);
  }
  assert.ok(await P.page.locator('.gl-win').count(),'gentle human/helper game must actually finish');assert.ok(actions>10,'completion must involve real play');
  await fs.mkdir('out/horse-board',{recursive:true});
  for(const[device,w,h]of[['phone',390,844],['tablet',820,1180],['computer',1280,800]]as const)for(const lang of['en','vi'])for(const little of[true,false]){
   await P.page.setViewportSize({width:w,height:h});await start(little,lang,little?'easy':'medium');
   if(!little){
    await P.page.locator('.horse-race details').last().evaluate((d:HTMLDetailsElement)=>{d.open=true;});
    await P.page.locator('.horse-settings select').nth(1).selectOption('4');await P.page.locator('.horse-settings input').uncheck();await P.page.locator('.horse-settings button').click();
    await P.page.locator('.horse-race details').last().evaluate((d:HTMLDetailsElement)=>{d.open=false;});
    assert.equal(await P.page.locator('.horse-player').count(),4);assert.equal(await P.page.locator('.horse-cell').count(),56);
    let moved=false;
    for(let n=0;n<90&&!moved;n++){
     const choice=P.page.locator('.horse-moves button:not([disabled])').first();
     if(await choice.count())await choice.click();else await P.page.locator('[data-horse-roll]').click();
     moved=await P.page.locator('.horse-board .horse-token').evaluateAll(tokens=>tokens.some(t=>Number((t as HTMLElement).dataset.pos)>0));
    }assert.ok(moved,'the classic board must show actual horse movement');
   }
   await P.page.waitForFunction(()=>!document.querySelector('.horse-race .sv-spring,.horse-race .sv-press'));
   const bad=await P.page.locator('.horse-race button:visible,.horse-race select:visible').evaluateAll(nodes=>nodes.map(e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return{tag:e.tagName,text:e.textContent?.slice(0,70),w:r.width,h:r.height,minw:s.minWidth,minh:s.minHeight,transform:s.transform};}).filter(r=>r.w<63||r.h<63));assert.deepEqual(bad,[],'all horse controls remain at least64px: '+JSON.stringify(bad));
   assert.equal(await P.page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),true);
   await P.page.locator('.gl-stage').evaluate(stage=>{stage.scrollTop=0;});
   const outside=await P.page.locator('.horse-roster,.horse-board,[data-horse-roll]').evaluateAll(nodes=>nodes.map(e=>{const r=e.getBoundingClientRect();return{cls:e.className,top:r.top,bottom:r.bottom,left:r.left,right:r.right};}).filter(r=>r.top<0||r.bottom>innerHeight+1||r.left<0||r.right>innerWidth+1));assert.deepEqual(outside,[],'the board, seats and roll control must fit the reviewed viewport: '+JSON.stringify(outside));
   await P.page.locator('.gl[data-game-id=cacuangua]').evaluate(async layer=>{await new Promise<void>(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r())));await Promise.allSettled(layer.getAnimations().map(a=>a.finished));});
   await P.page.screenshot({path:`out/horse-board/${device}-${lang}-${little?'gentle':'classic'}.png`});
  }
  assert.deepEqual(P.errors,[]);return `Real human/helper gentle match finished in ${actions} actions; 16/56-cell boards, all four classic seats, real movement and 64px controls in12 bilingual/device layouts`;
 }finally{await P.ctx.close();}
}
