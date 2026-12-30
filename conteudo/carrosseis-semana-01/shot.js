const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1350}});
for (const n of ['a-cliente-procura','b-instagram-x-site','c-checklist']){await p.goto('file://'+process.cwd()+'/'+n+'.html');await p.evaluate(()=>document.fonts.ready);
const over=await p.evaluate(()=>[...document.querySelectorAll('.card')].map(c=>{const m=c.querySelector('.meio').getBoundingClientRect(),r=c.getBoundingClientRect();return Math.round(r.bottom-150-m.bottom)}));console.log(n,'folga acima do rodapé:',over);
const k=await p.locator('.card').count();require('fs').mkdirSync(n,{recursive:true});for(let i=1;i<=k;i++) await p.locator('#c'+i).screenshot({path:n+'/card-'+i+'.png'});}
await b.close();})()
