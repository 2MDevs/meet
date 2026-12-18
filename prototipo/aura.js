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
/* jeito de falar: simpática e próxima, como uma colega de equipe */
const um=l=>l[Math.floor(Math.random()*l.length)];
const nomeP=q=>String(q||'').replace(' (ex.)','');
function frasePrazo(x){
 if(x.st==='concluida')return `Boa notícia: “${x.t}” já foi concluída${x.quem?` por ${nomeP(x.quem)}`:''}!`;
 let f=x.pz?`O prazo de “${x.t}” é dia ${dataFalada(x.pz)}`:`Hmm, ainda não foi definido um prazo para “${x.t}”`;
 f+=x.quem?`, e quem está cuidando é ${nomeP(x.quem)}.`:`, e a tarefa também está sem responsável.`;
 if(atrasada(x))f+=` Ela já está atrasada, viu?`;
 return f}
function fraseResp(x){return x.quem?`Quem está cuidando de “${x.t}” é ${nomeP(x.quem)}${x.pz?`, com prazo para dia ${dataFalada(x.pz)}`:', ainda sem prazo'}.`:`Por enquanto, “${x.t}” está sem responsável${x.pz?`, com prazo para dia ${dataFalada(x.pz)}`:' e sem prazo'}. Alguém quer assumir?`}
function fraseStatus(x){return `“${x.t}” está ${ST[x.st]||x.st}${x.quem?`, com ${nomeP(x.quem)}`:', ainda sem responsável'}${x.pz?`, e o prazo é dia ${dataFalada(x.pz)}`:''}.${atrasada(x)?' Ela já está atrasada, viu?':''}`}
function origem(x){return x.falou&&x.reuniao?` Quem falou disso foi ${x.falou.replace(' (ex.)','')}, na reunião ${x.reuniao.replace(' · ',' de ')}.`:x.reuniao?` Isso saiu da reunião ${x.reuniao}.`:''}

/* conversa: como a Alexa, ela cumprimenta de volta, agradece e diz quem é */
const CUMPR=/\b(oi|ola|bom dia|boa tarde|boa noite|e ai|eai|hey|opa|alo|tudo bem|tudo bom|como vai|como voce esta|beleza)\b/;
const PIADAS=['Sabe por que a pizza foi ao médico? Porque estava se sentindo muito recheada! Hahaha.','Qual é a pizza preferida do fantasma? A de muçarela… assombrada! Hahaha.','Por que o pizzaiolo é ótimo em reunião? Porque ele sempre fecha a massa… digo, a pauta! Hahaha.','Sabe o que a calabresa disse para a muçarela? Sem você, eu não sou nada! Hahaha.'];
/* risadas que o reconhecimento de voz costuma escrever */
const RISO=/(^|\s)(k{3,}|(ha){2,}h?|(rá|ra){2,}|(he){2,}|(hi){2,}|rs(rs)+|risos?|risadas?)(?=\s|[.!?,]|$)/i;
function risada(t){return RISO.test(N(t).replace(/[.!?,]/g,' '))}
const RISADAS=['Hahaha!','Hahaha, essa foi boa!','Hehehe, adorei!','Hahaha, vocês são demais!','Hahaha, não aguento vocês!'];
const SOCIAL=new Set('oi ola bom boa dia tarde noite hey opa alo tudo bem como vai voce esta beleza obrigado obrigada valeu brigado brigada muito'.split(' '));
const primeiro=n=>String(n||'').replace(/\s*\(.*?\)\s*/g,'').trim().split(/\s+/)[0]||'';
function saudacao(){let h=new Date().getHours();return h<12?'Bom dia':h<18?'Boa tarde':'Boa noite'}
function social(q,quem){const s=N(q),nome=primeiro(quem),v=nome?', '+nome:'';
 const resto=tokens(q).filter(w=>!SOCIAL.has(w));
 if(/\b(obrigad|valeu|brigad)/.test(s)&&!resto.length)return {tipo:'obrigado',texto:`Imagina${v}! Sempre que precisar, estou por aqui.`};
 if(/\b(piada|me faz rir|me faca rir|algo engracado|anima a gente|anima o pessoal)/.test(s))return {tipo:'piada',texto:um(PIADAS)};
 if(/\b(boa aura|muito bem|arrasou|mandou bem|voce e demais|te amo|linda|gostei)\b/.test(s)&&resto.length<=3)return {tipo:'elogio',texto:um([`Ah, obrigada${v}! Assim eu fico sem graça.`,`Que fofo${v}, obrigada! Adoro trabalhar com vocês.`])};
 if(/\b(quem (e|eh) voce|o que voce faz|se apresenta|apresente)/.test(s))return {tipo:'quem',texto:'Eu sou a AURA, a assistente de inteligência artificial da Hummm!. Participo de todas as reuniões, ouço tudo e anoto o que vocês combinam. Pode me perguntar sobre tarefas, prazos, responsáveis ou o que foi decidido. É só me chamar pelo nome!'};
 if(CUMPR.test(s)){const como=/\b(tudo bem|tudo bom|como vai|como voce esta|beleza)\b/.test(s)?' Tudo ótimo por aqui, e com você?':' Que bom ouvir você!';
  return resto.length?{tipo:'cumprimento+',prefixo:`${saudacao()}${v}!`}:{tipo:'cumprimento',texto:`${saudacao()}${v}!${como} Estou aqui acompanhando a reunião com vocês. Se precisar de alguma coisa, é só me chamar.`}}
 return null}

