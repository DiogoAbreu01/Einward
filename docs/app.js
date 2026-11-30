'use strict';
const PRODUCTS=[
{id:'developer',name:'Developer',color:'#78B7FF',glyph:'</>',desc:'Código, funções e testes verificáveis.',goal:'Implemente uma função Python que retorne o dobro de x.',output:'def dobro(x):\n    return x * 2',note:'Três casos aritméticos aprovados.'},
{id:'research',name:'Research',color:'#B8A6FF',glyph:'◉',desc:'Metodologia, planos e evidências.',goal:'Classifique um estudo em que voluntários escolheram o tratamento sem sorteio.',output:'{\n  "desenho": "observacional",\n  "randomizado": false,\n  "causalidade_comprovada": false\n}',note:'Classificação metodológica do cenário sintético.'},
{id:'business',name:'Business',color:'#F5C97A',glyph:'↗',desc:'Estratégia, custos e margem bruta.',goal:'Custo de R$ 40, preço de R$ 100, cinco unidades, sem outros custos.',output:'{\n  "receita": 500,\n  "custo_total": 200,\n  "lucro_bruto": 300,\n  "margem_percentual": 60\n}',note:'Calculadora determinística, não estimativa da IA.'},
{id:'creator',name:'Creator',color:'#F0A6D6',glyph:'✳',desc:'Textos e criação com critérios de entrega.',goal:'Crie um slogan de até oito palavras com a palavra privacidade.',output:'Sua privacidade é nossa prioridade.',note:'Formato de texto puro e limite de palavras aprovados.'},
{id:'auditor',name:'Auditor',color:'#86D7B4',glyph:'✓',desc:'Revisão, diagnósticos e conformidade de formato.',goal:'Identifique o erro de sintaxe no arquivo Python sintético.',output:'{\n  "sintaxe_valida": false,\n  "linha": 2\n}',note:'Diagnóstico estático, não certificação de segurança.'},
{id:'data',name:'Data',color:'#76DCE9',glyph:'▤',desc:'Dados tabulares, agregações e exportação.',goal:'Calcule as estatísticas da coluna com valores 2, 4, 6, 8.',output:'{\n  "quantidade": 4,\n  "soma": 20,\n  "media": 5,\n  "minimo": 2,\n  "maximo": 8\n}',note:'Valores conferidos com resultado esperado independente.'},
{id:'universal',name:'Universal',color:'#CBD5E1',glyph:'◇',desc:'Planejamento e missões gerais.',goal:'Ordene escrever, revisar e publicar respeitando as dependências.',output:'{\n  "ordem": ["escrever", "revisar", "publicar"]\n}',note:'Ordem e nomes dos campos aprovados.'},
];
const BUNDLE={id:'all',name:'All Access',color:'#B8A6FF',glyph:'◈',desc:'Todas as equipes e colaboração em workflows.'};
function calculate(cost,price,quantity){
  if(typeof cost!=='string'||typeof price!=='string'||typeof quantity!=='string')throw Error('Valores inválidos.');
  function cents(x){if(!/^\d{1,7}(?:\.\d{1,2})?$/.test(x))throw Error('Informe até duas casas decimais.');const [a,b='']=x.split('.');const n=BigInt(a)*100n+BigInt(b.padEnd(2,'0'));if(n>100000000n)throw Error('Valor acima do limite.');return n;}
  const c=cents(cost),p=cents(price);
  if(!/^\d{1,7}$/.test(quantity)||BigInt(quantity)<1n||BigInt(quantity)>1000000n||p===0n)throw Error('Preço e quantidade devem ser positivos.');
  const q=BigInt(quantity),r=p*q,total=c*q,profit=r-total;
  return {revenue:Number(r)/100,cost:Number(total)/100,profit:Number(profit)/100,margin:Number(profit)/Number(r)*100};
}
function selected(ids){const valid=new Set(PRODUCTS.map(p=>p.id));return ids.includes('all')?PRODUCTS.map(p=>p.id):[...new Set(ids.filter(x=>valid.has(x)))];}
if(typeof module!=='undefined')module.exports={calculate,selected,PRODUCTS};
if(typeof document!=='undefined'){
  const $=id=>document.getElementById(id);
  function el(tag,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;}
  const tabs=new Map(),checks=new Map();
  function show(id){const p=PRODUCTS.find(x=>x.id===id);if(!p)return;for(const [key,b] of tabs)b.setAttribute('aria-pressed',String(key===id));$('demo-name').textContent=p.name;$('demo-goal').textContent=p.goal;$('demo-note').textContent=p.note;$('demo-output').textContent=p.output;}
  for(const p of [...PRODUCTS,BUNDLE]){
    const card=el('article',undefined,'product');card.style.setProperty('--accent',p.color);const glyph=el('span',p.glyph,'glyph');glyph.setAttribute('aria-hidden','true');card.append(glyph,el('h3',p.name),el('p',p.desc));
    const link=el('a',p.id==='all'?'Explorar equipes':'Ver exemplo','button');link.href='#demonstracao';link.addEventListener('click',()=>show(p.id==='all'?'developer':p.id));card.append(link);$('products').append(card);
    if(p.id!=='all'){const tab=el('button',p.name,'button');tab.type='button';tab.addEventListener('click',()=>show(p.id));tabs.set(p.id,tab);$('demo-tabs').append(tab);}
    const label=el('label');const input=el('input');input.type='checkbox';input.value=p.id;label.append(input,document.createTextNode(p.name));checks.set(p.id,input);$('cart-options').append(label);
    input.addEventListener('change',()=>{if(p.id==='all'){for(const [k,c] of checks)if(k!=='all'){c.checked=false;c.disabled=input.checked;}}updateCart();});
  }
  function updateCart(){const ids=selected([...checks].filter(([,v])=>v.checked).map(([k])=>k));$('cart-summary').textContent=ids.length?ids.length+' de 7 equipes selecionadas.':'Nenhuma equipe selecionada.';$('preview-order').disabled=!ids.length;$('cart-message').textContent='';return ids;}
  $('preview-order').addEventListener('click',()=>{const ids=updateCart();$('cart-message').textContent='Simulação concluída: '+PRODUCTS.filter(p=>ids.includes(p.id)).map(p=>p.name).join(', ')+'. Nenhuma compra ou licença criada.';});
  const money=new Intl.NumberFormat('pt-BR',{style:'currency',currency:'BRL'}),pct=new Intl.NumberFormat('pt-BR',{maximumFractionDigits:2});
  function calc(){const f=$('calc-form'),o=$('calc-result');o.replaceChildren();try{const r=calculate(f.elements.cost.value,f.elements.price.value,f.elements.quantity.value);for(const [label,value] of [['Receita',money.format(r.revenue)],['Custo total',money.format(r.cost)],['Lucro bruto',money.format(r.profit)],['Margem',pct.format(r.margin)+'%']]){const box=el('div');box.append(el('span',label),el('strong',value));o.append(box);}}catch(e){o.textContent=e.message;}}
  $('calc-form').addEventListener('submit',e=>{e.preventDefault();calc();});show('developer');calc();updateCart();
}
