// ---- Game lines + Overview (12/2026, Phase 3 of the CFB-parity rebuild): Overview page, Edge Board with
// sort/filter/edge heat, Bet Card with one clear call per play (BET / BET SMALL / PASS / DEGEN) plus what to do
// with it in the Tracker, line movement since flagged, picks vs the close (CLV), units sparkline.
// Calls use the rules the card already states (CFB lessons, kept for CBB): bet at the flag; a line that moved
// our way keeps if you already have it, otherwise bet small (the best number is gone: CFB spreads +14.7% at
// the flag vs -4.4% at the moved number); a move against us already dropped the grade, so it's a pass.
function clvOf(r){if(!r||r.l0==null||r.l1==null||r.m==='prop')return null;var d=r.l1-r.l0;
  if(r.m==='spread')return r.side==='home'?-d:d;return r.side==='under'?-d:d;}
function spark(vals,w,h){if(!vals||vals.length<3)return '';w=w||120;h=h||30;var mn=Math.min.apply(null,vals.concat([0])),mx=Math.max.apply(null,vals.concat([0]));if(mx===mn)mx=mn+1;
  var pts=vals.map(function(v,i){return (i/(vals.length-1)*w).toFixed(1)+','+(h-2-(v-mn)/(mx-mn)*(h-4)).toFixed(1);}).join(' ');var z=(h-2-(0-mn)/(mx-mn)*(h-4)).toFixed(1);
  return '<svg class="spark" viewBox="0 0 '+w+' '+h+'" preserveAspectRatio="none"><line x1="0" x2="'+w+'" y1="'+z+'" y2="'+z+'" stroke="var(--rule2)" stroke-dasharray="3 3"></line><polyline points="'+pts+'" fill="none" stroke="'+(vals[vals.length-1]>=0?'var(--neon)':'var(--red)')+'" stroke-width="1.8"></polyline></svg>';}
function gradedOfficial(f){return (D.tracker||[]).filter(function(r){return !r.pre&&(r.r==='W'||r.r==='L'||r.r==='P')&&(!f||f(r));}).slice().sort(function(a,b){return a.ko<b.ko?-1:1;});}
function cumUnits(list){var c=0;return list.map(function(r){c+=r.u||0;return Math.round(c*100)/100;});}
function statCard(label,value,sub,opt){opt=opt||{};return '<div class="kpi'+(opt.neon?' kneon':'')+'"><div class="l">'+label+'</div><div class="v'+(opt.cls?' '+opt.cls:'')+'">'+value+'</div>'+(sub?'<div class="s">'+sub+'</div>':'')+(opt.spark||'')+'</div>';}
// ---- the call for one Bet Card play
function cardVerdict(p){var tr=inTrk(p),v,why=[],act;var row=TRI[pid(p)];
  var moved=row&&row.l0!=null&&p.line!=null&&row.l0!==p.line?(p.market==='spread'?trLine(row,row.l0)+' &rarr; '+trLine(row,p.line):row.l0+' &rarr; '+p.line):null;
  if(p.grade==='C'){v='pass';why.push('C grade: don&rsquo;t play.');}
  else if(p.move<0){v='pass';why.push('The line moved against it since it was flagged'+(moved?' ('+moved+')':'')+', which drops the grade.');}
  else if(p.grade==='B'){v='degen';why.push('B grade: a degen play, not a bet.');}
  else if(p.move>0){v='small';why.push('The market moved our way'+(moved?' ('+moved+')':'')+': the best number is gone.');}
  else{v='bet';why.push(moved?'Line moved less than it matters ('+moved+').':'Still at the number it was flagged at.');}
  var ir=(v==='bet'||v==='small')&&typeof injRead==='function'?injRead(p):null;
  if(ir&&ir.q.length){v='wait';why.push(ir.q.map(function(i){return esc(i.player)+' ('+(i.key?f1(i.key[1])+' min, '+f1(i.key[2])+' ppg':'')+') is '+i.status.toLowerCase();}).join('; ')+': wait for the status.');}
  if(ir&&ir.o.length)why.push(ir.o.map(function(i){return esc(i.player)+' is '+i.status.toLowerCase();}).join('; ')+(p.market==='spread'?' on our side':'')+'. The model line doesn&rsquo;t adjust for injuries.');
  if(v==='wait')act=tr?{k:'keep',t:'In your tracker. Keep it only if he plays.'}:{k:'add',t:'Add it only if he plays.'};
  else if(v==='pass')act=tr?{k:'remove',t:'In your tracker. Take it off if you haven&rsquo;t placed it.'}:{k:'none',t:'Don&rsquo;t add it.'};
  else if(v==='degen')act=tr?{k:'keep',t:'In your tracker (it won&rsquo;t count as an A).'}:{k:'none',t:'Not a bet. Track it only if you play it.'};
  else if(v==='small')act=tr?{k:'keep',t:'In your tracker. Keep it.'}:{k:'add',t:'Add it at a smaller stake (half a unit).'};
  else act=tr?{k:'keep',t:'In your tracker. Keep it.'}:{k:'add',t:'Add it to your tracker.'};
  return {v:v,why:why,act:act,tr:tr,moved:moved};}