/* a transcrição da reunião: o que foi decidido e o que foi falado */
const DECISAO=/(fica decidido|ficou decidido|decidimos|esta decidido|ficou combinado|fica combinado|vamos seguir com|aprovad)/;
function sobreTranscricao(q,linhas){const s=N(q);
 const falas=(linhas||[]).filter(l=>l&&l.txt&&!l.aura&&!chamou(l.txt));
 if(/\b(decidi|decisao|decisoes|combinad)/.test(s)){const d=falas.filter(l=>DECISAO.test(N(l.txt)));
  if(!d.length)return {texto:'Ainda não ouvi nenhuma decisão nesta reunião. Quando decidirem alguma coisa, eu anoto, pode deixar!',refs:[]};
  const u=d.slice(-2);return {texto:(u.length>1?'As últimas decisões foram: ':'Ficou decidido que ')+u.map(l=>`${limparFala(l.txt).replace(/^\w/,c=>c.toLowerCase())}, segundo ${primeiro(l.quem)}`).join('; ')+'.',refs:[]}}
 if(/\b(resum|o que (foi|a gente|nos|voces|eles) (falou|falamos|falaram|disse|disseram|conversou|conversamos)|sobre o que|ultima fala|o que (.+) (disse|falou))/.test(s)){
  const m=s.match(/o que (?:o |a )?(\w+) (?:disse|falou)/);
  if(m&&!['foi','a','nos','voces','eles','gente'].includes(m[1])){const l=[...falas].reverse().find(x=>N(x.quem).includes(m[1]));
   return {texto:l?`${primeiro(l.quem)} disse: ${limparFala(l.txt)}.`:`Ainda não ouvi ${m[1]} falar nesta reunião.`,refs:[]}}
  if(!falas.length)return {texto:'Ainda não ouvi ninguém falar nesta reunião.',refs:[]};
  const u=falas.slice(-3);return {texto:'Até agora, na reunião: '+u.map(l=>`${primeiro(l.quem)} disse: ${trechoFala(l.txt).replace(/[.!?…]+$/,'')}`).join('. ')+'.',refs:[]}}
 return null}
const limparFala=t=>String(t).trim().replace(/[.!?]+$/,'').replace(/^(entao|então)[,:]?\s+/i,'').replace(/^(fica|ficou|está|esta) (decidido|combinado)[,:]?\s*/i,'').replace(/^\w/,c=>c.toUpperCase());
/* a primeira frase da fala, com no máximo 18 palavras, para a resposta não ficar longa */
const trechoFala=t=>{let f=limparFala(String(t).split(/(?<=[.!?])\s+/)[0]);const w=f.split(/\s+/);return w.length>18?w.slice(0,18).join(' ')+'…':f};

/* monta a resposta: o texto que a AURA fala e as tarefas que ela usou */
function responder(txt,opts){
 opts=opts||{};const q=perguntaDe(txt)||String(txt||'');
 const so=social(String(txt||'').replace(NOME,'$1').trim()||q,opts.quem);
 if(so&&so.texto)return {pergunta:q,texto:so.texto,refs:[]};
 const r=responderPergunta(q,opts);
 if(so&&so.prefixo)r.texto=so.prefixo+' '+r.texto;
 return r}
/* "AURA, liga a câmera" / "desliga a câmera" */
function comandoCamera(q){const s=N(q);if(!/\bcamera\b/.test(s))return null;
 if(/\b(desliga|desligue|desligar|tira|apaga|fecha)\b/.test(s))return 'desligar';
 if(/\b(liga|ligue|ligar|abre|abra|mostra|aparece|aparecer)\b/.test(s))return 'ligar';return null}
function responderPergunta(q,opts){
 const cam=comandoCamera(q);if(cam)return {pergunta:q,refs:[],acao:cam,texto:cam==='ligar'?um(['Prontinho, liguei minha câmera! Oi, pessoal!','Pronto, agora vocês podem me ver! Oi, gente!']):'Tudo bem, desliguei minha câmera. Continuo aqui ouvindo, tá?'};
 const tr=sobreTranscricao(q,opts.transcricao);if(tr)return {pergunta:q,...tr};
 if(opts.convidado)return {pergunta:q,texto:'Convidados não têm acesso às tarefas da empresa. Peça para alguém da equipe perguntar.',refs:[]};
 if(!tokens(q).length&&intencao(q)==='geral')return {pergunta:q,texto:'Oi! Estou ouvindo, pode falar.',refs:[]};
 const lista=fontes(opts.extras);const it=intencao(q);
 if(it==='atrasadas'){const l=lista.filter(atrasada);
  return {pergunta:q,refs:l.slice(0,4),texto:l.length?`Há ${l.length} ${l.length===1?'tarefa atrasada':'tarefas atrasadas'}: ${l.slice(0,3).map(x=>`“${x.t}”${x.quem?`, com ${x.quem}`:''}`).join('; ')}.`:'Nenhuma tarefa está atrasada agora.'}}
 const achou=buscar(q,lista);
 if(!achou.length)return {pergunta:q,refs:[],texto:'Poxa, não encontrei nenhuma tarefa sobre isso nas reuniões. Se for algo novo, posso anotar na ata, é só pedir!'};
 const x=achou[0];
 let texto=(it==='resp'?fraseResp(x):it==='status'?fraseStatus(x):frasePrazo(x))+origem(x);
 const outras=achou.length-1;if(outras>0)texto+=` Encontrei também ${outras===1?'mais uma tarefa relacionada':`mais ${outras} tarefas relacionadas`}, que estão na tela.`;
 return {pergunta:q,texto,refs:achou.slice(0,4)};
}

