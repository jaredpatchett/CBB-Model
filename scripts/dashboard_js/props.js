// ---- Player Props (12/2026 rebuild, Rod: "everything the CFB model has for player props ... prop history,
// matchups, last few games, down to the smallest detail"). Same layout as the CFB Props tab:
//   stat cards -> Model favorites + parlay slip -> Sort & Filter (presets) -> plays grouped by day ->
//   a Details panel per prop (projection, hit rates at the line, game log, matchup vs position,
//   line & price history, every book, try another line, why it's a play, track record).
// One row per player + stat + game: the official line if there is one, else the line with the best
// hit chance on the model's side; the other lines are counted, and listed in Details.
var PS_KEYS=['pv','pq','pmk','pdir','pmin','pmu','pdr','pbook','pgame','pmine','psort','psort2','prev'];
var PS_DEF={pv:'official',pq:'',pmk:'ALL',pdir:'all',pmin:0,pmu:0,pdr:'ALL',pbook:'ALL',pgame:'ALL',pmine:false,psort:'kickoff',psort2:'edge',prev:false};
PS_KEYS.forEach(function(k){if(S[k]==null)S[k]=PS_DEF[k];});
try{var _pp=JSON.parse(localStorage.getItem('cbb_ppreset')||'null');if(_pp)PS_KEYS.forEach(function(k){if(_pp[k]!=null)S[k]=_pp[k];});}catch(e){}
function lsGet(k,d){try{var v=JSON.parse(localStorage.getItem(k)||'null');return v==null?d:v;}catch(e){return d;}}
function lsSet(k,v){try{localStorage.setItem(k,JSON.stringify(v));}catch(e){}}
var STAT_COL={Points:'points',Rebounds:'rebounds',Assists:'assists',Threes:'threes'};
var STAT_IX={Points:4,Rebounds:5,Assists:6,Threes:7};          // index in a game-log row
var STAT_SHORT={Points:'pts',Rebounds:'reb',Assists:'ast',Threes:'3pm'};
var POSN={G:'guards',F:'forwards',C:'centers'};
var BOOKN={draftkings:'DraftKings',fanduel:'FanDuel',betmgm:'BetMGM',williamhill_us:'Caesars',espnbet:'ESPN Bet',betrivers:'BetRivers',
  fanatics:'Fanatics',bovada:'Bovada',betonlineag:'BetOnline',mybookieag:'MyBookie',ballybet:'Bally Bet',hardrockbet:'Hard Rock Bet',fliff:'Fliff'};
function bookName(b){return BOOKN[b]||b||'';}
function pkey(p){return p.player+'|'+p.prop_market+'|'+p.kickoff;}
function gkey(p){return p.home+'|'+p.away+'|'+p.kickoff;}
function amer(x){return x==null||isNaN(x)?'&ndash;':(x>0?'+':'')+Math.round(x);}
function beven(price){var p=Number(price);if(!p||isNaN(p))return null;return p>0?100/(p+100):-p/(-p+100);}
function erf(x){var s=x<0?-1:1;x=Math.abs(x);var t=1/(1+0.3275911*x);var y=1-(((((1.061405429*t-1.453152027)*t)+1.421413741)*t-0.284496736)*t+0.254829592)*t*Math.exp(-x*x);return s*y;}
function ncdf(z){return 0.5*(1+erf(z/Math.SQRT2));}
function evAt(prob,price){var p=Number(price);if(isNaN(p)||!p)return null;var pay=p>0?p/100:100/Math.abs(p);return (prob*pay-(1-prob))*100;}
function PL(p){return (D.players||{})[String(p.athleteId)]||null;}
function statVals(pl,mk,games){var ix=STAT_IX[mk];return (games||pl.g||[]).map(function(r){return r[ix];}).filter(function(v){return v!=null;});}
function hitRate(vals,line,side){var h=0,n=0;vals.forEach(function(v){if(v===line)return;n++;if(side==='over'?v>line:v<line)h++;});return {h:h,n:n,pct:n?h/n:null};}
function avg(a){return a.length?a.reduce(function(s,x){return s+x;},0)/a.length:null;}
function f1(x){return x==null||isNaN(x)?'&ndash;':(Math.round(x*10)/10).toString();}
function dvpOf(p){var e=((D.dvp||{})[p.opponent]||{})[p.pos];if(!e)return null;var v=e[STAT_COL[p.prop_market]];var n=((D.dvp||{})._n||{})[p.pos];
  if(!v||!n)return null;return {allowed:v[0],rankMost:v[1],tough:n+1-v[1],n:n,vsAvg:v[2],vsUsual:v[3],games:e.n};}
function muChip(p){if(!p.mu_letter)return '<span class="mu na" title="No matchup read (position or opponent sample too small)">&ndash;</span>';
  return '<span class="mu m'+p.mu_letter.replace('+','p')+'" title="Matchup grade '+p.mu_letter+' ('+p.mu_score+'/100) for the '+p.side+'">'+p.mu_letter+'</span>';}
// edge bucket + live track record for that kind of play (official props in the Tracker log)
function edgeBucket(e){return e<20?'10-20%':e<25?'20-25%':e<30?'25-30%':e<35?'30-35%':'35-40%';}
function liveRec(filter){var w=0,l=0,u=0;(D.tracker||[]).forEach(function(r){if(r.m!=='prop'||r.pre||!(r.r==='W'||r.r==='L')||!filter(r))return;if(r.r==='W')w++;else l++;u+=r.u||0;});
  var n=w+l;return {w:w,l:l,u:u,n:n,roi:n?u/n*100:null};}
function recLine(o){return o.n?o.w+'-'+o.l+' &middot; <span class="'+(o.u>=0?'pos':'neg')+'">'+sg(o.u,1)+'u</span> &middot; '+sg(o.roi,1)+'%':'no graded plays yet';}
// ---- rows: one per player + stat + game
function propGroups(){var by={},order=[];
  (D.props||[]).forEach(function(p,i){p._i=i;var k=pkey(p);if(!by[k]){by[k]=[];order.push(k);}by[k].push(p);});
  return order.map(function(k){var L=by[k].slice().sort(function(a,b){return (b.official-a.official)||(b.hit_prob-a.hit_prob);});
    var r=L[0];r._alts=L.slice(1);r._key=k;return r;});}