var VLAB={bet:'BET',small:'BET SMALL',pass:'PASS',degen:'DEGEN',wait:'WAIT'};
function betRow(p,i,list){var c=cardVerdict(p),gi=gameOf(p),g=D.games[gi];
  var sub=p.market==='spread'?esc(short(p.away))+' at '+esc(short(p.home))+' &middot; '+kick(p.kickoff)+' &middot; model '+sg(p.model)+' &middot; '+p.edge+' pt edge'
    :esc(short(p.away))+' at '+esc(short(p.home))+' &middot; '+kick(p.kickoff)+' &middot; model '+p.model+' &middot; '+p.edge+' pt edge';
  var tl=p.market==='spread'?logo(p.side==='home'?p.home:p.away,30):'<span class="tcell">'+logo(p.away,20)+logo(p.home,20)+'</span>';
  return '<div class="bcrow is-'+c.v+'"><div>'+badge(p.grade)+'</div><div class="bc-main" onclick="window.__mgOpen('+gi+')"><div class="play tcell">'+tl+esc(label(p))+'</div><div class="note">'+sub+'</div>'+
    '<div class="note bc-why">'+c.why.join(' ')+(c.moved&&c.v==='bet'?'':'')+'</div><div class="bc-act is-'+c.act.k+'">'+c.act.t+'</div></div>'+
    '<div class="bc-v"><span class="vpill v-'+c.v+'">'+VLAB[c.v]+'</span>'+(c.tr?'<span class="trk in">&#10003; TRK</span>':'<button class="trk'+(c.v==='bet'||c.v==='small'?' bc-add':'')+'" onclick="window.__trk('+i+',&quot;'+list+'&quot;)">+TRK</button>')+'</div></div>';}
function betCard(list,title,cls,arr,empty){return '<div class="card"><div class="grp"><span class="pill '+cls+'">'+title+'</span> official &middot; bet the &#128293; A&rsquo;s <span style="margin-left:auto">'+arr.length+'</span></div>'+
  (arr.length?arr.map(function(p,i){return betRow(p,i,list);}).join(''):'<div class="empty">'+empty+'</div>')+'</div>';}