/* voz: usa as vozes em português do próprio navegador */
let falando=false,timer=null;
function voz(){const vs=window.speechSynthesis?speechSynthesis.getVoices():[];const br=vs.filter(v=>/^pt[-_]BR/i.test(v.lang));return br.find(v=>/thalita|francisca|maria|luciana|fernanda/i.test(v.name))||br[0]||vs.find(v=>/^pt/i.test(v.lang))||null}
function paraFala(t){return String(t).replace(/\b(ha){2,}h?\b\.?/gi,'rá rá rá!').replace(/\b(he){2,}h?\b\.?/gi,'rê rê rê!').replace(/\bHmm\b,?/g,'Hum,').replace(/[“”"]/g,'').replace(/\bT-(\d+)/g,'tarefa $1').replace(/\biFood\b/gi,'ái-fud').replace(/\(ex\.\)/g,'').replace(/·/g,',')}
function falar(texto,cb){cb=cb||{};
 const fim=()=>{if(!falando)return;falando=false;clearTimeout(timer);cb.onFim&&cb.onFim()};
 if(!window.speechSynthesis||typeof SpeechSynthesisUtterance==='undefined'){cb.onInicio&&cb.onInicio();falando=true;setTimeout(fim,0);return false}
 try{speechSynthesis.cancel()}catch(e){}
 const u=new SpeechSynthesisUtterance(paraFala(texto));u.lang='pt-BR';u.rate=1.02;u.pitch=1.05;const v=voz();if(v)u.voice=v;
 u.onend=fim;u.onerror=fim;falando=true;cb.onInicio&&cb.onInicio();
 /* alguns navegadores não avisam o fim da fala: encerra por tempo */
 timer=setTimeout(fim,Math.min(30000,2500+texto.length*85));
 speechSynthesis.speak(u);return true}
function calar(){try{window.speechSynthesis&&speechSynthesis.cancel()}catch(e){}if(falando){falando=false;clearTimeout(timer)}}


/* ===== voz para todos: o servidor do site gera a voz (Gemini) e avisa todos da sala ===== */
const temServidor=()=>/^https?:$/.test(location.protocol)&&!/githack|github/.test(location.hostname);
async function publicar(ev){
 if(!temServidor())return null;
 try{const r=await fetch('api/aura/falar',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(ev)});if(!r.ok)return null;return await r.json()}catch(e){return null}}
/* toca a resposta: áudio do Gemini se veio do servidor; senão, a voz do navegador */
let audioAtual=null;
function tocar(ev,cb){cb=cb||{};
 if(ev&&ev.audio){try{calar();const a=new Audio(ev.audio);audioAtual=a;falando=true;if(window.AURA&&AURA._ligarAnalisador)AURA._ligarAnalisador(a);cb.onInicio&&cb.onInicio();
   const fim=()=>{if(audioAtual!==a)return;audioAtual=null;falando=false;clearTimeout(timer);cb.onFim&&cb.onFim()};
   a.onended=fim;a.onerror=()=>{audioAtual=null;falando=false;falar(ev.texto,cb)};
   timer=setTimeout(fim,40000);a.play().catch(()=>{if(audioAtual===a){audioAtual=null;falando=false;falar(ev.texto,cb)}});return}catch(e){}}
 falar(ev.texto,cb)}
const calarTudo=()=>{if(audioAtual){try{audioAtual.pause()}catch(e){}audioAtual=null}calar()};

window.AURA={risada,risadaTexto:()=>um(RISADAS),paraFala,chamou,perguntaDe,responder,falar,tocar,publicar,calar:calarTudo,fontes,temServidor,get falando(){return falando},_N:N};

/* ================= sala do protótipo (index.html) ================= */
if(!document.getElementById('view')||typeof render!=='function')return;
const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
const A={logs:{},ouvindo:false,negado:false,cam:false,camAuto:true,interim:'',rec:null,estado:'pronta',ultimo:null,sala:null,poll:null,servidor:null,voz:null,video:'',videoEstado:'',ultimoConcordou:0};
const relogio=()=>{const d=new Date();return String(d.getHours()).padStart(2,'0')+':'+String(d.getMinutes()).padStart(2,'0')};
const convidado=()=>!!(typeof S!=='undefined'&&S.guest);
const naSala=()=>typeof S!=='undefined'&&S.tela==='live'&&!(typeof L!=='undefined'&&L.fim);
const salaAtual=()=>typeof L!=='undefined'&&L.setor?L.setor:'geral';
const micLigado=()=>typeof L==='undefined'||L.mic!==false;
const log=()=>A.logs[salaAtual()]||(A.logs[salaAtual()]=[]);
function eu(){try{if(S.guest)return S.guest.nome;return (typeof DB!=='undefined'&&DB.me&&DB.me.nome)||'Você'}catch(e){return'Você'}}
const vistos=new Set();

/* alguém da sala perguntou: monta a resposta, manda para o servidor (que avisa todos) e toca */
/* o que já foi falado na sala: a transcrição de exemplo da reunião + o que o microfone ouviu agora */
function transcricaoSala(){
 const base=typeof TRANS!=='undefined'&&typeof TRECHOS!=='undefined'?TRANS.map(([ts])=>TRECHOS[ts]?{quem:TRECHOS[ts][0],txt:TRECHOS[ts][2]}:null).filter(Boolean):[];
 return base.concat(log().filter(x=>x.fala).map(x=>({quem:x.quem,txt:x.txt})))}
async function perguntar(txt,quem){
 const r=responder(txt,{convidado:convidado(),quem:quem||eu(),transcricao:transcricaoSala()});
 if(r.acao)mudarCamera(r.acao==='ligar');
 await falarParaSala({sala:salaAtual(),quem:quem||eu(),pergunta:txt,texto:r.texto,refs:r.refs.map(x=>({id:x.id,t:x.t,quem:x.quem,pz:x.pz,st:x.st,asId:x.asId,ts:x.ts}))});return r}
/* como uma pessoa na sala: quando o pessoal ri, ela ri junto (no máximo uma vez a cada 45 s) */
function rirJunto(){if(A.estado!=='pronta'||Date.now()-(A.riso||0)<45000)return;A.riso=Date.now();falarParaSala({sala:salaAtual(),quem:eu(),pergunta:'',texto:AURA.risadaTexto(),refs:[],reacao:1})}
async function falarParaSala(ev){
 ev.fala=paraFala(ev.texto);
 /* ela mesma liga a câmera quando vai falar (dá para desligar isso no menu dela) */
 if(A.camAuto&&!A.cam)mudarCamera(true);
 definirEstado(ev.reacao&&ehRisada(ev.texto)?'rindo':'pensando');pausar();atualizar();
 const pub=await publicar(ev);
 const final=pub&&pub.id?pub:{...ev,hora:relogio(),local:1};
 if(pub&&pub.id){vistos.add(pub.id);A.servidor=true;A.voz=pub.voz}else if(temServidor())A.servidor=false;
 receber(final)}
function receber(ev){
 const l=A.logs[ev.sala]||(A.logs[ev.sala]=[]);
 if(ev.tipo==='camera'){if(ev.sala===salaAtual()){A.cam=!!ev.ligada;A.camAuto=ev.auto!==false;atualizar()}return}
 if(ev.tipo==='fala'){l.push({quem:ev.quem||'Alguém',txt:ev.txt,hora:ev.hora||relogio(),fala:1});atualizar(true);return}
 if(ev.pergunta)l.push({quem:ev.quem||'Alguém',txt:ev.pergunta,hora:ev.hora||relogio(),pergunta:1});
 l.push({quem:'AURA',reacao:!ev.pergunta,txt:ev.texto,hora:ev.hora||relogio(),aura:1,refs:ev.refs||[]});
 if(ev.sala!==salaAtual()||!naSala()){atualizar();return}
 tocar(ev,{onInicio:()=>{definirEstado(ev.reacao&&ehRisada(ev.texto)?'rindo':'falando');pausar();atualizar()},onFim:()=>{definirEstado('pronta');retomar();atualizar()}});
 atualizar(true)}

/* quem está na mesma sala recebe as respostas pedidas pelos outros */
async function puxar(){
 if(!naSala()){clearInterval(A.poll);A.poll=null;A.sala=null;return}
 const sala=salaAtual();if(sala!==A.sala){A.sala=sala;A.ultimo=null}
 try{const r=await fetch(`api/aura/eventos?sala=${encodeURIComponent(sala)}${A.ultimo!=null?'&desde='+A.ultimo:''}`,{cache:'no-store'});if(!r.ok)throw 0;const j=await r.json();
  const antes=A.servidor;A.servidor=true;if(j.voz)A.voz=j.voz;
  if(A.ultimo==null&&j.camera){A.cam=!!j.camera.ligada;A.camAuto=j.camera.auto!==false;atualizar()}
  if(A.ultimo!=null)for(const ev of j.eventos||[]){if(!vistos.has(ev.id)){vistos.add(ev.id);receber(ev)}}
  A.ultimo=j.ultimo;if(antes!==true)atualizar()}
 catch(e){if(A.servidor!==false){A.servidor=false;atualizar()}}}
function vigiar(){if(!naSala()||A.poll||!temServidor())return;puxar();A.poll=setInterval(puxar,1500)}

/* tudo o que a pessoa fala entra na transcrição da sala (e vai para os outros pelo servidor) */
async function registrarFala(txt){
 const ev={tipo:'fala',sala:salaAtual(),quem:eu(),txt,hora:relogio()};
 if(temServidor()&&A.servidor!==false){try{const r=await fetch('api/sala/fala',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(ev)});
  if(r.ok){const j=await r.json();if(j.id){vistos.add(j.id);receber(j);return}}}catch(e){}}
 receber(ev)}
/* como a Alexa: a AURA ouve o tempo todo enquanto o microfone da pessoa estiver ligado na sala */
function ligar(){
 if(!SR||A.ouvindo)return;
 const r=new SR();r.lang='pt-BR';r.continuous=true;r.interimResults=true;A.rec=r;A.ouvindo=true;A.negado=false;
 r.onresult=e=>{let inter='';for(let i=e.resultIndex;i<e.results.length;i++){const res=e.results[i],t=res[0].transcript.trim();if(!t)continue;
   if(res.isFinal){const f=t.charAt(0).toUpperCase()+t.slice(1);if(chamou(t)){if(A.estado==='pronta')perguntar(f,eu())}else{registrarFala(f);if(risada(t))rirJunto()}}else inter+=t+' '}
  A.interim=inter.trim();status();if(A.interim&&A.estado==='pronta'&&A.cam&&Date.now()-A.ultimoConcordou>14000){A.ultimoConcordou=Date.now();trocarVideo('10-gesto-de-cabeca-concordando')}};
 r.onerror=e=>{if(e.error==='not-allowed'||e.error==='service-not-allowed'){A.ouvindo=false;A.negado=true;toast2('Libere o microfone no navegador para a AURA ouvir');atualizar()}};
 r.onend=()=>{if(A.rec===r&&A.ouvindo&&A.estado==='pronta')setTimeout(()=>{if(A.rec===r&&A.ouvindo){try{r.start()}catch(e){}}},250)};
 try{r.start()}catch(e){}atualizar()}
function desligar(){if(!A.ouvindo)return;A.ouvindo=false;const r=A.rec;A.rec=null;try{r&&r.stop()}catch(e){}A.interim='';atualizar()}
function sincronizar(){const quer=naSala()&&micLigado()&&!!SR&&!A.negado;if(quer&&!A.ouvindo)ligar();else if(!quer&&A.ouvindo)desligar()}
/* enquanto a AURA fala, ninguém da sala transcreve (senão ela ouviria a própria voz) */
function pausar(){if(A.rec&&A.ouvindo){try{A.rec.stop()}catch(e){}}}
function retomar(){if(A.rec&&A.ouvindo&&micLigado()){try{A.rec.start()}catch(e){}}}
function toast2(m){if(typeof toast==='function')toast(m)}

/* ===== câmera da AURA: vídeos humanoides por estado (a foto animada fica como reserva) =====
   Ela se comporta como uma participante: mutada ouvindo, concordando e se distraindo de leve;
   pensando/anotando enquanto procura a resposta; falando e explicando quando desmuta; rindo junto.
   Os clipes são mudos (a voz continua sendo a do servidor/navegador) e trocam com crossfade. */
const CLIPES={
 ouvindo:['01-neutro-ouvindo','07-sorriso-doce-boca-fechada','10-gesto-de-cabeca-concordando'],
 distraida:['02-mexendo-no-cabelo','04-virando-o-pescoco-perfil-3-4','09-virando-o-pescoco-esquerda','11-sorrindo-de-canto'],
 pensando:['06-pensativa-tomando-nota','12-escrevendo-sintese'],
 falando:['03-falando-sorriso-leve','08-falando-explicando'],
 rindo:['05-rindo-divertida']};
const ehRisada=t=>/^(ha|he|ra)/.test(N(t).trim())&&risada(t);
let videoWrap=null,videoEls=[],videoAtivo=0,videoTimer=null;
function criarVideos(){
 if(videoWrap)return videoWrap;
 videoWrap=document.createElement('div');videoWrap.className='aura-videos';videoWrap.dataset.clipe='';
 videoEls=[0,1].map(()=>{const v=document.createElement('video');
  v.className='aura-cam aura-video';v.muted=true;v.defaultMuted=true;v.autoplay=true;v.playsInline=true;v.loop=true;v.preload='auto';
  v.setAttribute('muted','');v.setAttribute('playsinline','');v.setAttribute('autoplay','');
  v.poster='aura/aura-foto.jpg';v.setAttribute('aria-label','Câmera da AURA');
  v.addEventListener('error',()=>{if(v.classList.contains('ativa'))videoWrap.classList.add('sem-video')});
  videoWrap.appendChild(v);return v});
 return videoWrap}
function montarVideos(){
 criarVideos();
 const slot=document.querySelector('.tile.ai .aura-video-slot');
 if(!slot)return false;
 if(videoWrap.parentNode!==slot)slot.prepend(videoWrap);
 return true}
const categoriaVideo=()=>A.estado==='pensando'?'pensando':A.estado==='falando'?'falando':A.estado==='rindo'?'rindo':'ouvindo';
function escolherVideo(){
 const cat=categoriaVideo();
 let lista=CLIPES[cat];
 if(cat==='ouvindo')lista=A.interim?['10-gesto-de-cabeca-concordando','01-neutro-ouvindo']:(Math.random()<0.18?CLIPES.distraida:CLIPES.ouvindo);
 const opcoes=lista.filter(x=>x!==A.video);
 return um(opcoes.length?opcoes:lista)}
function trocarVideo(nome){
 if(!nome||!A.cam)return;
 montarVideos();A.video=nome;A.videoEstado=categoriaVideo();videoWrap.dataset.clipe=nome;
 const atual=videoEls[videoAtivo],proximo=videoEls[1-videoAtivo];
 if(proximo.dataset.clipe!==nome){proximo.dataset.clipe=nome;proximo.src='aura/videos/'+nome+'.mp4';proximo.load()}
 /* mostra já (poster/primeiro quadro) e toca: esperar o canplay deixava o quadro escuro
    quando a sala redesenhava e o carregamento era interrompido ao mover o elemento */
 let ativado=false;
 const ativar=()=>{if(ativado||A.video!==nome)return;ativado=true;
  proximo.classList.add('ativa');atual.classList.remove('ativa');videoAtivo=1-videoAtivo;
  videoWrap.classList.remove('sem-video');
  setTimeout(()=>{if(!atual.classList.contains('ativa'))atual.pause()},550)};
 const tocarVideo=()=>{if(A.video!==nome||!A.cam)return;proximo.muted=true;
  const pr=proximo.play();if(pr&&pr.catch)pr.catch(()=>{})};
 ativar();tocarVideo();
 proximo.addEventListener('canplay',tocarVideo,{once:true});
 proximo.addEventListener('loadeddata',tocarVideo,{once:true});
 [800,2000,4000].forEach(ms=>setTimeout(()=>{if(A.video!==nome||!A.cam)return;
  if(proximo.paused){if(proximo.readyState===0)proximo.load();tocarVideo()}},ms))}
function agendarVideo(){
 clearTimeout(videoTimer);videoTimer=null;
 if(!A.cam||!naSala()||A.estado==='rindo')return;
 const espera=A.estado==='falando'?5200:A.estado==='pensando'?6500:8000+Math.random()*5000;
 videoTimer=setTimeout(()=>{videoTimer=null;if(A.cam&&naSala()){trocarVideo(escolherVideo());agendarVideo()}},espera)}
function sincronizarVideo(){
 if(!A.cam||!naSala()){clearTimeout(videoTimer);videoTimer=null;videoEls.forEach(v=>v.pause());return}
 if(!montarVideos())return;
 const cat=categoriaVideo();
 if(A.videoEstado!==cat||!A.video){trocarVideo(escolherVideo());agendarVideo()}
 else{const ativo=videoEls[videoAtivo];
  if(ativo&&ativo.dataset.clipe!==A.video)trocarVideo(A.video);
  else if(ativo){ativo.classList.add('ativa');videoWrap.classList.remove('sem-video');
   if(ativo.paused){ativo.muted=true;const pr=ativo.play();if(pr&&pr.catch)pr.catch(()=>{})}}
  if(!videoTimer)agendarVideo()}}
function definirEstado(novo){A.estado=novo;sincronizarVideo()}
/* desligada por alguém, ela não liga de novo sozinha (até ligarem de novo ou marcarem no menu) */
async function mudarCamera(ligada){
 A.cam=!!ligada;if(!ligada)A.camAuto=false;atualizar();
 enviarCamera()}
async function enviarCamera(){
 if(temServidor()&&A.servidor!==false){try{await fetch('api/sala/camera',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({sala:salaAtual(),ligada:A.cam,auto:A.camAuto})})}catch(e){}}}