function bookPrice(p,b){var bp=(p.books||{})[b];if(!bp)return null;return p.side==='over'?bp[0]:bp[1];}
function bestBook(p){var best=null,bk=null;Object.keys(p.books||{}).forEach(function(b){var x=bookPrice(p,b);if(x==null)return;if(best==null||x>best){best=x;bk=b;}});return best==null?{price:p.price,book:p.book}:{price:best,book:bk};}
function propPass(p,F,skip){
  if(skip!=='pv'){if(F.pv==='official'&&!p.official)return false;if(F.pv==='a'&&!(p.official&&p.grade==='A'))return false;}
  if(skip!=='pmk'&&F.pmk!=='ALL'&&p.prop_market!==F.pmk)return false;
  if(skip!=='pdir'&&F.pdir!=='all'&&p.side!==F.pdir)return false;
  if(skip!=='pmin'&&F.pmin&&p.edge<F.pmin)return false;
  if(skip!=='pmu'&&F.pmu&&!(p.mu_score!=null&&p.mu_score>=F.pmu))return false;
  if(skip!=='pdr'&&F.pdr!=='ALL'){var d=dvpOf(p);if(!d)return false;var a=F.pdr.split('-'),lo=+a[0],hi=a[1]?+a[1]:1e9;if(d.tough<lo||d.tough>hi)return false;}
  if(skip!=='pbook'&&F.pbook!=='ALL'&&!(p.books||{})[F.pbook]&&p.book!==F.pbook)return false;
  if(skip!=='pgame'&&F.pgame!=='ALL'&&gkey(p)!==F.pgame)return false;
  if(skip!=='pmine'&&F.pmine&&!lsGet('cbb_pstar',{})[p._key])return false;
  if(skip!=='pq'&&F.pq){var q=F.pq.toLowerCase();if((p.player+' '+p.team+' '+p.opponent+' '+short(p.home)+' '+short(p.away)).toLowerCase().indexOf(q)<0)return false;}
  return true;}
var PSORTS=[['kickoff','Kickoff'],['grade','Play grade (A first)'],['edge','Highest edge'],['hit','Hit chance'],['roi','Track record ROI'],['matchup','Matchup grade'],['defrank','Defense rank (toughest first)'],['l10','L10 hit rate at the line'],['player','Player A-Z'],['market','Market']];
function psortVal(p,k){switch(k){case 'kickoff':return Date.parse(p.kickoff);case 'grade':return {A:0,B:1,C:2}[p.grade]+(p.official?0:3);
  case 'edge':return -p.edge;case 'hit':return -p.hit_prob;case 'matchup':return -(p.mu_score==null?-1:p.mu_score);
  case 'defrank':var d=dvpOf(p);return d?d.tough:1e9;case 'player':return p.player;case 'market':return p.prop_market;
  case 'roi':var o=liveRec(function(r){return r.pm===p.prop_market&&r.side===p.side&&edgeBucket(r.ed||0)===edgeBucket(p.edge);});return o.roi==null?1e9:-o.roi;
  case 'l10':var pl=PL(p);if(!pl)return 1e9;var hr=hitRate(statVals(pl,p.prop_market).slice(0,10),p.line,p.side);return hr.pct==null?1e9:-hr.pct;}return 0;}
function pcmp(a,b){var k1=S.psort,k2=S.psort2,rv=S.prev?-1:1;var x=psortVal(a,k1),y=psortVal(b,k1);if(x<y)return -rv;if(x>y)return rv;x=psortVal(a,k2);y=psortVal(b,k2);return x<y?-1:x>y?1:0;}
window.__ps=function(k,v){S[k]=v;S.pdet=null;render();};
window.__psq=function(v){S.pq=v;render();var e=document.getElementById('psq');if(e){e.focus();try{e.setSelectionRange(v.length,v.length);}catch(x){}}};
window.__psReset=function(){PS_KEYS.forEach(function(k){S[k]=PS_DEF[k];});S.pmsg='';render();};
window.__psSave=function(){var o={};PS_KEYS.forEach(function(k){o[k]=S[k];});lsSet('cbb_ppreset',o);S.pmsg='Preset saved';render();setTimeout(function(){S.pmsg='';render();},1800);};
window.__pstar=function(k){var s=lsGet('cbb_pstar',{});if(s[k])delete s[k];else s[k]=1;lsSet('cbb_pstar',s);render();};
window.__pdet=function(k){S.pdet=S.pdet===k?null:k;S.pwi=null;render();var e=document.getElementById('pd-'+k.replace(/[^a-z0-9]/gi,''));if(e&&S.pdet)e.scrollIntoView({block:'nearest'});};
window.__slip=function(k){var s=lsGet('cbb_slip',[]);var i=s.indexOf(k);if(i>=0)s.splice(i,1);else s.push(k);lsSet('cbb_slip',s);render();};
window.__slipClear=function(){lsSet('cbb_slip',[]);render();};
// "Try another line": recalculates in place so the box keeps its focus
window.__pwi=function(k){var r=null;propGroups().forEach(function(p){if(p._key===k)r=p;});if(!r)return;
  var el=document.getElementById('wi-out-'+k.replace(/[^a-z0-9]/gi,''));if(!el)return;
  var ln=parseFloat((document.getElementById('wi-l-'+k.replace(/[^a-z0-9]/gi,''))||{}).value),pr=parseFloat((document.getElementById('wi-p-'+k.replace(/[^a-z0-9]/gi,''))||{}).value),
    sd=(document.getElementById('wi-s-'+k.replace(/[^a-z0-9]/gi,''))||{}).value||r.side;
  el.innerHTML=whatIf(r,ln,pr,sd);};
function whatIf(r,ln,pr,side){if(isNaN(ln))return '<span class="note">Enter a line, like '+r.line+'.</span>';
  var sd=r.sd||(D.prop_sd||{})[STAT_COL[r.prop_market]]||1,po=1-ncdf((ln-r.model)/sd),ph=side==='over'?po:1-po,ev=isNaN(pr)?null:evAt(ph,pr),be=isNaN(pr)?null:beven(pr);
  var pl=PL(r),vals=pl?statVals(pl,r.prop_market):[],h5=hitRate(vals.slice(0,5),ln,side),h10=hitRate(vals.slice(0,10),ln,side),hs=hitRate(vals,ln,side);
  return '<b>'+(ph*100).toFixed(1)+'%</b> to go '+side+' '+ln+(be!=null?' &middot; needs '+(be*100).toFixed(1)+'% at '+amer(pr):'')+
    (ev!=null?' &middot; edge <b class="'+(ev>=0?'pos':'neg')+'">'+sg(ev,1)+'%</b>':' &middot; add a price to see the edge')+
    '<div class="note">At '+ln+' he has gone '+side+' in L5 '+h5.h+'/'+h5.n+', L10 '+h10.h+'/'+h10.n+', season '+hs.h+'/'+hs.n+'.</div>';}