window.__mgOpen=function(gi){var g=D.games[gi];if(!g)return;S.mg=mkey(g);S.page='matchups';try{localStorage.setItem('cbb_page','matchups');}catch(e){}render();window.scrollTo(0,0);};
// ---- Edge Board
function gameEdges(g){var sp=g.spread_play||{},tp=g.total_play||{};return {sp:sp.edge||0,tp:tp.edge||0,max:Math.max(sp.edge||0,tp.edge||0)};}
function heat(e,bar){if(!e||e<bar*0.5)return '';var a=Math.min(1,(e-bar*0.5)/(bar*1.5));return 'background:rgba(57,240,122,'+(0.06+a*0.32).toFixed(2)+')';}
function pageEdge(){var G=(D.games||[]).map(function(g,i){g._i=i;return g;});var R=((D.meta||{}).rules)||{},spBar=(R.spread||{}).min_edge||10,toBar=(R.total||{}).min_edge||5;
  var confs={};G.forEach(function(g){[g.home,g.away].forEach(function(t){var e=tOf(t);if(e&&e.conf)confs[e.conf]=1;});});
  var q=String(S.eq||'').toLowerCase(),show=S.eshow||'all',srt=S.esort||'kickoff';
  var rows=G.filter(function(g){if(q&&(g.home+' '+g.away+' '+short(g.home)+' '+short(g.away)).toLowerCase().indexOf(q)<0)return false;
    if(S.econf&&S.econf!=='ALL'){var a=tOf(g.home)||{},b=tOf(g.away)||{};if(a.conf!==S.econf&&b.conf!==S.econf)return false;}
    if(show==='card')return (g.spread_play||{}).official||(g.total_play||{}).official;if(show==='flag')return gameEdges(g).sp>=spBar*0.7||gameEdges(g).tp>=toBar*0.7;return true;});
  rows.sort(function(a,b){if(srt==='edge')return gameEdges(b).max-gameEdges(a).max;if(srt==='prob')return Math.max(b.home_win_prob||0,1-(b.home_win_prob||1))-Math.max(a.home_win_prob||0,1-(a.home_win_prob||1));return a.kickoff<b.kickoff?-1:1;});
  var grid='<div class="card tscroll"><table class="egrid"><tr><th>Game</th><th class="num">Spread</th><th class="num">Model</th><th class="num">Edge</th><th class="num hide-m">Total</th><th class="num hide-m">Model</th><th class="num hide-m">Edge</th><th class="num hide-m">Win %</th><th>Plays</th></tr>'+
    rows.map(function(g){var sp=g.spread_play||{},tp=g.total_play||{},fav=g.home_win_prob==null?null:(g.home_win_prob>=0.5?[short(g.home),g.home_win_prob]:[short(g.away),1-g.home_win_prob]);
      return '<tr class="click" onclick="window.__mgOpen('+g._i+')"><td><div class="tcell">'+logo(g.away,20)+'<b>'+esc(short(g.away))+'</b> '+rkTxt(((tOf(g.away)||{}).rk||{}).net)+'</div><div class="tcell">'+logo(g.home,20)+'<b>'+esc(short(g.home))+'</b> '+rkTxt(((tOf(g.home)||{}).rk||{}).net)+'</div><div class="note">'+kick(g.kickoff)+(g.neutral?' &middot; neutral':'')+'</div></td>'+
        '<td class="num">'+(g.market_spread==null?'&ndash;':sg(g.market_spread))+'</td><td class="num">'+(g.model_spread==null?'&ndash;':sg(g.model_spread))+'</td>'+
        '<td class="num" style="'+heat(sp.edge,spBar)+'">'+(sp.edge!=null?'<b>'+sp.edge+'</b><div class="note">'+esc(short(sp.side==='home'?g.home:g.away))+'</div>':'&ndash;')+'</td>'+
        '<td class="num hide-m">'+(g.market_total==null?'&ndash;':g.market_total)+'</td><td class="num hide-m">'+(g.model_total==null?'&ndash;':g.model_total)+'</td>'+
        '<td class="num hide-m" style="'+(((R.total||{}).sides||['over','under']).indexOf(tp.side)>=0?heat(tp.edge,toBar):'')+'">'+(tp.edge!=null?'<b>'+tp.edge+'</b><div class="note">'+(tp.side||'')+'</div>':'&ndash;')+'</td>'+
        '<td class="num hide-m">'+(fav?esc(fav[0])+' '+Math.round(fav[1]*100)+'%':'&ndash;')+'</td>'+
        '<td>'+(sp.official?badge(sp.grade):'')+' '+(tp.official?'<span class="tag">'+(tp.side==='under'?'U':'O')+' '+tp.grade+'</span>':'')+(!g.enough_games?'<span class="tag">waiting on games</span>':'')+'</td></tr>';}).join('')+'</table></div>';
  var tools='<div class="trk-tools"><select class="f" onchange="window.__set(&quot;esort&quot;,this.value)">'+[['kickoff','Sort: kickoff'],['edge','Sort: biggest edge'],['prob','Sort: highest win %']].map(function(o){return '<option value="'+o[0]+'"'+(srt===o[0]?' selected':'')+'>'+o[1]+'</option>';}).join('')+'</select>'+
    '<select class="f" onchange="window.__set(&quot;eshow&quot;,this.value)">'+[['all','All games ('+G.length+')'],['card','Bet Card plays'],['flag','Edge near the bar']].map(function(o){return '<option value="'+o[0]+'"'+(show===o[0]?' selected':'')+'>'+o[1]+'</option>';}).join('')+'</select>'+
    (Object.keys(confs).length?'<select class="f" onchange="window.__set(&quot;econf&quot;,this.value)"><option value="ALL">All conferences</option>'+Object.keys(confs).sort().map(function(c){return '<option'+(S.econf===c?' selected':'')+'>'+esc(c)+'</option>';}).join('')+'</select>':'')+
    '<input id="eq" class="f" placeholder="Search team" value="'+esc(S.eq||'')+'" oninput="window.__eq(this.value)"></div>';
  return '<div class="sh"><h2>Edge Board</h2><span class="sub">every game &middot; model vs market &middot; tap a game for the matchup</span></div>'+edgeKpis()+
    '<div class="grid2 eb"><div>'+tools+grid+'<div class="pn" style="margin-top:8px">Edge in points against the posted line. Green heat grows as an edge nears and passes the official bar (spreads '+spBar+'+, unders '+toBar+'+). Ranks next to teams = Power Ratings.</div></div>'+
    '<div><div class="sh" style="margin-top:0"><h2>Bet Card</h2><span class="sub">one call per play</span></div>'+betCard('spreads','SPREADS','sp',D.spreads,'No official spreads right now.')+'<div style="height:12px"></div>'+betCard('totals','TOTALS','tot',D.totals,'No official totals right now.')+
    '<div class="pn" style="margin-top:8px">BET = bet it at this number. BET SMALL = the line moved our way, so the best number is gone. PASS = C grade, or the line moved against it. DEGEN = a B: not a bet. WAIT = a top player on our side is questionable. Moneylines are never official.</div>'+changesPanel(function(c){return c.market!=="prop";})+'</div></div>'+edgePanels();}