function menu(){if(typeof openModal!=='function')return;
 openModal(`<div class="mh"><b>AURA</b><button class="xb" onclick="closeModal()" aria-label="Fechar">${typeof ic==='function'?ic('x',16):'×'}</button></div><div class="aura-mfoto"><img src="aura/aura-foto.jpg" alt="Foto da AURA"></div><p class="mnote">A IA da reunião. O microfone dela fica fechado e abre só para responder. A câmera vale para todos da sala.</p>
  <label class="aura-chk"><input type="checkbox" ${A.camAuto?'checked':''} onchange="AURA._auto(this.checked)"> Ligar a câmera sozinha quando for falar</label>
  <div class="mact col2"><button class="btnp" onclick="AURA._cam(${!A.cam});closeModal()">${A.cam?'Desligar a câmera da AURA':'Ligar a câmera da AURA'}</button><button class="btng" onclick="closeModal()">Fechar</button></div>`)}
const FOTO=new Image();FOTO.src='aura/aura-rosto.jpg';
/* pontos do rosto na foto (640 x 480) */
const ROSTO={olhos:[[256,217],[375,212]],olhoRx:31,olhoRy:13,boca:[320,337],bocaRx:50,queixo:[320,398]};
let piscaAte=0,proxPisca=0,ctxAudio=null,analisador=null,dadosAudio=null,anim=null;
/* volume da voz agora (0 a 1): do áudio do servidor; com a voz do navegador, sílabas simuladas */
function volume(t){
 if(!falando)return 0;
 if(analisador&&audioAtual){analisador.getByteTimeDomainData(dadosAudio);let m=0;for(const v of dadosAudio)m=Math.max(m,Math.abs(v-128));return Math.min(1,m/40)}
 const sil=Math.max(0,Math.sin(t/1000*2*Math.PI*4.2))*(0.55+0.45*Math.sin(t/1000*2*Math.PI*1.3+1));return Math.min(1,sil*1.1)}