// ---- small SVG bar chart of the last 10 games against the line
function logChart(vals,line,side){if(!vals.length)return '';var v=vals.slice(0,10).reverse(),mx=Math.max(line*1.6,Math.max.apply(null,v),1),W=300,H=90,bw=W/v.length;
  var y=function(x){return H-6-(x/mx)*(H-18);};
  var bars=v.map(function(x,i){var hit=x===line?null:(side==='over'?x>line:x<line);var c=hit==null?'var(--muted)':hit?'var(--neon)':'var(--red)';
    return '<rect x="'+(i*bw+3)+'" y="'+y(x)+'" width="'+(bw-6)+'" height="'+(H-6-y(x))+'" rx="2" fill="'+c+'" opacity=".85"></rect><text x="'+(i*bw+bw/2)+'" y="'+(y(x)-3)+'" text-anchor="middle" font-size="9" fill="var(--dim)">'+x+'</text>';}).join('');
  return '<svg viewBox="0 0 '+W+' '+H+'" class="lchart" preserveAspectRatio="none">'+bars+'<line x1="0" x2="'+W+'" y1="'+y(line)+'" y2="'+y(line)+'" stroke="var(--amber)" stroke-dasharray="4 3"></line><text x="'+(W-2)+'" y="'+(y(line)-3)+'" text-anchor="end" font-size="9" fill="var(--amber)">'+line+'</text></svg>';}