window.__eq=function(v){S.eq=v;render();var e=document.getElementById('eq');if(e){e.focus();try{e.setSelectionRange(v.length,v.length);}catch(x){}}};
function edgeKpis(){var gl=gradedOfficial(function(r){return r.m!=='prop';}),o=summ(gl.map(function(r){return {res:r.r,u:r.u};})),cl=gl.map(clvOf).filter(function(x){return x!=null;});
  var beat=cl.filter(function(x){return x>0;}).length,nA=(D.spreads||[]).filter(function(p){return p.grade==='A';}).length+(D.totals||[]).filter(function(p){return p.grade==='A';}).length;
  return '<div class="kpis">'+statCard('&#128293; A game plays now',nA,(D.spreads||[]).length+(D.totals||[]).length+' official spreads &amp; totals',{neon:true,cls:'g'})+
    statCard('Spreads &amp; totals record',o.n?recTxt(o):'0-0',o.n?sg(o.u,1)+'u &middot; '+sg(o.roi,1)+'%':'',{spark:spark(cumUnits(gl))})+
    statCard('Avg CLV',cl.length?sg(avg(cl),2)+' pts':'&ndash;','line when flagged vs the last line before tip')+
    statCard('Vs the close',cl.length?beat+' / '+cl.filter(function(x){return x===0;}).length+' / '+cl.filter(function(x){return x<0;}).length:'&ndash;',cl.length?'better / same / worse number than the last line before tip':'')+'</div>';}