function ligarAnalisador(a){try{ctxAudio=ctxAudio||new (window.AudioContext||window.webkitAudioContext)();const src=ctxAudio.createMediaElementSource(a);analisador=ctxAudio.createAnalyser();analisador.fftSize=512;dadosAudio=new Uint8Array(analisador.fftSize);src.connect(analisador);analisador.connect(ctxAudio.destination);if(ctxAudio.state==='suspended')ctxAudio.resume()}catch(e){analisador=null}}
let bocaSuave=0;
function desenhar(c,t){
 const g=c.getContext('2d'),W=640,H=480;if(!FOTO.complete||!FOTO.naturalWidth)return;
 const v=volume(t);bocaSuave+=(v-bocaSuave)*0.45;const fala=falando?1:0;
 /* cabeça: respira e mexe de leve; falando, acena um pouco */
 const rot=(Math.sin(t/2300)*0.8+Math.sin(t/1370)*0.4+fala*Math.sin(t/430)*0.6)*Math.PI/180;
 const dx=Math.sin(t/1900)*3,dy=Math.sin(t/2700)*2+fala*bocaSuave*3,esc=1.04+Math.sin(t/1600)*0.004;
 g.save();g.clearRect(0,0,W,H);g.translate(W/2+dx,H/2+dy);g.rotate(rot);g.scale(esc,esc);g.translate(-W/2,-H/2);
 g.drawImage(FOTO,0,0,W,H);
 /* boca: o queixo desce com a voz (bordas suaves) e aparece o escuro da boca entre os dentes */
 const d=bocaSuave*10;
 if(d>0.6)queixo(g,d);
 /* piscar: a cada 2,5 a 6 s, como gente */
 if(t>proxPisca){piscaAte=t+140;proxPisca=t+2500+Math.random()*3500}
 const p=t<piscaAte?Math.sin((1-(piscaAte-t)/140)*Math.PI):0;
 if(p>0.05)ROSTO.olhos.forEach(([x,y])=>palpebra(g,x,y,p));
 g.restore()}