function propDetails(p){var pl=PL(p),mk=p.prop_market,ix=STAT_IX[mk],vals=pl?statVals(pl,mk):[],d=dvpOf(p),id=p._key.replace(/[^a-z0-9]/gi,'');
  var h5=hitRate(vals.slice(0,5),p.line,p.side),h10=hitRate(vals.slice(0,10),p.line,p.side),hs=hitRate(vals,p.line,p.side);
  var mins=pl?pl.g.map(function(r){return r[3];}).filter(function(x){return x!=null;}):[];
  var a5=avg(vals.slice(0,5)),a10=avg(vals.slice(0,10)),as=avg(vals),m5=avg(mins.slice(0,5)),ms=avg(mins);
  var be=beven(p.price),cell=function(l,v,s){return '<div class="pd-cell"><div class="pd-l">'+l+'</div><div class="pd-v">'+v+'</div>'+(s?'<div class="note">'+s+'</div>':'')+'</div>';};
  var hrTxt=function(o){return o.n?o.h+'/'+o.n+' <span class="note">('+Math.round(o.pct*100)+'%)</span>':'&ndash;';};
  var html='<div class="pdet" id="pd-'+id+'">';
  // 1) the number
  html+='<div class="pd-grid">'+cell('Model projection',f1(p.model)+' '+STAT_SHORT[mk],'line '+p.line+' &middot; '+(p.side==='over'?'over':'under')+' by '+f1(Math.abs(p.model-p.line)))+
    cell('Hit chance',(p.hit_prob*100).toFixed(1)+'%',be!=null?'needs '+(be*100).toFixed(1)+'% at '+amer(p.price):'')+
    cell('Edge',sg(p.edge,1)+'%',p.tier?p.tier+'% tier':'')+
    cell('Season avg',f1(as),(pl?pl.g.length:0)+' games &middot; '+f1(ms)+' min')+
    cell('Last 5 / 10',f1(a5)+' / '+f1(a10),'min L5 '+f1(m5)+(ms&&m5!=null?' ('+sg(m5-ms,1)+' vs season)':''))+
    cell('Last season',pl&&pl.prev?f1(pl.prev[STAT_COL[mk]]):'&ndash;',pl&&pl.prev?pl.prev.n+' games &middot; '+f1(pl.prev.min)+' min':'no D1 games last season')+
    cell('Per 40 / usage',f1(p.per40)+' / '+(p.usage!=null?f1(p.usage)+'%':'&ndash;'),'')+'</div>';
  // 2) hit rate at the line + chart
  html+='<div class="pd-two"><div class="panel pd-p"><h4>Hit rate at '+p.line+' ('+p.side+')</h4><table class="mini"><tr><td>Last 5</td><td class="num">'+hrTxt(h5)+'</td></tr><tr><td>Last 10</td><td class="num">'+hrTxt(h10)+'</td></tr><tr><td>Season</td><td class="num">'+hrTxt(hs)+'</td></tr>'+
    (pl&&pl.vs?'<tr><td>vs '+esc(short(p.opponent))+' last season</td><td class="num">'+pl.vs.map(function(r){return r[ix];}).join(', ')+'</td></tr>':'')+'</table>'+
    logChart(vals,p.line,p.side)+'<div class="note">Last 10 games, oldest to newest. Green = would have hit, red = missed, at today&rsquo;s line.</div></div>';
  // 3) matchup
  html+='<div class="panel pd-p"><h4>Matchup: '+esc(short(p.opponent))+' vs '+(POSN[p.pos]||'his position')+'</h4>'+(d?
    '<div class="pd-mu">'+muChip(p)+'<div><b>'+esc(short(p.opponent))+'</b> gives up <b>'+f1(d.allowed)+'</b> '+STAT_SHORT[mk]+' a game to '+POSN[p.pos]+
    ' &middot; <b>#'+d.rankMost+'</b> most of '+d.n+' ('+(d.tough<=d.n/3?'tough':d.tough>=d.n*2/3?'soft':'average')+')</div></div>'+
    '<table class="mini"><tr><td>vs D1 average for '+POSN[p.pos]+'</td><td class="num '+(d.vsAvg>0?'over':'under')+'">'+sg(d.vsAvg,0)+'%</td></tr><tr><td>vs what those offenses usually get</td><td class="num '+(d.vsUsual>0?'over':'under')+'">'+sg(d.vsUsual,0)+'%</td></tr><tr><td>Games in the sample</td><td class="num">'+d.games+'</td></tr></table>'+
    '<div class="note">'+(p.side==='under'?(d.tough<=d.n/3?'A tough spot for '+POSN[p.pos]+': good for the under.':d.tough>=d.n*2/3?'A soft spot for '+POSN[p.pos]+': works against the under.':'An average spot.'):(d.tough>=d.n*2/3?'A soft spot for '+POSN[p.pos]+': good for the over.':d.tough<=d.n/3?'A tough spot: works against the over.':'An average spot.'))+'</div>'
    :'<div class="note">No position read yet for this matchup (too few games or no position on file). Overall defense: '+esc(p.matchup||'')+'.</div>')+'</div></div>';
  // 4) game log
  if(pl&&pl.g.length){html+='<div class="panel pd-p"><h4>Game log</h4><div class="tscroll"><table class="mini glog"><tr><th>Date</th><th>Opp</th><th class="num">Min</th><th class="num">Pts</th><th class="num">Reb</th><th class="num">Ast</th><th class="num">3PM</th><th class="num">3PA</th></tr>'+
    pl.g.slice(0,S.pglog?40:10).map(function(r){var v=r[ix],hit=v==null||v===p.line?'':(p.side==='over'?v>p.line:v<p.line)?'hit':'miss';
      return '<tr><td>'+esc(String(r[0]).slice(5).replace('-','/'))+(r[9]?'':' <span class="note">bench</span>')+'</td><td>'+(r[2]?'vs ':'@ ')+esc(r[1]||'')+'</td><td class="num">'+f1(r[3])+'</td>'+
      [4,5,6,7,8].map(function(j){return '<td class="num'+(j===ix?' '+hit:'')+'">'+(r[j]==null?'&ndash;':r[j])+'</td>';}).join('')+'</tr>';}).join('')+'</table></div>'+
    (pl.g.length>10?'<button class="tab sm" onclick="window.__set(&quot;pglog&quot;,'+(S.pglog?'false':'true')+')">'+(S.pglog?'Last 10 only':'All '+pl.g.length+' games')+'</button>':'')+'</div>';}
  // 5) line & price history, every book, other lines
  var hist=(D.prop_hist||{})[p._key]||[];
  var hl=hist.filter(function(h){return h[1]===p.line;});
  var first=hist.length?hist[0]:null,moves='';
  if(first&&first[1]!==p.line)moves='Line moved from '+first[1]+' to '+p.line+' since the model first priced it'+((p.side==='under'?p.line<first[1]:p.line>first[1])?' (against this bet).':' (toward this bet).');
  html+='<div class="pd-two"><div class="panel pd-p"><h4>Line &amp; price history</h4>'+(hist.length?'<div class="tscroll" style="max-height:190px"><table class="mini"><tr><th>Seen</th><th class="num">Line</th><th class="num">Over</th><th class="num">Under</th><th>Book</th></tr>'+
    hist.slice(-25).reverse().map(function(h){return '<tr'+(h[1]===p.line?'':' class="dim"')+'><td>'+kick(h[0]+':00Z')+'</td><td class="num">'+h[1]+'</td><td class="num">'+amer(h[2])+'</td><td class="num">'+amer(h[3])+'</td><td>'+esc(bookName(h[4]))+'</td></tr>';}).join('')+'</table></div>'+
    '<div class="note">'+(moves||('First seen '+kick(first[0]+':00Z')+' at '+first[1]+'.'))+(hl.length>1?' Price at this line: '+amer(p.side==='over'?hl[0][2]:hl[0][3])+' &rarr; '+amer(p.price)+'.':'')+'</div>':'<div class="note">First run with this prop.</div>')+'</div>';
  var bks=Object.keys(p.books||{});
  html+='<div class="panel pd-p"><h4>Every book at '+p.line+'</h4>'+(bks.length?'<table class="mini"><tr><th>Book</th><th class="num">Over</th><th class="num">Under</th></tr>'+bks.map(function(b){var x=p.books[b],bb=bestBook(p).book===b;
      return '<tr><td>'+esc(bookName(b))+(bb?' <span class="tag good">best '+p.side+'</span>':'')+'</td><td class="num">'+amer(x[0])+'</td><td class="num">'+amer(x[1])+'</td></tr>';}).join('')+'</table>':'<div class="note">Priced at '+esc(bookName(p.book))+' ('+amer(p.over_price)+' / '+amer(p.under_price)+'). Every book&rsquo;s price shows here from the next run.</div>')+
    (p._alts&&p._alts.length?'<h4 style="margin-top:10px">Other lines</h4><table class="mini">'+p._alts.map(function(a){return '<tr><td>'+(a.side==='over'?'O ':'U ')+a.line+'</td><td class="num">'+amer(a.price)+'</td><td class="num">'+(a.hit_prob*100).toFixed(0)+'%</td><td class="num '+(a.edge>=0?'pos':'neg')+'">'+sg(a.edge,1)+'%</td><td>'+badge(a.official?a.grade:'')+'</td></tr>';}).join('')+'</table>':'')+'</div></div>';
  html+=propOnOff(p);
  // 6) try another line
  html+='<div class="panel pd-p"><h4>Try another line</h4><div class="wi"><select class="f" id="wi-s-'+id+'" onchange="window.__pwi(&quot;'+esc(p._key)+'&quot;)"><option value="over"'+(p.side==='over'?' selected':'')+'>Over</option><option value="under"'+(p.side==='under'?' selected':'')+'>Under</option></select>'+
    '<input class="f sm" id="wi-l-'+id+'" value="'+p.line+'" oninput="window.__pwi(&quot;'+esc(p._key)+'&quot;)"><input class="f sm" id="wi-p-'+id+'" value="'+(p.price==null?'':p.price)+'" placeholder="odds" oninput="window.__pwi(&quot;'+esc(p._key)+'&quot;)">'+
    '<span class="note">e.g. the line on PrizePicks or Betr, or a different book</span></div><div id="wi-out-'+id+'" class="wi-out">'+whatIf(p,p.line,Number(p.price),p.side)+'</div></div>';
  // 7) why it's a play + track record
  var why=[];var R=((D.meta||{}).rules||{}).prop||{};
  why.push('<b>The rule.</b> '+(p.official?'Official: an under with a '+sg(p.edge,1)+'% edge (15&ndash;40% is official; A = 20%+, TOP PLAY = 25%+), '+p.games+' games of data. Grade '+p.grade+' = edge tier'+(p.mu_pts>0?' + a '+p.matchup+' for the '+p.side:p.mu_pts<0?' &minus; a '+p.matchup+' against the '+p.side:'')+(p.move<0?' &minus; the line moved against it':'')+(p.cap?' (capped: '+esc(p.cap)+')':'')+'.':'Not official: '+esc(p.why_not||'outside the rules')+'.'));
  why.push('<b>The number.</b> Projected '+f1(p.model)+' vs a line of '+p.line+'; '+(p.hit_prob*100).toFixed(0)+'% to go '+p.side+(be!=null?' against the '+(be*100).toFixed(0)+'% the price needs':'')+'.');
  why.push('<b>What it&rsquo;s built on.</b> '+f1(as)+' a game this season ('+f1(a5)+' over his last 5) in '+f1(ms)+' minutes; '+f1(p.per40)+' per 40'+(pl&&pl.prev?'; '+f1(pl.prev[STAT_COL[mk]])+' a game last season':'')+'.');
  if(p.mates_out&&p.side==='over')why.push('<b>Teammates out.</b> '+p.mates_out.map(esc).join(', ')+': more shots and minutes for him.');
  if(d)why.push('<b>Matchup.</b> '+esc(short(p.opponent))+' allows '+f1(d.allowed)+' '+STAT_SHORT[mk]+' a game to '+POSN[p.pos]+' (#'+d.rankMost+' most of '+d.n+', '+sg(d.vsUsual,0)+'% vs what those offenses usually get). Matchup grade '+(p.mu_letter||'&ndash;')+'.');
  var risks=[];if(p.games<6)risks.push('only '+p.games+' games of data');
  if(mins.length>=4){var sdm=Math.sqrt(avg(mins.map(function(m){return (m-ms)*(m-ms);})));if(sdm>7)risks.push('his minutes swing a lot (&plusmn;'+Math.round(sdm)+' min)');}
  if(a5!=null&&as!=null&&((p.side==='under'&&a5>as*1.15)||(p.side==='over'&&a5<as*0.85)))risks.push('his last 5 ('+f1(a5)+') are trending against the '+p.side);
  if(h10.n>=5&&h10.pct!=null&&h10.pct<0.4)risks.push('he&rsquo;s hit this line only '+h10.h+' of his last '+h10.n);
  if(p.move<0)risks.push('the line already moved against it');
  if(p.inj)risks.push('he&rsquo;s listed '+p.inj.status.toLowerCase()+(p.inj.injury?' ('+esc(p.inj.injury)+')':'')+' on the injury report');
  if(p.mates_out&&p.side==='under')risks.push('teammates out ('+p.mates_out.map(esc).join(', ')+') can mean more shots and minutes for him');
  if(d&&((p.side==='under'&&d.tough>=d.n*2/3)||(p.side==='over'&&d.tough<=d.n/3)))risks.push('the matchup favors the other side');
  why.push('<b>What could break it.</b> '+(risks.length?risks.join('; ')+'.':'Nothing stands out. A blowout (fewer minutes) or foul trouble is the usual way an under or over misses.'));
  var o1=liveRec(function(r){return r.pm===mk&&r.side===p.side&&edgeBucket(r.ed||0)===edgeBucket(p.edge);}),o2=liveRec(function(r){return r.g===p.grade&&r.pm===mk;}),o3=liveRec(function(r){return r.g===p.grade;});
  html+='<div class="panel pd-p"><h4>Why it&rsquo;s '+(p.official?'a play':'not a play')+'</h4>'+why.map(function(x){return '<p class="p">'+x+'</p>';}).join('')+
    '<h4 style="margin-top:10px">Track record (live, official props)</h4><table class="mini"><tr><td>'+mk+' '+p.side+'s at a '+edgeBucket(p.edge)+' edge</td><td class="num">'+recLine(o1)+'</td></tr>'+
    (p.official?'<tr><td>'+p.grade+'-grade '+mk.toLowerCase()+'</td><td class="num">'+recLine(o2)+'</td></tr><tr><td>All '+p.grade+'-grade props</td><td class="num">'+recLine(o3)+'</td></tr>':
      '<tr><td>All official '+mk.toLowerCase()+' '+p.side+'s</td><td class="num">'+recLine(liveRec(function(r){return r.pm===mk&&r.side===p.side;}))+'</td></tr>')+'</table></div>';
  return html+'</div>';}