function edgePanels(){var gl=gradedOfficial(function(r){return r.m!=='prop';});
  var by=function(m){return summ(gl.filter(function(r){return r.m===m;}).map(function(r){return {res:r.r,u:r.u};}));};
  var s=by('spread'),t=by('total'),recent=gl.slice(-12).reverse();
  var p1='<div class="panel"><h3>Live record</h3><div class="pn">Official spreads and totals, graded at the last line before tip, 1 unit each.</div><table class="mini"><tr><th></th><th class="num">Record</th><th class="num">Units</th><th class="num">ROI</th></tr>'+
    [['Spreads',s],['Totals',t]].map(function(x){var o=x[1];return '<tr><td>'+x[0]+'</td><td class="num">'+recTxt(o)+'</td><td class="num">'+uTxt(o,1)+'</td><td class="num">'+(o.roi==null?'&ndash;':sg(o.roi,1)+'%')+'</td></tr>';}).join('')+'</table>'+
    '<div class="note" style="margin-top:6px">Backtest vs openers: unders 10+ +14.4%, spreads 10+ +19.1%, both up every season.</div></div>';
  var p2='<div class="panel"><h3>Recent picks vs the close</h3><div class="pn">CLV in points: + = got a better number than the last line before tip.</div>'+(recent.length?'<table class="mini">'+recent.map(function(r){var c=clvOf(r);
      return '<tr><td>'+new Date(r.ko).toLocaleDateString([], {month:'numeric',day:'numeric'})+'</td><td>'+esc(trLabel(r,r.l0))+'</td><td class="num">'+resPill(r.r,r.st)+'</td><td class="num '+(c>0?'pos':c<0?'neg':'')+'">'+(c==null?'&ndash;':sg(c,1))+'</td></tr>';}).join('')+'</table>':'<div class="note">No graded picks yet.</div>')+
    '<button class="tab sm" style="margin-top:8px" onclick="window.__go(&quot;tracker&quot;)">Every play is in the Tracker &rarr;</button></div>';
  return '<div class="pd-two" style="margin-top:14px">'+p1+p2+'</div>';}