let qxCv=null;
function queixo(g,d){
 const [bx,by]=ROSTO.boca,topo=by+3,rx=115,alt=130,w=rx*2;
 g.save();g.fillStyle='rgb(52,20,22)';g.beginPath();g.ellipse(bx,topo+d*0.5,ROSTO.bocaRx*0.62,d*0.55+0.5,0,0,Math.PI*2);g.fill();g.restore();
 const c=qxCv||(qxCv=document.createElement('canvas'));c.width=w;c.height=alt;const o=c.getContext('2d');
 o.drawImage(FOTO,bx-rx,topo,w,alt,0,0,w,alt);
 o.globalCompositeOperation='destination-in';o.save();o.scale(1,alt/rx);const gr=o.createRadialGradient(rx,0,0,rx,0,rx);gr.addColorStop(0.55,'rgba(0,0,0,1)');gr.addColorStop(1,'rgba(0,0,0,0)');o.fillStyle=gr;o.fillRect(0,0,w,rx);o.restore();
 g.drawImage(c,bx-rx,topo+d)}
/* pálpebra: a pele entre o olho e a sobrancelha desce sobre o olho, com bordas suaves */
let palCv=null;
function palpebra(g,x,y,p){
 const rx=ROSTO.olhoRx+5,ry=ROSTO.olhoRy+4,w=rx*2,h=ry*2,desce=Math.max(2,h*p);
 const c=palCv||(palCv=document.createElement('canvas'));c.width=w;c.height=h;const o=c.getContext('2d');
 o.filter="blur(3px)";o.drawImage(FOTO,x-rx-4,y-ry-15,w+8,9,-4,-3,w+8,desce+3);o.filter="none";
 o.globalCompositeOperation='destination-in';o.save();o.scale(1,ry/rx);const gr=o.createRadialGradient(rx,rx,0,rx,rx,rx);gr.addColorStop(0.7,'rgba(0,0,0,1)');gr.addColorStop(1,'rgba(0,0,0,0)');o.fillStyle=gr;o.fillRect(0,0,w,w);o.restore();
 g.drawImage(c,x-rx,y-ry);
 /* cílios: linha fina e curva quando o olho fecha */
 if(p>0.6){g.save();g.globalAlpha=(p-0.6)/0.4*0.55;g.strokeStyle='rgb(62,42,34)';g.lineWidth=2;g.lineCap='round';g.beginPath();g.ellipse(x,y-ry+desce-7,rx*0.72,4,0,0.18*Math.PI,0.82*Math.PI);g.stroke();g.restore()}}