function atBook(p){if(!S.pbook||S.pbook==='ALL')return null;var x=bookPrice(p,S.pbook);if(x==null)return null;return {price:x,edge:evAt(p.hit_prob,x),book:S.pbook};}
function propRow(p){var ab=atBook(p),pl=PL(p),vals=pl?statVals(pl,p.prop_market):[],h10=hitRate(vals.slice(0,10),p.line,p.side),h5=hitRate(vals.slice(0,5),p.line,p.side),
  star=lsGet('cbb_pstar',{})[p._key],slip=lsGet('cbb_slip',[]).indexOf(p._key)>=0,open=S.pdet===p._key,be=beven(p.price),bb=bestBook(p),d=dvpOf(p);
  var hrc=function(o,l){if(!o.n)return '';var c=o.pct>=0.6?'good':o.pct<0.4?'bad':'';return '<span class="tag '+c+'" title="At '+p.line+', '+p.side+' hit in '+o.h+' of his last '+o.n+'">'+l+' '+o.h+'/'+o.n+'</span>';};
  return '<div class="prow '+(p.official?p.grade:'off')+(open?' open':'')+'"><div class="pr-g">'+(p.official?badge(p.grade):'<span class="gb" style="color:var(--muted)">&ndash;</span>')+'</div>'+
    '<div class="pr-main" onclick="window.__pdet(&quot;'+esc(p._key)+'&quot;)"><div class="tplay">'+logo(p.team,20)+'<span class="'+(p.side==='over'?'over':'under')+'">'+(p.side==='over'?'O':'U')+' '+p.line+'</span> '+esc(p.player)+' <span class="note">'+esc(p.prop_market.toLowerCase())+'</span></div>'+
      '<div class="note">'+esc(short(p.team))+(p.pos?' '+p.pos+(p.pos_est?'<span title="Position estimated from his stats (none listed)">*</span>':''):'')+' vs '+esc(short(p.opponent))+' &middot; '+new Date(p.kickoff).toLocaleTimeString([], {hour:'numeric',minute:'2-digit'})+' &middot; proj <b>'+f1(p.model)+'</b> &middot; avg '+f1(p.avg)+' &middot; '+f1(p.minutes)+' min'+(p._alts.length?' &middot; +'+p._alts.length+' line'+(p._alts.length>1?'s':''):'')+'</div>'+
      '<div class="tags">'+muChip(p)+(d?'<span class="tag" title="'+esc(short(p.opponent))+' gives up '+f1(d.allowed)+' '+STAT_SHORT[p.prop_market]+' a game to '+POSN[p.pos]+'">D #'+d.tough+' vs '+p.pos+'</span>':'')+hrc(h5,'L5')+hrc(h10,'L10')+
        (p.inj?'<span title="'+esc((p.inj.injury||'')+(p.inj.reported?' ('+p.inj.reported+')':''))+'">'+injPill(p.inj.status)+'</span>':'')+(p.mates_out?'<span class="tag good" title="Teammates out: more shots and minutes for him">teammate out</span>':'')+woChip(p)+
        (p.move>0?'<span class="tag small">BET SMALL</span>':'')+(p.move<0?'<span class="tag bad">moved against</span>':'')+(p.cap?'<span class="tag">capped</span>':'')+(p.top?'<span class="tag top" title="25%+ edge: won about 2 of 3 live">TOP PLAY</span>':'')+(p.new?'<span class="tag new">NEW</span>':'')+'</div></div>'+
    (ab?'<div class="pr-num"><div class="edge '+(ab.edge>=0?'pos':'neg')+'">'+sg(ab.edge,1)+'%<small>edge at '+esc(bookName(ab.book))+'</small></div><div class="note">'+(p.hit_prob*100).toFixed(0)+'% vs '+(beven(ab.price)*100).toFixed(0)+'%</div></div>'+
      '<div class="pr-num hide-m"><div><b>'+amer(ab.price)+'</b></div><div class="note">'+esc(bookName(ab.book))+'<br>model line: '+amer(p.price)+' '+esc(bookName(p.book))+'</div></div>':
    '<div class="pr-num"><div class="edge pos">'+sg(p.edge,1)+'%<small>edge</small></div><div class="note">'+(p.hit_prob*100).toFixed(0)+'% vs '+(be!=null?(be*100).toFixed(0)+'%':'&ndash;')+'</div></div>'+
    '<div class="pr-num hide-m"><div><b>'+amer(p.price)+'</b></div><div class="note">'+esc(bookName(p.book))+(bb.book&&bb.book!==p.book&&bb.price>p.price?'<br><span class="pos">'+amer(bb.price)+' '+esc(bookName(bb.book))+'</span>':'')+'</div></div>')+
    '<div class="pr-act"><button class="star'+(star?' on':'')+'" title="My list" onclick="window.__pstar(&quot;'+esc(p._key)+'&quot;)">&#9733;</button>'+
      '<button class="trk'+(slip?' in':'')+'" title="Parlay slip" onclick="window.__slip(&quot;'+esc(p._key)+'&quot;)">'+(slip?'&#10003; SLIP':'+SLIP')+'</button>'+trkBtn(p._i,'props',p)+
      '<button class="trk" onclick="window.__pdet(&quot;'+esc(p._key)+'&quot;)">'+(open?'Hide':'Details')+'</button></div></div>'+(open?propDetails(p):'');}
