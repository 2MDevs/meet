/* AURA: a IA da reunião responde por voz.
   Quando alguém fala "AURA" na reunião, ela entende a pergunta, procura nas tarefas que saíram das reuniões,
   responde em voz alta, a resposta entra na transcrição e as tarefas usadas aparecem como referência.
   Usado pela sala do protótipo (index.html) e pelo teste real de transcrição (teste-transcricao.html).
   Protótipo: as respostas vêm de regras simples sobre as tarefas de exemplo; no produto, quem responde é o Claude. */
(function(){
'use strict';
const N=t=>String(t||'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');
const escH=t=>String(t??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
/* o reconhecimento de voz às vezes escreve "Áurea" ou "Aurea" no lugar de "AURA" */
const NOME=/(^|[^\p{L}\p{N}])(aura|áurea|aurea)(?![\p{L}\p{N}])/iu;
const MESES=['janeiro','fevereiro','março','abril','maio','junho','julho','agosto','setembro','outubro','novembro','dezembro'];
const ST={afazer:'a fazer',fazendo:'em andamento',concluida:'concluída'};
/* palavras que não ajudam a achar a tarefa (perguntas, ligações e o próprio nome da IA) */
const STOP=new Set(('aura aurea qual quais quem que como quando onde porque por pra para com sem sobre ate de da do das dos em no na nos nas um uma o a os as e ou ao aos '+
 'prazo prazos data dia definido definida combinado combinada ficou fica esta estao esta ta tem foi vai sera ser estar ter '+
 'responsavel responsaveis dono cuida cuidando fazendo status andamento situacao tarefa tarefas assunto pode poderia me diz diga fala sabe saber '+
 'entender ver olhar resolver ja ainda hoje agora isso esse essa aquele aquela gente voce voces nos eu ele ela tudo algum alguma alguem pessoal ai entao bom oi ola').split(' '));
/* sinônimos simples: "motivo do atraso" acha "causa do atraso" */
const SIN={motivo:'causa',razao:'causa',porque:'causa',demora:'atraso',demorando:'atraso',atrasado:'atraso',atrasada:'atraso',atrasos:'atraso',
 entregas:'entrega',lojas:'loja',fornecedores:'fornecedor',embalagens:'embalagem',equipes:'equipe',custo:'custos',treinamento:'treinar'};
const tokens=t=>N(t).split(/[^a-z0-9]+/).filter(w=>w.length>=3&&!STOP.has(w)).map(w=>SIN[w]||w);
const pre=w=>w.slice(0,Math.min(5,w.length));
const dataFalada=iso=>{if(!iso)return'';const d=+iso.slice(8,10),m=+iso.slice(5,7);return `${d===1?'1º':d} de ${MESES[m-1]}`};
const hojeISO=()=>{let h=new Date();try{if(typeof HOJE!=='undefined'&&HOJE instanceof Date)h=HOJE}catch(e){}return `${h.getFullYear()}-${String(h.getMonth()+1).padStart(2,'0')}-${String(h.getDate()).padStart(2,'0')}`};

/* tarefas de exemplo, iguais às do protótipo, para quando a página não tem as tarefas da empresa */
const EXEMPLO={
 pessoas:{AL:'Ana (ex.)',BC:'Bruno (ex.)',CM:'Carla (ex.)',DR:'Diego (ex.)',EP:'Elisa (ex.)'},
 assuntos:[{id:'0014',t:'Atraso de entrega no iFood · L. Norte'},{id:'0013',t:'Ponto comercial em Sorocaba'},{id:'0012',t:'Cardápio Sazonal 2027'},{id:'0011',t:'Fornecedor de embalagens'},{id:'0010',t:'Treinamento de gerentes'},{id:'0008',t:'Custos de dezembro'}],
 tarefas:[
  {id:'T-311',t:'Fechar o kit de comunicação',as:'0012',own:'CM',st:'fazendo',pz:'2026-12-12',ts:'00:15:05'},
  {id:'T-312',t:'Revisar ficha técnica com as lojas',as:'0012',own:'BC',st:'afazer',pz:'2026-12-01',ts:'00:15:05'},
  {id:'T-305',t:'Análise de margem do sazonal',as:'0012',own:'DR',st:'afazer',pz:'2026-11-29',ts:'00:18:20'},
  {id:'T-315',t:'Treinar equipes no sazonal',as:'0012',own:null,st:'afazer',pz:'',ts:'00:27:44'},
  {id:'T-316',t:'Levantar causa do atraso iFood',as:'0014',own:null,st:'afazer',pz:'',ts:'00:21:40'},
  {id:'T-317',t:'Visitar o ponto em Sorocaba',as:'0013',own:'AL',st:'afazer',pz:'2026-12-15',ts:'00:31:02'},
  {id:'T-298',t:'Cotação de 3 fornecedores',as:'0011',own:'DR',st:'fazendo',pz:'2026-10-15',ts:'00:41:10'},
  {id:'T-299',t:'Teste do novo modelo de caixa',as:'0011',own:null,st:'afazer',pz:'',ts:'00:43:02'},
  {id:'T-321',t:'Fechar a planilha de custos',as:'0008',own:'DR',st:'fazendo',pz:'2026-12-10',ts:'00:07:15'}],
 trechos:{'00:21:40':['Bruno (ex.)','Comitê de Expansão · 26/11'],'00:15:05':['Fábio (ex.)','Comitê de Expansão · 26/11'],'00:27:44':['Fábio (ex.)','Comitê de Expansão · 26/11'],'00:31:02':['Ana (ex.)','Comitê de Expansão · 26/11']}
};

/* de onde vêm as tarefas: a sala do protótipo (só as que a pessoa pode ver), o que ficou salvo no navegador, ou o exemplo */
function base(){
 try{if(typeof DB!=='undefined'&&DB&&DB.tarefas){
  const lista=typeof TV==='function'?TV():DB.tarefas;
  return {pessoas:typeof PESSOAS!=='undefined'?PESSOAS:EXEMPLO.pessoas,assuntos:DB.assuntos,tarefas:lista,trechos:typeof TRECHOS!=='undefined'?TRECHOS:{},fonte:'prototipo'}}}catch(e){}
 try{const j=JSON.parse(localStorage.getItem('hm-proto-v7')||'null');if(j&&j.v===7&&j.tarefas)return {pessoas:EXEMPLO.pessoas,assuntos:j.assuntos||[],tarefas:j.tarefas,trechos:EXEMPLO.trechos,fonte:'navegador'}}catch(e){}
 return {...EXEMPLO,fonte:'exemplo'};
}
function fontes(extras){
 const b=base();
 const lista=b.tarefas.map(x=>{const a=(b.assuntos||[]).find(s=>s.id===x.as);const tr=b.trechos[x.ts];
  return {id:x.id,t:x.t,quem:x.own?(b.pessoas[x.own]||x.own):'',pz:x.pz||'',st:x.st||'afazer',asId:x.as||'',assunto:a?a.t:'',ts:x.ts||'',falou:tr?tr[0]:'',reuniao:tr?tr[1]:''}});
 return (extras||[]).concat(lista);
}

/* "AURA, qual o prazo...?" -> "qual o prazo...?". Também vale "qual o prazo do iFood, AURA?" */
function chamou(txt){return NOME.test(String(txt||''))}
function perguntaDe(txt){const s=String(txt||'');const m=s.match(NOME);if(!m)return'';
 const fim=m.index+m[0].length;const limpa=t=>t.replace(/^[\s,.:;!?-]+|[\s,.:;!-]+$/g,'');
 return limpa(s.slice(fim))||limpa(s.slice(0,m.index+m[1].length))}

function intencao(q){const s=N(q);
 if(/\b(prazo|quando|data|ate quando|vence|vencimento|entrega quando)\b/.test(s))return'prazo';
 if(/\b(quem|responsavel|dono|cuidando)\b/.test(s))return'resp';
 if(/\b(status|andamento|situacao|como esta|como ta|ja (foi|fez|terminou)|pronta|pronto|concluid)\b/.test(s))return'status';
 if(/\b(atrasad|atraso)\b/.test(s)&&!tokens(q).filter(w=>w!=='atraso').length)return'atrasadas';
 return'geral'}

function buscar(q,lista){
 const qs=[...new Set(tokens(q))];if(!qs.length)return[];
 return lista.map(x=>{const ws=tokens(x.t+' '+x.assunto+' '+(x.desc||'')).map(pre);const hit=qs.filter(w=>ws.includes(pre(w)));
  return {x,n:hit.length,peso:hit.length/qs.length}}).filter(r=>r.n>0).sort((a,b)=>b.n-a.n||b.peso-a.peso).map(r=>r.x)}

const atrasada=x=>x.st!=='concluida'&&x.pz&&x.pz<hojeISO();
function frasePrazo(x){
 if(x.st==='concluida')return `A tarefa “${x.t}” já foi concluída${x.quem?` por ${x.quem}`:''}.`;
 let f=x.pz?`O prazo de “${x.t}” é ${dataFalada(x.pz)}`:`Ainda não foi definido um prazo para “${x.t}”`;
 f+=x.quem?`, com ${x.quem} como responsável.`:`, e a tarefa está sem responsável.`;
 if(atrasada(x))f+=` Ela está atrasada.`;
 return f}
function fraseResp(x){return x.quem?`${x.quem} é responsável por “${x.t}”${x.pz?`, com prazo em ${dataFalada(x.pz)}`:', ainda sem prazo'}.`:`“${x.t}” ainda está sem responsável${x.pz?`, com prazo em ${dataFalada(x.pz)}`:' e sem prazo'}.`}
function fraseStatus(x){return `“${x.t}” está ${ST[x.st]||x.st}${x.quem?`, com ${x.quem}`:', sem responsável'}${x.pz?`, prazo em ${dataFalada(x.pz)}`:''}.${atrasada(x)?' Está atrasada.':''}`}
function origem(x){return x.falou&&x.reuniao?` Isso foi falado por ${x.falou.replace(' (ex.)','')} na reunião ${x.reuniao.replace(' · ',' de ')}.`:x.reuniao?` Saiu da reunião ${x.reuniao}.`:''}

/* monta a resposta: o texto que a AURA fala e as tarefas que ela usou */
function responder(txt,opts){
 opts=opts||{};const q=perguntaDe(txt)||String(txt||'');
 if(opts.convidado)return {pergunta:q,texto:'Convidados não têm acesso às tarefas da empresa. Peça para alguém da equipe perguntar.',refs:[]};
 if(!tokens(q).length&&intencao(q)==='geral')return {pergunta:q,texto:'Oi, estou ouvindo. Pode perguntar sobre uma tarefa, um prazo ou um responsável.',refs:[]};
 const lista=fontes(opts.extras);const it=intencao(q);
 if(it==='atrasadas'){const l=lista.filter(atrasada);
  return {pergunta:q,refs:l.slice(0,4),texto:l.length?`Há ${l.length} ${l.length===1?'tarefa atrasada':'tarefas atrasadas'}: ${l.slice(0,3).map(x=>`“${x.t}”${x.quem?`, com ${x.quem}`:''}`).join('; ')}.`:'Nenhuma tarefa está atrasada agora.'}}
 const achou=buscar(q,lista);
 if(!achou.length)return {pergunta:q,refs:[],texto:'Não encontrei nenhuma tarefa sobre isso nas reuniões que eu acompanho. Se for algo novo, alguém pode pedir para eu anotar na ata.'};
 const x=achou[0];
 let texto=(it==='resp'?fraseResp(x):it==='status'?fraseStatus(x):frasePrazo(x))+origem(x);
 const outras=achou.length-1;if(outras>0)texto+=` Encontrei também ${outras===1?'mais uma tarefa relacionada':`mais ${outras} tarefas relacionadas`}, que estão na tela.`;
 return {pergunta:q,texto,refs:achou.slice(0,4)};
}

/* voz: usa as vozes em português do próprio navegador */
let falando=false,timer=null;
function voz(){const vs=window.speechSynthesis?speechSynthesis.getVoices():[];return vs.find(v=>/^pt[-_]BR/i.test(v.lang))||vs.find(v=>/^pt/i.test(v.lang))||null}
function paraFala(t){return t.replace(/[“”"]/g,'').replace(/\bT-(\d+)/g,'tarefa $1').replace(/\biFood\b/gi,'ái-fud').replace(/\(ex\.\)/g,'').replace(/·/g,',')}
function falar(texto,cb){cb=cb||{};
 const fim=()=>{if(!falando)return;falando=false;clearTimeout(timer);cb.onFim&&cb.onFim()};
 if(!window.speechSynthesis||typeof SpeechSynthesisUtterance==='undefined'){cb.onInicio&&cb.onInicio();falando=true;setTimeout(fim,0);return false}
 try{speechSynthesis.cancel()}catch(e){}
 const u=new SpeechSynthesisUtterance(paraFala(texto));u.lang='pt-BR';u.rate=1.05;const v=voz();if(v)u.voice=v;
 u.onend=fim;u.onerror=fim;falando=true;cb.onInicio&&cb.onInicio();
 /* alguns navegadores não avisam o fim da fala: encerra por tempo */
 timer=setTimeout(fim,Math.min(30000,2500+texto.length*85));
 speechSynthesis.speak(u);return true}
function calar(){try{window.speechSynthesis&&speechSynthesis.cancel()}catch(e){}if(falando){falando=false;clearTimeout(timer)}}

window.AURA={chamou,perguntaDe,responder,falar,calar,fontes,get falando(){return falando},_N:N};

/* ================= sala do protótipo (index.html) ================= */
if(!document.getElementById('view')||typeof render!=='function')return;
const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
const A={log:[],aberto:false,ouvindo:false,interim:'',rec:null,estado:'pronta'};
const relogio=()=>{const d=new Date();return String(d.getHours()).padStart(2,'0')+':'+String(d.getMinutes()).padStart(2,'0')};
const convidado=()=>document.body.classList.contains('guest');
const micLigado=()=>typeof L==='undefined'||L.mic!==false;
function eu(){try{return (typeof AUTH!=='undefined'&&AUTH.sessao&&AUTH.sessao.nome)||'Você'}catch(e){return'Você'}}

function perguntar(txt,quem){
 A.log.push({quem:quem||'Você',txt,hora:relogio()});
 const r=responder(txt,{convidado:convidado()});
 A.log.push({quem:'AURA',txt:r.texto,hora:relogio(),aura:1,refs:r.refs.map(x=>({id:x.id,t:x.t,quem:x.quem,pz:x.pz,st:x.st,asId:x.asId,ts:x.ts}))});
 A.aberto=true;
 falar(r.texto,{onInicio:()=>{A.estado='falando';pausar();pintar()},onFim:()=>{A.estado='pronta';retomar();pintar()}});
 pintar();return r}

/* escuta de verdade pelo microfone do navegador (Chrome/Edge) */
function escutar(){
 if(!SR){toast2('Este navegador não reconhece voz. Use o Chrome ou o Edge, ou toque em “Exemplo”.');return}
 if(A.ouvindo){A.ouvindo=false;try{A.rec&&A.rec.stop()}catch(e){}A.interim='';pintar();return}
 const r=new SR();r.lang='pt-BR';r.continuous=true;r.interimResults=true;A.rec=r;A.ouvindo=true;A.aberto=true;
 r.onresult=e=>{let inter='';for(let i=e.resultIndex;i<e.results.length;i++){const res=e.results[i],t=res[0].transcript.trim();if(!t)continue;
   if(res.isFinal){if(chamou(t)&&micLigado()&&!falando)perguntar(t.charAt(0).toUpperCase()+t.slice(1),eu())}else inter+=t+' '}
  A.interim=inter.trim();pintar()};
 r.onerror=e=>{if(e.error==='not-allowed'||e.error==='service-not-allowed'){A.ouvindo=false;toast2('Libere o microfone no navegador para a AURA ouvir');pintar()}};
 r.onend=()=>{if(A.ouvindo&&!falando)setTimeout(()=>{try{r.start()}catch(e){}},250)};
 try{r.start()}catch(e){}pintar()}
/* enquanto a AURA fala, ela não escuta (senão ela ouviria a própria voz) */
function pausar(){if(A.rec&&A.ouvindo){try{A.rec.stop()}catch(e){}}}
function retomar(){if(A.rec&&A.ouvindo){try{A.rec.start()}catch(e){}}}
function toast2(m){if(typeof toast==='function')toast(m)}

function chip(x){const pz=x.st==='concluida'?'concluída':x.pz?'prazo '+x.pz.slice(8,10)+'/'+x.pz.slice(5,7):'sem prazo';
 return `<button class="aura-ref" data-as="${escH(x.asId)}" title="Abrir o assunto da tarefa"><b>${escH(x.id)}</b><span>${escH(x.t)}</span><small>${escH(x.quem||'sem responsável')} · ${pz}</small></button>${x.ts&&typeof trecho==='function'?`<button class="aura-ts" data-ts="${escH(x.ts)}" title="Ouvir o trecho da reunião">${escH(x.ts)}</button>`:''}`}
function html(){
 const st=A.estado==='falando'?'falando…':A.ouvindo?(A.interim?'ouvindo: “'+escH(A.interim)+'”':'ouvindo · diga “AURA” e pergunte'):'diga “AURA” e pergunte';
 const cab=`<div class="aura-h"><span class="aura-orb ${A.estado==='falando'?'fala':''}"><i></i><i></i><i></i></span><div class="aura-t"><b>AURA</b><small aria-live="polite">${st}</small></div>
  ${A.estado==='falando'?'<button class="aura-b" data-a="calar">Parar a fala</button>':''}<button class="aura-b ${A.ouvindo?'on':''}" data-a="ouvir" aria-pressed="${A.ouvindo}">${A.ouvindo?'Ouvindo':'Ativar microfone'}</button>
  <button class="aura-x" data-a="abrir" aria-label="${A.aberto?'Recolher':'Abrir'} a AURA">${A.aberto?'–':'+'}</button></div>`;
 if(!A.aberto)return cab;
 const corpo=A.log.length?A.log.slice(-6).map(l=>`<div class="aura-l ${l.aura?'ia':''}"><code>${l.hora}</code><div><b>${escH(l.quem)}</b><p>${escH(l.txt)}</p>${l.refs&&l.refs.length?`<div class="aura-refs"><small>Tarefas usadas na resposta</small>${l.refs.map(chip).join('')}</div>`:''}</div></div>`).join('')
  :`<p class="aura-vazio">Fale “AURA” e a pergunta, por exemplo: <i>“AURA, qual o prazo definido para entender o motivo do atraso do iFood?”</i> Ela responde em voz alta, a resposta entra na transcrição e as tarefas aparecem aqui.</p>`;
 return cab+`<div class="aura-c">${corpo}</div><div class="aura-f"><button class="aura-b" data-a="exemplo">Exemplo: prazo do iFood</button><small>Transcrito para todos da sala</small></div>`}
function pintar(){const p=document.querySelector('#view .aura');if(!p)return;p.classList.toggle('aberta',A.aberto);p.innerHTML=html();const c=p.querySelector('.aura-c');if(c)c.scrollTop=c.scrollHeight}
function montar(){const room=document.querySelector('#view .room, #view .mroom');if(!room||room.querySelector('.aura'))return;
 const p=document.createElement('section');p.className='aura';p.setAttribute('aria-label','AURA, a IA da reunião');room.appendChild(p);pintar();
 p.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;
  const a=b.dataset.a;
  if(a==='abrir'){A.aberto=!A.aberto;pintar()}
  else if(a==='ouvir')escutar();
  else if(a==='calar'){calar();A.estado='pronta';retomar();pintar()}
  else if(a==='exemplo')perguntar('AURA, qual o prazo definido para entender o motivo do atraso do iFood?',eu());
  else if(b.dataset.as&&typeof openAs==='function'&&!convidado())openAs(b.dataset.as);
  else if(b.dataset.ts)trecho(b.dataset.ts)})}
const css=document.createElement('style');css.textContent=`
.aura{position:absolute;right:74px;bottom:16px;z-index:7;width:300px;max-width:calc(100% - 90px);background:#121215;border:1px solid #34343A;border-radius:16px;color:#E4E4E7;box-shadow:0 12px 40px rgba(0,0,0,.45);font-size:13px}
.aura.aberta{width:360px}
.aura-h{display:flex;align-items:center;gap:8px;padding:10px 10px 10px 12px}
.aura-t{flex:1;min-width:0;display:flex;flex-direction:column}.aura-t b{font-size:13px;letter-spacing:.08em}.aura-t small{color:#A1A1AA;font-size:11px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.aura-orb{width:30px;height:30px;border-radius:50%;background:radial-gradient(circle at 50% 40%,#3A1D10,#0B0B0D 72%);box-shadow:0 0 14px rgba(240,100,47,.45);display:flex;align-items:center;justify-content:center;gap:2px;flex:none}
.aura-orb i{width:3px;height:6px;border-radius:2px;background:var(--cl,#F0642F)}
.aura-orb.fala i{animation:auraw .7s ease-in-out infinite}.aura-orb.fala i:nth-child(2){animation-delay:.15s}.aura-orb.fala i:nth-child(3){animation-delay:.3s}
@keyframes auraw{50%{height:16px}}
.aura-b{background:#26262B;border:1px solid #3A3A40;color:#E4E4E7;border-radius:99px;padding:5px 10px;font-size:11.5px;cursor:pointer;white-space:nowrap}
.aura-b.on{background:var(--cl,#F0642F);border-color:var(--cl,#F0642F);color:#fff}
.aura-x{background:none;border:0;color:#A1A1AA;font-size:18px;width:24px;cursor:pointer;line-height:1}
.aura-c{max-height:300px;overflow:auto;padding:0 12px 4px;display:flex;flex-direction:column;gap:10px}
.aura-l{display:flex;gap:8px}.aura-l code{color:#71717A;font-size:10.5px;padding-top:2px}.aura-l b{font-size:12px}.aura-l p{margin:2px 0 0;line-height:1.4;color:#D4D4D8}
.aura-l.ia b{color:var(--cl,#F0642F)}.aura-l.ia p{color:#F4F4F5}
.aura-refs{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}.aura-refs>small{width:100%;color:#71717A;font-size:10.5px}
.aura-ref{display:flex;flex-direction:column;align-items:flex-start;text-align:left;gap:1px;background:#1F1F24;border:1px solid #34343A;border-radius:10px;padding:6px 8px;color:#E4E4E7;cursor:pointer;max-width:100%}
.aura-ref b{font-size:10.5px;color:#A1A1AA;font-weight:600}.aura-ref span{font-size:12px}.aura-ref small{font-size:10.5px;color:#A1A1AA}
.aura-ts{background:none;border:1px solid #34343A;border-radius:8px;color:#A1A1AA;font-size:10.5px;padding:2px 6px;cursor:pointer;align-self:center}
.aura-vazio{margin:0 0 6px;color:#A1A1AA;line-height:1.45}.aura-vazio i{color:#E4E4E7}
.aura-f{display:flex;align-items:center;gap:8px;padding:8px 12px 10px;border-top:1px solid #26262B}.aura-f small{color:#71717A;font-size:10.5px}
.mroom .aura{position:sticky;bottom:0;right:auto;width:auto;max-width:none;order:99}
@media (max-width:760px){.room .aura{right:12px;max-width:calc(100% - 24px)}}
.mroom .aura.aberta{width:auto}
`;document.head.appendChild(css);
new MutationObserver(montar).observe(document.getElementById('view'),{childList:true});montar();
})();