function animar(){if(anim)return;const passo=t=>{const cs=document.querySelectorAll('canvas.aura-cam');if(!cs.length||!naSala()){anim=null;return}cs.forEach(c=>desenhar(c,t));anim=requestAnimationFrame(passo)};anim=requestAnimationFrame(passo)}
window.AURA.desenharQuadro=(c,t)=>desenhar(c,t);window.AURA._rosto=ROSTO;

function chip(x){const pz=x.st==='concluida'?'concluída':x.pz?'prazo '+x.pz.slice(8,10)+'/'+x.pz.slice(5,7):'sem prazo';
 return `<span class="aura-rw"><button class="aura-ref" ${x.asId?`onclick="AURA._abrir('${escH(x.asId)}')"`:''} title="Abrir o assunto da tarefa"><b>${escH(x.id)}</b><span>${escH(x.t)}</span><small>${escH(x.quem||'sem responsável')} · ${pz}</small></button>${x.ts&&/^\d\d:\d\d:\d\d$/.test(x.ts)&&typeof trecho==='function'?`<button class="lnk" onclick="trecho('${escH(x.ts)}')">${escH(x.ts)}</button>`:''}</span>`}
function txtStatus(){return A.estado==='rindo'?'rindo com vocês…':A.estado==='falando'?'falando para todos da sala…':A.estado==='pensando'?'procurando…':A.ouvindo?(A.interim?'ouvindo: “'+A.interim+'”':'ouvindo o tempo todo'):!SR?'este navegador não ouve (use Chrome ou Edge)':A.negado?'sem permissão do microfone':!micLigado()?'seu microfone está desligado':'ligando o microfone…'}
function status(){document.querySelectorAll('.aura-st').forEach(e=>e.textContent=txtStatus())}
function quemOuve(){return A.servidor===false||!temServidor()?'Prévia sem servidor: só você ouve. No site no ar, todos da sala ouvem.':'Todos da sala ouvem a resposta'+({gemini:' · voz Gemini',edge:' · voz natural',piper:' · voz Piper'}[A.voz]||'')}
/* bloco no topo da aba "Agora" do painel da IA */
function agoraHtml(){
 const l=log(),r=[...l].reverse().find(x=>x.aura&&!x.reacao),q=r?l[l.indexOf(r)-1]:null;
 return `<section class="aisec aura-box ${A.estado==='falando'||A.estado==='rindo'?'fala':''}"><h4><span class="aura-eq"><i></i><i></i><i></i></span>AURA <span class="aura-st" aria-live="polite">${escH(txtStatus())}</span></h4>
  ${r?`<div class="aura-q"><b>${escH(q?q.quem:'')}</b> ${escH(q?q.txt:'')}</div><p class="aura-a">${escH(r.txt)}</p>${r.refs&&r.refs.length?`<div class="aura-refs"><small class="mut">Tarefas usadas na resposta</small>${r.refs.map(chip).join('')}</div>`:''}`
   :`<p class="aura-hint">A AURA ouve a reunião o tempo todo. Chame pelo nome: <i>“Bom dia, AURA!”</i>, <i>“AURA, o que foi decidido?”</i> ou <i>“AURA, qual o prazo definido para entender o motivo do atraso do iFood?”</i></p>`}
  <div class="aibtns">${A.estado==='falando'?'<button class="bt" onclick="AURA._calar()">Parar a fala</button>':''}${A.negado?'<button class="bt pri" onclick="AURA._ouvir()">Permitir microfone</button>':''}<button class="bt gh" onclick="AURA._exemplo()">Exemplo</button></div>
  <small class="mut">${quemOuve()}</small></section>`}
/* perguntas e respostas da AURA no fim da aba "Transcrição" */
function transHtml(){return log().map(x=>x.fala?`<li><div class="trm"><b>${escH(x.quem)}</b><span class="hr">${x.hora}</span></div><p>${escH(x.txt)}</p></li>`:x.aura?`<li class="aura-li"><div class="trm"><b class="aura-n">AURA</b><span class="hr">${x.hora}</span><span class="tg aura">${x.reacao?'riu junto':'respondeu em voz'}</span></div><p>${escH(x.txt)}</p>${x.refs&&x.refs.length?`<div class="aura-refs">${x.refs.map(chip).join('')}</div>`:''}</li>`
  :`<li><div class="trm"><b>${escH(x.quem)}</b><span class="hr">${x.hora}</span><span class="tg aq">pergunta à AURA</span></div><p>${escH(x.txt)}</p></li>`).join('')}