// ---- Overview
function pageOverview(){var all=gradedOfficial(),o=summ(all.map(function(r){return {res:r.r,u:r.u};})),A=all.filter(function(r){return r.g==='A';}),oa=summ(A.map(function(r){return {res:r.r,u:r.u};}));
  var gl=all.filter(function(r){return r.m!=='prop';}),cl=gl.map(clvOf).filter(function(x){return x!=null;}),now=Date.now();
  var props=propGroups(),aprops=props.filter(function(p){return p.official&&p.grade==='A'&&Date.parse(p.kickoff)>now;}).sort(function(a,b){return b.edge-a.edge;});
  var acard=(D.spreads||[]).filter(function(p){return p.grade==='A';}).map(function(p){return {p:p,l:'spreads'};}).concat((D.totals||[]).filter(function(p){return p.grade==='A';}).map(function(p){return {p:p,l:'totals'};}));
  var kp='<div class="kpis">'+statCard('Official record',o.n?recTxt(o):'0-0',o.n?sg(o.u,1)+'u &middot; '+sg(o.roi,1)+'% ROI':'',{spark:spark(cumUnits(all))})+
    statCard('&#128293; A plays',oa.n?recTxt(oa):'0-0',oa.n?sg(oa.u,1)+'u &middot; '+sg(oa.roi,1)+'%':'',{neon:true,spark:spark(cumUnits(A))})+
    statCard('Vs the close',cl.length?cl.filter(function(x){return x>0;}).length+' / '+cl.filter(function(x){return x===0;}).length+' / '+cl.filter(function(x){return x<0;}).length:'&ndash;',cl.length?'better / same / worse than the last line before tip &middot; avg '+sg(avg(cl),2)+' pts':'')+
    statCard('Today',(acard.length+aprops.length)+' A plays',acard.length+' spreads/totals &middot; '+aprops.length+' props')+'</div>';
  var card='<div class="panel"><h3>Official card</h3><div class="pn">Every &#128293; A still to tip. Tap a game line for the matchup, a prop for its details.</div>'+
    (acard.length?acard.map(function(x){return betRow(x.p,(x.l==='spreads'?D.spreads:D.totals).indexOf(x.p),x.l);}).join(''):'<div class="note">No A spreads or totals right now.</div>')+
    (aprops.length?'<h4 style="margin-top:12px">Props</h4><table class="mini">'+aprops.slice(0,S.ovall?100:12).map(function(p){return '<tr class="click" onclick="window.__ovProp(&quot;'+esc(p._key)+'&quot;)"><td>'+badge(p.grade)+' '+esc(p.player)+' <span class="note">'+esc(short(p.team))+'</span></td><td><span class="'+(p.side==='over'?'over':'under')+'">'+(p.side==='over'?'O':'U')+' '+p.line+'</span> '+esc(p.prop_market.toLowerCase())+'</td><td class="num">'+amer(p.price)+'</td><td class="num pos">'+sg(p.edge,1)+'%</td><td>'+muChip(p)+'</td><td class="note hide-m">'+new Date(p.kickoff).toLocaleTimeString([], {hour:'numeric',minute:'2-digit'})+'</td></tr>';}).join('')+'</table>'+
      (aprops.length>12&&!S.ovall?'<button class="tab sm" onclick="window.__set(&quot;ovall&quot;,true)">All '+aprops.length+' A props</button>':''):'')+'</div>';
  var near=(D.games||[]).map(function(g,i){var out=[];var sp=g.spread_play,tp=g.total_play;if(sp&&!sp.official&&sp.edge)out.push({g:g,i:i,m:'Spread',p:sp,lbl:short(sp.side==='home'?g.home:g.away)+' '+(function(){var l=sp.side==='home'?g.market_spread:-g.market_spread;return (l>0?'+':'')+l;})()});
      if(tp&&!tp.official&&tp.edge)out.push({g:g,i:i,m:'Total',p:tp,lbl:(tp.side==='under'?'Under ':'Over ')+g.market_total});return out;}).reduce(function(a,b){return a.concat(b);},[]).sort(function(a,b){return b.p.edge-a.p.edge;}).slice(0,6);
  var nearH='<div class="panel"><h3>Next-best edges</h3><div class="pn">The biggest edges that aren&rsquo;t official, and why not.</div>'+(near.length?'<table class="mini">'+near.map(function(x){return '<tr class="click" onclick="window.__mgOpen('+x.i+')"><td>'+x.m+'</td><td><b>'+esc(x.lbl)+'</b><div class="note">'+esc(short(x.g.away))+' at '+esc(short(x.g.home))+'</div></td><td class="num">'+x.p.edge+'</td><td class="note">'+esc(x.p.why_not||'')+'</td></tr>';}).join('')+'</table>':'<div class="note">Nothing close.</div>')+'</div>';
  var fav=favorites(props);
  var favH='<div class="panel"><h3>Model favorite props</h3>'+(fav.length?'<table class="mini">'+fav.slice(0,6).map(function(p){return '<tr class="click" onclick="window.__ovProp(&quot;'+esc(p._key)+'&quot;)"><td>'+muChip(p)+' '+esc(p.player)+'</td><td><span class="'+(p.side==='over'?'over':'under')+'">'+(p.side==='over'?'O':'U')+' '+p.line+'</span> '+esc(p.prop_market.toLowerCase())+'</td><td class="num">'+amer(p.price)+'</td><td class="num pos">'+sg(p.edge,1)+'%</td></tr>';}).join('')+'</table>':'<div class="note">None right now.</div>')+'</div>';
  var mk=function(m){return summ(all.filter(function(r){return r.m===m;}).map(function(r){return {res:r.r,u:r.u};}));};
  var acc=(D.lab||{}).accuracy||{};
  var cred='<div class="panel"><h3>Track record</h3><div class="pn">Live since 11/19 (official rules), graded from final scores and box scores. Backtest = walk-forward vs opening lines.</div><table class="mini"><tr><th></th><th class="num">Live record</th><th class="num">Units</th><th class="num">ROI</th></tr>'+
    [['Spreads','spread'],['Totals','total'],['Props','prop']].map(function(x){var q=mk(x[1]);return '<tr><td>'+x[0]+'</td><td class="num">'+recTxt(q)+'</td><td class="num">'+uTxt(q,1)+'</td><td class="num">'+(q.roi==null?'&ndash;':sg(q.roi,1)+'%')+'</td></tr>';}).join('')+'</table>'+
    '<div class="ovc"><div><div class="pd-l">Backtest: spreads 10+</div><div class="pd-v pos">+19.1%</div><div class="note">vs openers, up every season</div></div><div><div class="pd-l">Backtest: unders 10+</div><div class="pd-v pos">+14.4%</div><div class="note">vs openers, up every season</div></div>'+
    '<div><div class="pd-l">Margin error</div><div class="pd-v">'+(acc.margin_mae||'&ndash;')+'</div><div class="note">avg miss vs market '+(acc.market_spread_mae||'&ndash;')+' (the bar to beat)</div></div></div></div>';
  return '<div class="sh"><h2>Overview</h2><span class="sub">today&rsquo;s card &middot; results &middot; updated '+kick(D.meta.generated_at)+'</span></div>'+kp+
    '<div class="grid2" style="margin-top:14px"><div>'+card+changesPanel()+'</div><div>'+favH+nearH+cred+'</div></div>';}