function propRecordPanel(){var P=(D.tracker||[]).filter(function(r){return r.m==='prop'&&!r.pre&&(r.r==='W'||r.r==='L');});if(!P.length)return '';
  var tbl=function(title,keyf,order){var rows=order.map(function(k){var o=liveRec(function(r){return keyf(r)===k;});return o.n?'<tr><td>'+k+'</td><td class="num">'+o.w+'-'+o.l+'</td><td class="num">'+Math.round(o.w/o.n*100)+'%</td><td class="num '+(o.u>=0?'pos':'neg')+'">'+sg(o.u,1)+'u</td><td class="num">'+sg(o.roi,1)+'%</td></tr>':'';}).join('');
    return '<div><h4>'+title+'</h4><table class="mini"><tr><th></th><th class="num">W-L</th><th class="num">Hit</th><th class="num">Units</th><th class="num">ROI</th></tr>'+rows+'</table></div>';};
  var g=S.prg||'A',gf=function(r){return g==='all'||r.g===g;};
  var keep=function(f){return function(r){return gf(r)?f(r):null;};};
  var price=function(r){var x=r.pr||-110;return x>=100?'plus money':x>-125?'-100 to -124':x>-150?'-125 to -149':'-150 or worse';};
  return '<div class="panel"><h3>How props have done</h3><div class="pn">Official props, graded from the box score at the last line before tip, 1 unit each. Same data as the Tracker.</div>'+
    '<div class="tabs">'+[['A','&#128293; A'],['B','&#127922; B'],['C','&#128683; C'],['all','All']].map(function(x){return '<button class="tab'+(g===x[0]?' on':'')+'" onclick="window.__set(&quot;prg&quot;,&quot;'+x[0]+'&quot;)">'+x[1]+'</button>';}).join('')+'</div>'+
    '<div class="prec">'+tbl('By edge',keep(function(r){return edgeBucket(r.ed||0);}),['10-20%','20-25%','25-30%','30-35%','35-40%'])+tbl('By stat',keep(function(r){return r.pm;}),['Points','Rebounds','Assists','Threes'])+
    tbl('By price',keep(price),['plus money','-100 to -124','-125 to -149','-150 or worse'])+tbl('By side',keep(function(r){return r.side==='over'?'Overs':'Unders';}),['Unders','Overs'])+'</div></div>';}
function favorites(rows){var now=Date.now();return rows.filter(function(p){return p.official&&p.grade==='A'&&p.mu_score!=null&&p.mu_score>=80&&(Number(p.price)>-150)&&Date.parse(p.kickoff)>now;})
  .sort(function(a,b){var ra=liveRec(function(r){return r.pm===a.prop_market&&r.side===a.side&&edgeBucket(r.ed||0)===edgeBucket(a.edge);}).roi,rb=liveRec(function(r){return r.pm===b.prop_market&&r.side===b.side&&edgeBucket(r.ed||0)===edgeBucket(b.edge);}).roi;
    return ((rb==null?-99:rb)-(ra==null?-99:ra))||(b.mu_score-a.mu_score);});}
function slipPanel(rows){var s=lsGet('cbb_slip',[]);if(!s.length)return '';var by={};rows.forEach(function(p){by[p._key]=p;});var legs=s.map(function(k){return by[k];}).filter(Boolean);
  if(!legs.length)return '';var prob=legs.reduce(function(a,p){return a*p.hit_prob;},1),games={};legs.forEach(function(p){games[gkey(p)]=(games[gkey(p)]||0)+1;});
  var same=Object.keys(games).some(function(k){return games[k]>1;});
  return '<div class="panel slip"><h3>Parlay slip ('+legs.length+')</h3><div class="pn">Saved in this browser. Chance all legs hit = the model&rsquo;s hit chances multiplied together.</div><table class="mini">'+
    legs.map(function(p){return '<tr><td>'+badge(p.official?p.grade:'')+' '+esc(p.player)+' '+(p.side==='over'?'O':'U')+p.line+' '+STAT_SHORT[p.prop_market]+'</td><td class="num">'+(p.hit_prob*100).toFixed(0)+'%</td><td><button class="trk" onclick="window.__slip(&quot;'+esc(p._key)+'&quot;)">&times;</button></td></tr>';}).join('')+'</table>'+
    '<div class="slip-sum"><div><div class="pd-l">All '+legs.length+' hit</div><div class="pd-v">'+(prob*100).toFixed(1)+'%</div></div><div><div class="pd-l">Fair payout</div><div class="pd-v">'+(1/prob).toFixed(2)+'x</div></div>'+
    '<div class="note" style="flex:1">If the app pays more than '+(1/prob).toFixed(1)+'x for this slip (power play, all legs), the model says it&rsquo;s +EV.'+(same?' Two or more legs share a game, so they&rsquo;re not independent: the real chance can differ.':'')+'</div></div>'+
    '<button class="tab sm" onclick="window.__slipClear()">Clear slip</button></div>';}