/* redesenha só o painel da IA e o quadro da AURA (sem mexer no resto da tela) */
function atualizar(novo){
 if(!naSala())return;
 /* a AURA aparece como participante: microfone fechado, e aberto só enquanto fala.
    Com a câmera ligada, atualiza o quadro no lugar: trocar o HTML inteiro movia o
    elemento de vídeo de nó e o navegador pausava/interrompia o carregamento do clipe. */
 document.querySelectorAll('.tile.ai').forEach(t=>{
  if(A.cam&&t.querySelector('.aura-video-slot')){
   t.classList.toggle('fala',falando);t.classList.toggle('talk',falando);t.classList.add('cam');
   const nm=t.querySelector('.tname');
   if(nm)nm.innerHTML=(falando?'<i class="tspk"><b></b><b></b><b></b></i>':`<i class="tmute" title="Microfone fechado">${typeof ic==='function'?ic('micoff',11):''}</i>`)+'AURA';
  }else if(typeof aiTile==='function')t.outerHTML=aiTile()});
 if(A.cam){sincronizarVideo();animar();const t=performance.now();document.querySelectorAll('canvas.aura-cam').forEach(c=>desenhar(c,t))}else sincronizarVideo()
 if(typeof sideBar==='function'&&document.querySelector('.vaura'))try{sideBar()}catch(e){}
 const p=document.querySelector('.aipan');
 if(p&&typeof aiPanel==='function'){const y=p.querySelector('.aibody')?p.querySelector('.aibody').scrollTop:0;p.outerHTML=aiPanel();const b=document.querySelector('.aipan .aibody');
  if(b)b.scrollTop=novo&&S.aitab==='trans'?b.scrollHeight:y}
}
window.AURA.agoraHtml=agoraHtml;Object.defineProperty(window.AURA,'camera',{get:()=>A.cam});window.AURA._menu=menu;window.AURA._cam=v=>mudarCamera(v);window.AURA._auto=v=>{A.camAuto=!!v;enviarCamera()};window.AURA.transHtml=transHtml;
window.AURA._ouvir=()=>{A.negado=false;ligar()};window.AURA._exemplo=()=>{if(A.estado==='pronta')perguntar('AURA, qual o prazo definido para entender o motivo do atraso do iFood?',eu())};
window.AURA._calar=()=>{calarTudo();definirEstado('pronta');retomar();atualizar()};
window.AURA._abrir=id=>{if(!convidado()&&typeof openAs==='function')openAs(id)};
window.AURA._estado=A;window.AURA._ligarAnalisador=ligarAnalisador;window.AURA._clipes=CLIPES;window.AURA._trocarVideo=trocarVideo;Object.defineProperty(window.AURA,'videoAtual',{get:()=>A.video});
const css=document.createElement('style');css.textContent=`
.tile.ai canvas.aura-cam{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;background:#2a2420}
.tile.ai .aura-video-slot{position:absolute;inset:0;display:block}
.tile.ai .aura-videos{position:absolute;inset:0;z-index:1}
.tile.ai .tname{z-index:2}
.tile.ai .aura-videos.sem-video{display:none}
.tile.ai video.aura-video{display:block;transform:none;position:absolute;inset:0;width:100%;height:100%;object-fit:cover;opacity:0;transition:opacity .45s ease}
.tile.ai video.aura-video.ativa{opacity:1}
.tile.ai.cam{background:#2a2420}
.aura-mfoto{display:flex;justify-content:center;margin:4px 0 8px}.aura-mfoto img{width:120px;height:120px;object-fit:cover;object-position:50% 25%;border-radius:50%}
.aura-chk{display:flex;gap:8px;align-items:center;font-size:14px;margin:6px 0 10px}
.aura-box{background:#16120F;border:1px solid #3A2418;border-radius:8px;padding:10px 12px;margin-top:10px}
.aura-box h4{display:flex;align-items:center;gap:6px;color:#F0A47F}.aura-st{font-weight:400;text-transform:none;letter-spacing:0;color:#8B8D98;margin-left:auto;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:62%}
.aura-eq{display:inline-flex;gap:2px;align-items:center;height:12px}.aura-eq i{width:2px;height:4px;border-radius:1px;background:var(--cl,#F0642F)}
.aura-box.fala .aura-eq i,.tile.ai.fala .airing span{animation:auraw .7s ease-in-out infinite}.aura-box.fala .aura-eq i:nth-child(2){animation-delay:.15s}.aura-box.fala .aura-eq i:nth-child(3){animation-delay:.3s}
@keyframes auraw{50%{height:12px}}
.tile.ai.fala{border-color:var(--cl,#F0642F);box-shadow:0 0 0 1px var(--cl,#F0642F),0 0 18px rgba(240,100,47,.35)}
.tile.ai.fala .airing span{animation:aurap 1s ease-in-out infinite}@keyframes aurap{50%{transform:scale(1.15)}}
.aura-q{font-size:12.5px;color:#A1A1AA;line-height:1.4}.aura-q b{color:#E4E4E7;font-weight:600}
.aura-box .aura-a{font-size:14px;color:#F4F4F5}
.aura-hint{font-size:13px!important;color:#A1A1AA!important}.aura-hint i{color:#E4E4E7}
.aura-refs{display:flex;flex-direction:column;gap:6px;margin-top:4px}
.aura-rw{display:flex;align-items:center;gap:8px}
.aura-ref{flex:1;min-width:0;display:flex;flex-direction:column;align-items:flex-start;text-align:left;gap:1px;background:#1A1C22;border:1px solid #2E3139;border-radius:6px;padding:6px 8px;color:#E4E4E7;cursor:pointer;font:inherit}
.aura-ref b{font-size:10.5px;color:#F0A47F;font-weight:600}.aura-ref span{font-size:12.5px}.aura-ref small{font-size:11px;color:#8B8D98}
.trl .hr{font-size:11px;color:#71717A}.tg.aura{background:#2A1A12;color:#F0A47F}.tg.aq{background:#1E2233;color:#A5B4FC}
.trl li.aura-li{background:#16120F;border:1px solid #3A2418;border-radius:8px;padding:8px 10px}.aura-n{color:#F0A47F!important}.trl li.aura-li p{color:#F4F4F5}
`;document.head.appendChild(css);
/* entra na sala: começa a receber as respostas da AURA pedidas por qualquer pessoa da sala */
new MutationObserver(()=>{if(naSala())vigiar();sincronizar();if(A.cam){sincronizarVideo();animar()}}).observe(document.getElementById('view'),{childList:true});vigiar();sincronizar();
})();
