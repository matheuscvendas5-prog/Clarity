{const D=document.querySelector('dialog');
document.querySelectorAll('[data-msg]').forEach(b=>b.addEventListener('click',()=>{D.querySelector('blockquote').textContent=b.dataset.msg;D.showModal()}));
D.querySelector('.fechar').addEventListener('click',()=>D.close());D.addEventListener('click',ev=>{if(ev.target===D)D.close()});
const n=new Date(new Date().toLocaleString('en-US',{timeZone:'America/Sao_Paulo'})),d=['dom','seg','ter','qua','qui','sex','sab'][n.getDay()],m=n.getHours()*60+n.getMinutes(),x=h=>{const[a,b]=h.split(':');return a*60+ +b};let ab=false;
document.querySelectorAll('tr[data-d]').forEach(t=>{if(t.dataset.d.split(' ').includes(d)){t.className='hoje';if(m>=x(t.dataset.a)&&m<x(t.dataset.f))ab=true}});
const g=document.querySelector('.agora');g.textContent=ab?'Aberto agora':'Fechado agora';g.classList.toggle('nao',!ab);g.hidden=false}
{const q=document.querySelector('.quero');new IntersectionObserver(([v])=>{q.classList.toggle('some',v.isIntersecting)}).observe(document.querySelector('.hero .btn'))}