function pageProps(){var all=propGroups(),F={};PS_KEYS.forEach(function(k){F[k]=S[k];});
  var shown=all.filter(function(p){return propPass(p,F);}).sort(pcmp);
  var off=all.filter(function(p){return p.official;}),aa=off.filter(function(p){return p.grade==='A';}),now=Date.now(),up=aa.filter(function(p){return Date.parse(p.kickoff)>now;});
  var ar=liveRec(function(r){return r.g==='A';}),l30=(D.tracker||[]).filter(function(r){return r.m==='prop'&&!r.pre&&r.g==='A'&&(r.r==='W'||r.r==='L');}).slice(0,30),lw=l30.filter(function(r){return r.r==='W';}).length;
  var kp='<div class="kpis"><div class="kpi"><div class="l">Official props</div><div class="v">'+off.length+'</div><div class="s">'+aa.length+' &#128293; A &middot; '+up.length+' A still to tip</div></div>'+
    '<div class="kpi"><div class="l">Avg edge (A&rsquo;s)</div><div class="v g">'+(aa.length?sg(avg(aa.map(function(p){return p.edge;})),1)+'%':'&ndash;')+'</div><div class="s">avg hit chance '+(aa.length?(avg(aa.map(function(p){return p.hit_prob;}))*100).toFixed(0)+'%':'&ndash;')+'</div></div>'+
    '<div class="kpi"><div class="l">A props, season</div><div class="v">'+(ar.n?ar.w+'-'+ar.l:'0-0')+'</div><div class="s '+(ar.u>=0?'pos':'neg')+'">'+(ar.n?sg(ar.u,1)+'u &middot; '+sg(ar.roi,1)+'%':'')+'</div></div>'+
    '<div class="kpi"><div class="l">A hit rate (L30)</div><div class="v">'+(l30.length?Math.round(lw/l30.length*100)+'%':'&ndash;')+'</div><div class="s">last '+l30.length+' graded A props</div></div></div>';
  var fav=favorites(all);
  var favH='<div class="panel"><h3>Model favorites</h3><div class="pn">Picked by rule, refreshed every run: official &#128293; A, matchup grade A or A+, priced better than -150, not started. Ranked by how that kind of play (stat, side, edge size) has done live.</div>'+
    (fav.length?'<div class="favs">'+fav.slice(0,8).map(function(p){var slip=lsGet('cbb_slip',[]).indexOf(p._key)>=0;return '<div class="fav"><div class="tplay">'+logo(p.team,20)+muChip(p)+' '+esc(p.player)+'</div><div class="'+(p.side==='over'?'over':'under')+'" style="font-weight:800">'+(p.side==='over'?'Over ':'Under ')+p.line+' '+esc(p.prop_market.toLowerCase())+' <span class="note">'+amer(p.price)+'</span></div>'+
      '<div class="note">'+esc(short(p.team))+' vs '+esc(short(p.opponent))+' &middot; '+new Date(p.kickoff).toLocaleTimeString([], {hour:'numeric',minute:'2-digit'})+' &middot; '+sg(p.edge,1)+'% edge &middot; '+(p.hit_prob*100).toFixed(0)+'%</div>'+
      '<div style="display:flex;gap:6px;margin-top:6px"><button class="trk'+(slip?' in':'')+'" onclick="window.__slip(&quot;'+esc(p._key)+'&quot;)">'+(slip?'&#10003; SLIP':'+SLIP')+'</button><button class="trk" onclick="window.__ps(&quot;pq&quot;,&quot;'+esc(p.player)+'&quot;)">Show</button></div></div>';}).join('')+'</div>':'<div class="empty" style="padding:14px">None right now. Nothing official clears every check (A grade, A matchup, better than -150).</div>')+'</div>';
  // filters
  var cnt=function(skip,pred){return all.filter(function(p){return propPass(p,F,skip)&&pred(p);}).length;};
  var seg=function(k,v,label,n){return '<button class="tab'+(String(S[k])===String(v)?' on':'')+'" onclick="window.__ps(&quot;'+k+'&quot;,'+(typeof v==='number'?v:typeof v==='boolean'?v:'&quot;'+v+'&quot;')+')">'+label+(n!=null?' <span class="cn">'+n+'</span>':'')+'</button>';};
  var nT=((D.dvp||{})._n||{}).G||0,tiers=nT>120?[[1,25],[26,75],[76,150],[151,250],[251,0]]:[[1,Math.round(nT/4)],[Math.round(nT/4)+1,Math.round(nT/2)],[Math.round(nT/2)+1,Math.round(3*nT/4)],[Math.round(3*nT/4)+1,0]];
  var books={};all.forEach(function(p){Object.keys(p.books||{}).forEach(function(b){books[b]=(books[b]||0)+1;});if(p.book&&!Object.keys(p.books||{}).length)books[p.book]=(books[p.book]||0)+1;});
  var games={};all.forEach(function(p){var k=gkey(p);if(!games[k])games[k]={l:short(p.away)+' at '+short(p.home),t:p.kickoff,n:0};games[k].n++;});
  var nAct=PS_KEYS.filter(function(k){return ['psort','psort2','prev','pv'].indexOf(k)<0&&String(S[k])!==String(PS_DEF[k]);}).length;
  var filt='<div class="pfilter"><div class="pf-top"><b>Sort &amp; filter</b><span class="note">'+shown.length+' prop'+(shown.length===1?'':'s')+' shown'+(nAct?' &middot; '+nAct+' filter'+(nAct>1?'s':'')+' on':'')+'</span>'+
    '<span style="margin-left:auto;display:flex;gap:6px;align-items:center">'+(S.pmsg?'<span class="pos note">'+S.pmsg+'</span>':'')+'<button class="tab sm" onclick="window.__psReset()">Reset all</button><button class="tab sm on" title="Open Props with these filters every time (this browser)" onclick="window.__psSave()">Save preset</button></span></div>'+
    '<div class="pf-row"><div class="pf-g"><span class="pf-l">View</span><div class="tabs">'+seg('pv','official','Official',cnt('pv',function(p){return p.official;}))+seg('pv','a','&#128293; A only',cnt('pv',function(p){return p.official&&p.grade==='A';}))+seg('pv','all','All props',cnt('pv',function(){return true;}))+'</div></div>'+
      '<div class="pf-g"><span class="pf-l">Sort by</span><div style="display:flex;gap:6px"><select class="f" onchange="window.__ps(&quot;psort&quot;,this.value)">'+PSORTS.map(function(x){return '<option value="'+x[0]+'"'+(S.psort===x[0]?' selected':'')+'>'+x[1]+'</option>';}).join('')+'</select>'+
        '<button class="tab sm" title="Flip the direction" onclick="window.__ps(&quot;prev&quot;,'+(!S.prev)+')">'+(S.prev?'&uarr;':'&darr;')+'</button></div></div>'+
      '<div class="pf-g"><span class="pf-l">Then by</span><select class="f" onchange="window.__ps(&quot;psort2&quot;,this.value)">'+PSORTS.map(function(x){return '<option value="'+x[0]+'"'+(S.psort2===x[0]?' selected':'')+'>'+x[1]+'</option>';}).join('')+'</select></div>'+
      '<div class="pf-g"><span class="pf-l">Player or team</span><input id="psq" class="f" placeholder="e.g. Allen, Houston" value="'+esc(S.pq||'')+'" oninput="window.__psq(this.value)"></div></div>'+
    '<div class="pf-row"><div class="pf-g"><span class="pf-l">Market</span><div class="tabs">'+seg('pmk','ALL','All',cnt('pmk',function(){return true;}))+['Points','Rebounds','Assists','Threes'].map(function(m){return seg('pmk',m,m,cnt('pmk',function(p){return p.prop_market===m;}));}).join('')+'</div></div>'+
      '<div class="pf-g"><span class="pf-l">Direction</span><div class="tabs">'+seg('pdir','all','All')+seg('pdir','over','Overs',cnt('pdir',function(p){return p.side==='over';}))+seg('pdir','under','Unders',cnt('pdir',function(p){return p.side==='under';}))+'</div></div>'+
      '<div class="pf-g"><span class="pf-l">Min edge</span><div class="tabs">'+[[0,'Any'],[10,'10%+'],[20,'20%+'],[25,'25%+'],[30,'30%+']].map(function(x){return seg('pmin',x[0],x[1]);}).join('')+'</div></div></div>'+
    '<div class="pf-row"><div class="pf-g"><span class="pf-l">Matchup grade</span><div class="tabs">'+[[0,'Any'],[60,'B or better'],[80,'A or better'],[90,'A+']].map(function(x){return seg('pmu',x[0],x[1],cnt('pmu',function(p){return !x[0]||(p.mu_score!=null&&p.mu_score>=x[0]);}));}).join('')+'</div></div>'+
      '<div class="pf-g"><span class="pf-l">Opposing D vs his position (1 = toughest)</span><div class="tabs">'+seg('pdr','ALL','Any')+tiers.map(function(t){var k=t[0]+'-'+(t[1]||'');return seg('pdr',k,t[1]?'#'+t[0]+'&ndash;'+t[1]:'#'+t[0]+'+',cnt('pdr',function(p){var d=dvpOf(p);return d&&d.tough>=t[0]&&(!t[1]||d.tough<=t[1]);}));}).join('')+'</div></div></div>'+
    '<div class="pf-row"><div class="pf-g"><span class="pf-l">Sportsbook</span><select class="f" onchange="window.__ps(&quot;pbook&quot;,this.value)"><option value="ALL">All books (best price)</option>'+Object.keys(books).sort().map(function(b){return '<option value="'+b+'"'+(S.pbook===b?' selected':'')+'>'+bookName(b)+' ('+books[b]+')</option>';}).join('')+'</select></div>'+
      '<div class="pf-g"><span class="pf-l">Game</span><select class="f" onchange="window.__ps(&quot;pgame&quot;,this.value)"><option value="ALL">All games ('+Object.keys(games).length+')</option>'+Object.keys(games).sort(function(a,b){return games[a].t<games[b].t?-1:1;}).map(function(k){return '<option value="'+esc(k)+'"'+(S.pgame===k?' selected':'')+'>'+esc(games[k].l)+', '+kick(games[k].t)+' ('+games[k].n+')</option>';}).join('')+'</select></div>'+
      '<div class="pf-g"><span class="pf-l">&nbsp;</span><button class="tab'+(S.pmine?' on':'')+'" onclick="window.__ps(&quot;pmine&quot;,'+(!S.pmine)+')">&#9733; My list only</button></div></div></div>';
  // rows, grouped by day when sorted by kickoff
  var body='';
  if(!shown.length)body='<div class="empty">'+(all.length?'No props match these filters.':'No props posted yet. Books post college props mostly on bigger games, usually the day before.')+'</div>';
  else if(S.psort==='kickoff'){var days=[],by={};shown.forEach(function(p){var k=dayKey(p.kickoff);if(!by[k]){by[k]=[];days.push(k);}by[k].push(p);});
    body=days.map(function(k){return '<div class="grp"><b style="color:var(--text)">'+(k===dayKey(new Date().toISOString())?'Today, ':'')+dayName(k)+'</b><span>'+by[k].length+' props</span></div>'+by[k].slice(0,S.pmore?400:120).map(propRow).join('');}).join('');}
  else body='<div class="grp"><b style="color:var(--text)">Sorted by '+PSORTS.filter(function(x){return x[0]===S.psort;})[0][1]+(S.prev?' (reversed)':'')+'</b></div>'+shown.slice(0,S.pmore?400:120).map(propRow).join('');
  var more=shown.length>120&&!S.pmore?'<div style="padding:12px;text-align:center"><button class="tab" onclick="window.__set(&quot;pmore&quot;,true)">Show all '+shown.length+'</button></div>':'';
  return '<div class="sh"><h2>Player Props</h2><span class="sub">points &middot; rebounds &middot; assists &middot; threes &middot; priced off sportsbook lines</span></div>'+kp+
    '<div class="grid2" style="margin-top:14px"><div>'+favH+'</div><div>'+(slipPanel(all)||'<div class="panel"><h3>Parlay slip</h3><div class="pn">Tap +SLIP on any prop to build a slip and see the chance every leg hits and the fair payout to compare with the app&rsquo;s.</div></div>')+'</div></div>'+
    filt+'<div class="card">'+body+more+'</div>'+changesPanel(function(c){return c.market==='prop';})+propRecordPanel()+muRecordPanel()+
    '<div class="pn" style="margin-top:10px">Prices come from sportsbooks (The Odds API); pick&rsquo;em apps can hang different numbers, so use Try another line in Details for your app&rsquo;s line. Matchup grade = where the opponent ranks in what it gives up to the player&rsquo;s position, on the side of the bet (A+ = top 10% spot). Rules: a 10&ndash;40% edge and 3+ games is official; edge tier + matchup make the grade; a price of -150 or worse can&rsquo;t be an A.</div>';}