window.__ovProp=function(k){S.pdet=k;S.pv='all';S.pq='';S.page='props';try{localStorage.setItem('cbb_page','props');}catch(e){}render();setTimeout(function(){var e=document.getElementById('pd-'+k.replace(/[^a-z0-9]/gi,''));if(e)e.scrollIntoView({block:'center'});},50);};
// ---- CLV panel for Model Performance
function clvPanel(){var gl=gradedOfficial(function(r){return r.m!=='prop';});var rows=gl.map(function(r){return {r:r,c:clvOf(r)};}).filter(function(x){return x.c!=null;});
  if(!rows.length)return '';var by=function(f){var L=rows.filter(f),c=L.map(function(x){return x.c;});return {n:L.length,avg:avg(c),beat:L.filter(function(x){return x.c>0;}).length,
    w:L.filter(function(x){return x.r.r==='W';}).length,l:L.filter(function(x){return x.r.r==='L';}).length};};
  var line=function(lbl,o){return '<tr><td>'+lbl+'</td><td class="num">'+o.n+'</td><td class="num '+(o.avg>0?'pos':o.avg<0?'neg':'')+'">'+(o.n?sg(o.avg,2):'&ndash;')+'</td><td class="num">'+(o.n?Math.round(o.beat/o.n*100)+'%':'&ndash;')+'</td><td class="num">'+o.w+'-'+o.l+'</td></tr>';};
  return '<div class="panel"><h3>Closing line value</h3><div class="pn">The line when the model flagged a play against the last line before tip. Beating the close is the best sign an edge is real; the backtest says the edge shows against openers, so this should stay positive.</div>'+
    '<table class="mini"><tr><th></th><th class="num">Plays</th><th class="num">Avg CLV</th><th class="num">Beat close</th><th class="num">Record</th></tr>'+line('Spreads',by(function(x){return x.r.m==='spread';}))+line('Totals',by(function(x){return x.r.m==='total';}))+
    line('Beat the close: line moved toward us after (CLV &gt; 0)',by(function(x){return x.c>0;}))+line('Line moved away from us after (CLV &lt; 0)',by(function(x){return x.c<0;}))+line('No move',by(function(x){return x.c===0;}))+'</table></div>';}
