// ---- Research pages (12/2026, Phase 2 of the CFB-parity rebuild): Matchups workspace, Power Ratings,
// Defense vs Position. Descriptive only: the plays still come from the model's number against the market.
var TM=D.teams||{},TT=TM.T||{},NT=TM.n||0,TCATS=TM.cats||[];
var CATN={};TCATS.forEach(function(c){CATN[c[0]]=c;});
function tOf(n){return TT[SCHOOL[n]||n]||TT[n]||null;}
function tName(n){return SCHOOL[n]||n;}
function pctLike(k){return /efg|tov|orb|ftr|three_pct|three_rate/.test(k);}
function fmtS(k,v){if(v==null)return '&ndash;';if(pctLike(k))return (Math.abs(v)<2?(v*100):v).toFixed(1)+'%';return (Math.round(v*10)/10).toFixed(1);}
function rkCls(rk,n){n=n||NT;if(!rk||!n)return '';return rk<=n*0.25?'rk-top':rk>n*0.75?'rk-bot':'';}
function rkTxt(rk){return rk?'<span class="rk '+rkCls(rk)+'">#'+rk+'</span>':'';}
function recTxt2(t){return t&&t.rec?t.rec[0]+'-'+t.rec[1]:'';}
function noVig(mlh,mla){var f=function(p){p=Number(p);return p<0?-p/(-p+100):100/(p+100);};if(mlh==null||mla==null)return null;var a=f(mlh),b=f(mla);return a/(a+b);}
function own(n){n=String(n||'');return esc(n)+(/s$/i.test(n)?'&rsquo;':'&rsquo;s');}

// ---- Team logos (12/2026, Rod: "team logos would be nice"). Same source as the CFB dashboard (ESPN-hosted images
// linked from the stats feed's team list). A team with no logo, or one that fails to load, gets a badge in its
// colors with its initials instead, and isn't asked for again this visit.
var LOGO_BAD={};
function initials(n){var w=String(n||'').replace(/[^A-Za-z ]/g,' ').split(/\s+/).filter(Boolean);return (w.length>1?w[0][0]+w[1][0]:String(n||'?').slice(0,3)).toUpperCase();}
function tbadge(n,sz,e){var c=(e&&e.color)?'#'+String(e.color).replace('#',''):'#26332C',c2=(e&&e.color2)?'#'+String(e.color2).replace('#',''):'#F1F5F2';
  return '<span class="tlogo tb" style="width:'+sz+'px;height:'+sz+'px;font-size:'+Math.round(sz*0.38)+'px;background:'+esc(c)+';color:'+esc(c2)+'">'+esc((e&&e.abbr)||initials(n)).slice(0,4)+'</span>';}
window.__logoErr=function(img){var k=img.getAttribute('data-k');LOGO_BAD[k]=1;var sp=document.createElement('span');sp.innerHTML=tbadge(k,+img.getAttribute('width'),tOf(k)||TT[k]);img.replaceWith(sp.firstChild);};
function logo(n,sz){sz=sz||20;var e=tOf(n)||TT[n];var k=e?tName(n):n;if(!e||!e.logo||LOGO_BAD[k])return tbadge(k,sz,e);
  return '<img class="tlogo" src="'+esc(e.logo)+'" width="'+sz+'" height="'+sz+'" loading="lazy" alt="" data-k="'+esc(k)+'" onerror="window.__logoErr(this)">';}
function mkey(g){return g.home+'|'+g.away+'|'+g.kickoff;}
// ---------------------------------------------------------------- Power Ratings
window.__rq=function(v){S.rq=v;render();var e=document.getElementById('rq');if(e){e.focus();try{e.setSelectionRange(v.length,v.length);}catch(x){}}};
window.__rsort=function(k){if(S.rsort===k)S.rrev=!S.rrev;else{S.rsort=k;S.rrev=false;}render();};
function pageRatings(){if(!NT)return '<div class="sh"><h2>Power Ratings</h2></div><div class="empty">Ratings show after the next model run.</div>';
  var today={};(D.games||[]).forEach(function(g){today[tName(g.home)]=g;today[tName(g.away)]=g;});
  var confs={};Object.keys(TT).forEach(function(t){if(TT[t].conf)confs[TT[t].conf]=1;});
  var q=String(S.rq||'').toLowerCase(),sk=S.rsort||'net',cat=CATN[sk];
  var rows=Object.keys(TT).filter(function(t){var e=TT[t];return (!q||t.toLowerCase().indexOf(q)>=0)&&(!S.rconf||S.rconf==='ALL'||e.conf===S.rconf)&&(!S.rtoday||today[t]);});
  rows.sort(function(a,b){var x,y;if(sk==='team'){x=a;y=b;}else if(sk==='rec'){x=-(TT[a].rec[0]-TT[a].rec[1]);y=-(TT[b].rec[0]-TT[b].rec[1]);}else if(sk==='l5'){x=-(TT[a].l5m||-99);y=-(TT[b].l5m||-99);}
    else{x=(TT[a].rk||{})[sk]||1e9;y=(TT[b].rk||{})[sk]||1e9;}var r=x<y?-1:x>y?1:0;return S.rrev?-r:r;});
  var cols=[['net','Net'],['r_adj_off','Off'],['r_adj_def','Def'],['r_tempo','Tempo'],['r_efg_o','eFG%'],['r_efg_d','eFG% D'],['r_tov_o','TO%'],['r_tov_d','TO% forced'],['r_orb_o','OReb%'],['r_orb_d','OReb% D'],['r_ftr_o','FT rate'],['r_ftr_d','FT rate D'],['r_three_pct_o','3P%'],['r_three_pct_d','3P% D'],['prior_net','Last yr']];
  var th=function(k,l,cls){return '<th class="'+(cls||'num')+' sortable'+(sk===k?' on':'')+'" onclick="window.__rsort(&quot;'+k+'&quot;)">'+l+(sk===k?(S.rrev?' &uarr;':' &darr;'):'')+'</th>';};
  var body=rows.slice(0,S.rall?400:100).map(function(t){var e=TT[t],open=S.ropen===t,g=today[t];
    return '<tr class="click'+(open?' sel':'')+'" onclick="window.__set(&quot;ropen&quot;,'+(open?'null':'&quot;'+esc(t)+'&quot;')+')"><td class="num">'+((e.rk||{}).net||'')+'</td><td><span class="tcell">'+logo(t,24)+'<span><b>'+esc(t)+'</b>'+(g?' <span class="tag new" title="Plays today">TODAY</span>':'')+'<div class="note">'+esc(e.conf||'')+'</div></span></span></td><td class="num">'+recTxt2(e)+'</td>'+
      '<td class="num hide-m">'+(e.l5m!=null?'<span class="'+(e.l5m>=0?'pos':'neg')+'">'+e.l5[0]+'-'+e.l5[1]+' '+sg(e.l5m,1)+'</span>':'&ndash;')+'</td>'+
      cols.map(function(c,i){var v=(e.s||{})[c[0]],rk=(e.rk||{})[c[0]];return '<td class="num'+(i>3?' hide-m':'')+'">'+fmtS(c[0],v)+'<div class="rk2 '+rkCls(rk)+'">'+(rk?'#'+rk:'')+'</div></td>';}).join('')+'</tr>'+
      (open?'<tr><td colspan="'+(cols.length+4)+'" class="tdet">'+teamCard(t)+'</td></tr>':'');}).join('');
  return '<div class="sh"><h2>Power Ratings</h2><span class="sub">'+NT+' teams &middot; the model&rsquo;s own numbers going into each team&rsquo;s next game &middot; rank 1 = best for that unit</span></div>'+
    '<div class="trk-tools"><input id="rq" class="f" placeholder="Search team" value="'+esc(S.rq||'')+'" oninput="window.__rq(this.value)">'+
    '<select class="f" onchange="window.__set(&quot;rconf&quot;,this.value)"><option value="ALL">All conferences</option>'+Object.keys(confs).sort().map(function(c){return '<option'+(S.rconf===c?' selected':'')+'>'+esc(c)+'</option>';}).join('')+'</select>'+
    '<button class="tab'+(S.rtoday?' on':'')+'" onclick="window.__set(&quot;rtoday&quot;,'+(!S.rtoday)+')">Playing today</button></div>'+
    '<div class="card tscroll"><table class="rtab"><tr>'+th('net','#')+th('team','Team','')+th('rec','Record')+th('l5','Last 5','num hide-m')+cols.map(function(c,i){return th(c[0],c[1],'num'+(i>3?' hide-m':''));}).join('')+'</tr>'+body+'</table>'+
    (rows.length>100&&!S.rall?'<div style="padding:12px;text-align:center"><button class="tab" onclick="window.__set(&quot;rall&quot;,true)">Show all '+rows.length+'</button></div>':'')+'</div>'+
    '<div class="pn" style="margin-top:8px">Net = adjusted offense minus adjusted defense (points per 100 possessions, opponent-adjusted, recent games weighted more). Off/def ranks: 1 = best. Tempo ranks: 1 = fastest. Last 5 = record and average margin. Tap a team for its results and main players.</div>';}
function teamCard(t){var e=TT[t];if(!e)return '';
  return '<div class="pd-two"><div class="panel pd-p"><h4>Last games</h4><table class="mini">'+(e.last||[]).map(function(x){var w=x[3]>x[4];return '<tr><td>'+x[0].slice(5).replace('-','/')+'</td><td>'+(x[2]==='A'?'@ ':x[2]==='N'?'vs ':'vs ')+esc(x[1])+(x[2]==='N'?' <span class="note">(N)</span>':'')+'</td><td class="num"><b class="'+(w?'pos':'neg')+'">'+(w?'W':'L')+'</b> '+x[3]+'-'+x[4]+'</td></tr>';}).join('')+'</table>'+
    '<div class="note">'+(e.ppg!=null?'Scores '+e.ppg+', allows '+e.opp+' a game.':'')+'</div></div>'+
    '<div class="panel pd-p"><h4>Main players</h4>'+leadTable(e.lead)+'</div></div>';}
function leadTable(L){if(!L||!L.length)return '<div class="note">No box scores yet.</div>';
  return '<table class="mini"><tr><th>Player</th><th class="num">G</th><th class="num">Min</th><th class="num">Pts</th><th class="num">Reb</th><th class="num">Ast</th><th class="num">3PM</th></tr>'+
    L.map(function(p){return '<tr><td>'+esc(p[0])+' <span class="note">'+esc(p[1]||'')+'</span></td><td class="num">'+p[2]+'</td>'+[3,4,5,6,7].map(function(i){return '<td class="num">'+f1(p[i])+'</td>';}).join('')+'</tr>';}).join('')+'</table>';}
// ---------------------------------------------------------------- Matchups workspace
window.__mg=function(k){S.mg=k;render();window.scrollTo(0,0);};
window.__mgProps=function(k){S.pgame=k;S.pv='all';S.page='props';try{localStorage.setItem('cbb_page','props');}catch(e){}render();window.scrollTo(0,0);};
var MPAIRS=[['Efficiency','r_adj_off','r_adj_def','points per 100 possessions'],['Shooting','r_efg_o','r_efg_d','effective FG%'],['Turnovers','r_tov_o','r_tov_d','turnover rate'],
  ['Glass','r_orb_o','r_orb_d','offensive rebounding'],['Free throws','r_ftr_o','r_ftr_d','free-throw rate'],['3-point %','r_three_pct_o','r_three_pct_d','3-point shooting'],['3-point volume','r_three_rate_o','r_three_rate_d','share of shots from three']];
function pairAdv(o,d,ok,dk){var or=(o.rk||{})[ok],dr=(d.rk||{})[dk];if(!or||!dr||!NT)return null;return {or:or,dr:dr,adv:(dr-or)/NT};}   // + = offense better ranked
function sideTerms(g){var m=g.model_margin,fav=m>=0?'home':'away';return {fav:fav,team:fav==='home'?g.home:g.away,m:Math.abs(m)};}
function projector(g){if(!g.enough_games)return '<div class="note">Not enough games yet for one of these teams (the model needs 2+ this season).</div>';
  var st=sideTerms(g),mk=g.market_spread,mktFav=mk==null?null:(mk<=0?'home':'away'),mktM=mk==null?null:Math.abs(mk);
  var wp=st.fav==='home'?g.home_win_prob:1-g.home_win_prob,nv=noVig(g.ml_home,g.ml_away),mwp=nv==null?null:(st.fav==='home'?nv:1-nv);
  var mktTxt=mk==null?'no spread posted':(mktFav===st.fav?esc(short(st.team))+' by '+mktM:(mktM===0?'pick&rsquo;em':esc(short(mktFav==='home'?g.home:g.away))+' by '+mktM));
  return '<div class="proj"><div><div class="pd-l">Model</div><div class="pd-v">'+esc(short(st.team))+' by '+f1(st.m)+'</div><div class="note">wins '+(wp*100).toFixed(0)+'%</div></div>'+
    '<div><div class="pd-l">Market</div><div class="pd-v">'+mktTxt+'</div><div class="note">'+(mwp!=null?'wins '+(mwp*100).toFixed(0)+'% (no-vig moneyline)':'no moneyline')+'</div></div>'+
    '<div><div class="pd-l">Total</div><div class="pd-v">'+f1(g.model_total)+' <span class="note">vs '+(g.market_total==null?'&ndash;':g.market_total)+'</span></div><div class="note">'+(g.market_total!=null?(g.model_total>g.market_total?'over':'under')+' by '+f1(Math.abs(g.model_total-g.market_total)):'')+'</div></div></div>'+
    '<div class="note" style="margin-top:6px">Model win % runs about 10 points high in the backtest: read it as a ranking, not a true chance. Moneylines are never official.</div>';}
function playVerdict(g){var out=[];[['spread_play','Spread'],['total_play','Total']].forEach(function(x){var p=g[x[0]];if(!p)return;
  var lbl=x[1]==='Spread'?(p.side==='home'?short(g.home)+' '+(g.market_spread>0?'+':'')+g.market_spread:short(g.away)+' '+(-g.market_spread>0?'+':'')+(-g.market_spread)):(p.side==='under'?'Under ':'Over ')+g.market_total;
  out.push('<div class="verd '+(p.official?'on':'')+'"><div>'+(p.official?badge(p.grade):'<span class="tag">NO PLAY</span>')+'</div><div><b>'+x[1]+': '+esc(lbl)+'</b><div class="note">'+(p.official?p.edge+' pt edge'+(p.tier?' ('+p.tier+' tier)':'')+(p.move<0?' &middot; line moved against':p.move>0?' &middot; moved our way: bet small':''):esc(p.why_not||''))+'</div></div></div>');});
  return out.join('');}
// Team matchup, CFB style (12/16): pick a side with the tabs, each row says who has the edge.
function tmPill(rk){if(!rk)return '<span class="tm-pill is-na">&ndash;</span>';var q=rk/NT;return '<span class="tm-pill'+(q<=0.25?' is-top':q>0.75?' is-bot':'')+'" title="'+rk+' of '+NT+' D1 teams">#'+rk+'</span>';}
function tmSide(o,d){var wO=0,wD=0,n=0;MPAIRS.forEach(function(pr){var x=pairAdv(o,d,pr[1],pr[2]);if(!x)return;n++;if(x.adv>=0.2)wO++;else if(x.adv<=-0.2)wD++;});return {o:wO,d:wD,n:n};}
function catTable(g,H,A){var h=short(g.home),a=short(g.away),view=S.tmView==='home'?'home':'away';
  var offN=view==='away'?a:h,defN=view==='away'?h:a,O=view==='away'?A:H,Dd=view==='away'?H:A,offG=view==='away'?g.away:g.home,defG=view==='away'?g.home:g.away;
  var ab=function(t,n){return (t&&t.abbr)||initials(n);},offA=ab(O,offN),defA=ab(Dd,defN);
  var wins=tmSide(O,Dd);
  var rows=MPAIRS.map(function(pr){var x=pairAdv(O,Dd,pr[1],pr[2]);if(!x)return '';
    var w=Math.min(50,Math.abs(x.adv)*60).toFixed(1);
    var bar='<div class="tm-bar"><i class="tm-mid"></i><b class="'+(x.adv>=0?'is-o':'is-d')+'" style="'+(x.adv>=0?'right:50%':'left:50%')+';width:'+w+'%"></b></div>';
    var edge=x.adv>=0.2?'<span class="tm-edge is-o">'+esc(offA)+' O</span>':(x.adv<=-0.2?'<span class="tm-edge is-d">'+esc(defA)+' D</span>':'<span class="tm-edge">even</span>');
    return '<div class="tm-row"><div class="tm-lab">'+pr[0]+'</div><div class="tm-v">'+tmPill(x.or)+'<span>'+fmtS(pr[1],(O.s||{})[pr[1]])+'</span></div>'+bar+
      '<div class="tm-v is-r"><span>'+fmtS(pr[2],(Dd.s||{})[pr[2]])+'</span>'+tmPill(x.dr)+'</div><div class="tm-e">'+edge+'</div></div>';}).join('');
  var both=function(){var ah=tmSide(A,H),ha=tmSide(H,A),na=ah.o+ha.d,nh=ha.o+ah.d;
    var lead=na>nh?a:(nh>na?h:null);
    return '<div class="tm-over">'+(lead?'<b>'+esc(lead)+'</b> wins more of the matchups: ':'Even overall: ')+esc(a)+' '+na+' edges, '+esc(h)+' '+nh+' (offense and defense, both ends).</div>';};
  var tabs='<div class="tm-tabs"><button class="'+(view==='away'?'is-on':'')+'" onclick="window.__tmView(\'away\')">'+esc(a)+' O vs '+esc(h)+' D</button>'+
    '<button class="'+(view==='home'?'is-on':'')+'" onclick="window.__tmView(\'home\')">'+esc(h)+' O vs '+esc(a)+' D</button></div>';
  var sum='<div class="tm-sum"><div><b class="is-o">'+wins.o+'</b><span>'+esc(offN)+' offense edges</span></div><div><b>'+(wins.n-wins.o-wins.d)+'</b><span>even</span></div><div><b class="is-d">'+wins.d+'</b><span>'+esc(defN)+' defense edges</span></div></div>';
  var cols='<div class="tm-row tm-headrow"><div></div><div class="tm-lab tcell">'+logo(offG,18)+esc(offA)+' O</div><div></div><div class="tm-lab is-r tcell">'+esc(defA)+' D'+logo(defG,18)+'</div><div class="tm-lab is-r">Edge</div></div>';
  return both()+tabs+sum+cols+rows+'<div class="note" style="margin-top:8px">Ranks out of '+NT+' D1 teams (1 = best for that unit). An edge shows when one side ranks at least 20% of the field better; the bar leans toward whoever has it.</div>';}
window.__tmView=function(v){S.tmView=v;render();};
function breakdownText(g,H,A){var h=short(g.home),a=short(g.away),lines=[];
  var one=function(o,d,on,dn){var big=[];MPAIRS.forEach(function(pr){var x=pairAdv(o,d,pr[1],pr[2]);if(x&&Math.abs(x.adv)>=0.3)big.push([pr,x]);});
    big.sort(function(p,q){return Math.abs(q[1].adv)-Math.abs(p[1].adv);});
    if(!big.length)return '<b>'+esc(on)+' with the ball:</b> no unit has a clear advantage here.';
    return '<b>'+esc(on)+' with the ball:</b> '+big.slice(0,3).map(function(b){var pr=b[0],x=b[1];return x.adv>0?own(on)+' '+pr[3]+' (#'+x.or+') against '+own(dn)+' #'+x.dr+' defense in that area: <span class="pos">favors '+esc(on)+'</span>':
      own(dn)+' defense (#'+x.dr+' in '+pr[3]+') against '+own(on)+' #'+x.or+': <span class="neg">favors '+own(dn)+' defense</span>';}).join('; ')+'.';};
  lines.push(one(H,A,h,a));lines.push(one(A,H,a,h));
  var th=(H.s||{}).r_tempo,ta=(A.s||{}).r_tempo;if(th&&ta){var tp=(th+ta)/2;lines.push('<b>Pace:</b> '+esc(h)+' plays at '+f1(th)+' possessions per 40 (#'+((H.rk||{}).r_tempo||'?')+' fastest), '+esc(a)+' at '+f1(ta)+'. About '+f1(tp)+' expected: '+(tp>71?'a fast game, more possessions and more variance.':tp<66?'a slow, grinding game, fewer possessions and fewer points.':'an average pace.'));}
  if(g.neutral)lines.push('<b>Site:</b> neutral court, no home edge.');
  var dr=(g.drivers_spread||[]).slice(0,3);if(dr.length)lines.push('<b>What moves the model&rsquo;s spread:</b> '+dr.map(function(x){return esc(x[0])+' ('+sg(x[1],1)+' toward '+esc(x[1]>0?h:a)+')';}).join(', ')+'.');
  return lines.map(function(x){return '<p class="p">'+x+'</p>';}).join('');}
function drivers(list,title){if(!list||!list.length)return '';var mx=Math.max.apply(null,list.map(function(x){return Math.abs(x[1]);}))||1;
  return '<h4>'+title+'</h4>'+list.map(function(x){return '<div class="drv2"><span>'+esc(x[0])+'</span><div class="advbar"><span style="'+(x[1]>=0?'left:50%;width:'+(Math.abs(x[1])/mx*50)+'%;background:var(--neon)':'right:50%;width:'+(Math.abs(x[1])/mx*50)+'%;background:var(--blue)')+'"></span></div><b class="num">'+sg(x[1],1)+'</b></div>';}).join('');}
function pageMatchups(){var G=(D.games||[]).slice().sort(function(a,b){return a.kickoff<b.kickoff?-1:1;});
  if(!G.length)return '<div class="sh"><h2>Matchups</h2></div><div class="empty">No games posted yet.</div>';
  var sel=null;G.forEach(function(g){if(mkey(g)===S.mg)sel=g;});if(!sel)sel=G.filter(function(g){return Date.parse(g.kickoff)>Date.now();})[0]||G[0];
  var k=mkey(sel),H=tOf(sel.home)||{},A=tOf(sel.away)||{},h=short(sel.home),a=short(sel.away);
  var props=(D.props||[]).filter(function(p){return gkey(p)===k&&p.official;}).sort(function(x,y){return ({A:0,B:1,C:2}[x.grade]-{A:0,B:1,C:2}[y.grade])||(y.edge-x.edge);});
  var list='<div class="mlist">'+G.map(function(g){var on=mkey(g)===k,sp=g.spread_play&&g.spread_play.official,tp=g.total_play&&g.total_play.official;
    return '<div class="mli'+(on?' on':'')+'" onclick="window.__mg(&quot;'+esc(mkey(g))+'&quot;)"><div class="tcell">'+logo(g.away,18)+'<b>'+esc(short(g.away))+'</b> <span class="note">'+rkTxt(((tOf(g.away)||{}).rk||{}).net)+'</span></div><div class="tcell">'+logo(g.home,18)+'<b>'+esc(short(g.home))+'</b> <span class="note">'+rkTxt(((tOf(g.home)||{}).rk||{}).net)+'</span></div>'+
      '<div class="note">'+kick(g.kickoff)+(g.market_spread!=null?' &middot; '+(g.market_spread>0?'+':'')+g.market_spread:'')+(sp?' '+badge(g.spread_play.grade):'')+(tp?' <span class="pill tot">TOT</span>':'')+'</div></div>';}).join('')+'</div>';
  var head='<div class="mhead"><div><div class="play mlogos">'+logo(sel.away,40)+esc(a)+' <span class="note">'+(sel.neutral?'vs':'at')+'</span> '+logo(sel.home,40)+esc(h)+'</div><div class="note">'+kick(sel.kickoff)+(sel.neutral?' &middot; neutral site':'')+' &middot; '+esc(a)+' '+recTxt2(A)+(A.conf?' ('+esc(A.conf)+')':'')+' &middot; '+esc(h)+' '+recTxt2(H)+(H.conf?' ('+esc(H.conf)+')':'')+
    ' &middot; spread '+(sel.market_spread==null?'&ndash;':esc(h)+' '+(sel.market_spread>0?'+':'')+sel.market_spread)+' &middot; total '+(sel.market_total==null?'&ndash;':sel.market_total)+'</div></div></div>';
  var prH=props.length?'<table class="mini">'+props.map(function(p){return '<tr><td>'+badge(p.grade)+' '+esc(p.player)+' <span class="note">'+esc(short(p.team))+'</span></td><td><span class="'+(p.side==='over'?'over':'under')+'">'+(p.side==='over'?'O':'U')+' '+p.line+'</span> '+esc(p.prop_market.toLowerCase())+'</td><td class="num">'+amer(p.price)+'</td><td class="num pos">'+sg(p.edge,1)+'%</td><td>'+muChip(p)+'</td></tr>';}).join('')+'</table>':'<div class="note">No official props in this game.</div>';
  var body='<div class="panel"><h3>Model&rsquo;s play</h3>'+playVerdict(sel)+projector(sel)+'</div>'+
    '<div class="panel"><h3>Game breakdown</h3>'+breakdownText(sel,H,A)+'</div>'+
    '<div class="panel"><h3>Team matchup</h3>'+(NT?catTable(sel,H,A):'<div class="note">Team ranks show after the next model run.</div>')+'</div>'+
    '<div class="pd-two"><div class="panel">'+drivers(sel.drivers_spread,'What moves the spread (toward '+esc(h)+' = +)')+'</div><div class="panel">'+drivers(sel.drivers_total,'What moves the total (+ = more points)')+'</div></div>'+
    '<div class="pd-two"><div class="panel"><h3 class="tcell">'+logo(sel.away,28)+esc(a)+'</h3><h4>Main players</h4>'+leadTable(A.lead)+'<h4 style="margin-top:8px">Last games</h4>'+lastTable(A)+'</div><div class="panel"><h3 class="tcell">'+logo(sel.home,28)+esc(h)+'</h3><h4>Main players</h4>'+leadTable(H.lead)+'<h4 style="margin-top:8px">Last games</h4>'+lastTable(H)+'</div></div>'+
    '<div class="pd-two"><div class="panel"><h3>'+esc(a)+' injuries</h3>'+injList(sel.inj_away,sel.away_school)+'</div><div class="panel"><h3>'+esc(h)+' injuries</h3>'+injList(sel.inj_home,sel.home_school)+'</div></div>'+
    '<div class="panel"><h3>Props in this game</h3>'+prH+'<button class="tab sm" style="margin-top:8px" onclick="window.__mgProps(&quot;'+esc(k)+'&quot;)">Every prop in this game &rarr;</button></div>';
  return '<div class="sh"><h2>Matchups</h2><span class="sub">every game on the slate &middot; tap one</span></div><div class="mwrap">'+list+'<div class="mbody">'+head+body+'</div></div>';}
function lastTable(e){if(!e||!e.last||!e.last.length)return '<div class="note">No games yet.</div>';return '<table class="mini">'+e.last.slice(0,5).map(function(x){var w=x[3]>x[4];return '<tr><td>'+x[0].slice(5).replace('-','/')+'</td><td>'+(x[2]==='A'?'@ ':'vs ')+esc(x[1])+'</td><td class="num"><b class="'+(w?'pos':'neg')+'">'+(w?'W':'L')+'</b> '+x[3]+'-'+x[4]+'</td></tr>';}).join('')+'</table>';}
// ---------------------------------------------------------------- Defense vs Position
window.__dq=function(v){S.dq=v;render();var e=document.getElementById('dq');if(e){e.focus();try{e.setSelectionRange(v.length,v.length);}catch(x){}}};
function pageDvp(){var DV=D.dvp||{},pos=S.dpos||'G',st=S.dstat||'points',n=(DV._n||{})[pos]||0,avgv=((DV._avg||{})[pos]||{})[st];
  if(!n)return '<div class="sh"><h2>Defense vs Position</h2></div><div class="empty">Shows after the next model run.</div>';
  var view=S.dview||'tonight';
  var tabs='<div class="tabs">'+[['tonight','Tonight&rsquo;s props'],['rank','Defense rankings']].map(function(v){return '<button class="tab'+(view===v[0]?' on':'')+'" onclick="window.__set(&quot;dview&quot;,&quot;'+v[0]+'&quot;)">'+v[1]+'</button>';}).join('')+'</div>';
  var stn={points:'Points',rebounds:'Rebounds',assists:'Assists',threes:'Threes'};
  var head='<div class="sh"><h2>Defense vs Position</h2><span class="sub">what each defense gives up to guards, forwards and centers &middot; rank 1 = gives up the most</span></div>'+tabs;
  if(view==='rank'){var rows=Object.keys(DV).filter(function(t){return t[0]!=='_'&&DV[t][pos]&&DV[t][pos][st];}).map(function(t){var e=DV[t][pos];return {t:t,v:e[st],n:e.n};});
    rows.sort(function(a,b){return S.drev?b.v[1]-a.v[1]:a.v[1]-b.v[1];});var q=String(S.dq||'').toLowerCase();if(q)rows=rows.filter(function(r){return r.t.toLowerCase().indexOf(q)>=0;});
    var tonight={};(D.props||[]).forEach(function(p){tonight[p.opponent]=1;});
    return head+'<div class="trk-tools">'+['G','F','C'].map(function(p){return '<button class="tab'+(pos===p?' on':'')+'" onclick="window.__set(&quot;dpos&quot;,&quot;'+p+'&quot;)">'+({G:'Guards',F:'Forwards',C:'Centers'})[p]+'</button>';}).join('')+
      '<span style="width:8px"></span>'+Object.keys(stn).map(function(s){return '<button class="tab'+(st===s?' on':'')+'" onclick="window.__set(&quot;dstat&quot;,&quot;'+s+'&quot;)">'+stn[s]+'</button>';}).join('')+
      '<button class="tab" onclick="window.__set(&quot;drev&quot;,'+(!S.drev)+')">'+(S.drev?'Fewest allowed first':'Most allowed first')+'</button>'+
      '<input class="f" id="dq" placeholder="Search team" value="'+esc(S.dq||'')+'" oninput="window.__dq(this.value)"></div>'+
      '<div class="card tscroll"><table><tr><th class="num">Rank</th><th>Defense</th><th class="num">'+stn[st]+' allowed / game</th><th class="num">vs D1 avg</th><th class="num">vs usual</th><th class="num">Games</th></tr>'+
      rows.slice(0,S.dall?400:120).map(function(r){var v=r.v;return '<tr><td class="num"><span class="rk '+(v[1]<=n*0.25?'rk-hot':v[1]>n*0.75?'rk-cold':'')+'">#'+v[1]+'</span></td><td><span class="tcell">'+logo(r.t,20)+'<b>'+esc(r.t)+'</b>'+(tonight[r.t]?' <span class="tag new">TONIGHT</span>':'')+'</span></td><td class="num">'+f1(v[0])+'</td><td class="num '+(v[2]>0?'over':'under')+'">'+sg(v[2],0)+'%</td><td class="num '+(v[3]>0?'over':'under')+'">'+sg(v[3],0)+'%</td><td class="num">'+r.n+'</td></tr>';}).join('')+'</table>'+
      (rows.length>120&&!S.dall?'<div style="padding:12px;text-align:center"><button class="tab" onclick="window.__set(&quot;dall&quot;,true)">Show all '+rows.length+'</button></div>':'')+'</div>'+
      '<div class="pn" style="margin-top:8px">D1 average for '+({G:'guards',F:'forwards',C:'centers'})[pos]+': '+f1(avgv)+' a game. &ldquo;vs usual&rdquo; = against what those same offenses get in their other games, the fairer read early in the season. Green rank = gives up a lot (good for overs), red = stingy (good for unders). Positions are CBBD&rsquo;s G/F/C listings.</div>';}
  // tonight: every prop lined up against the opponent's numbers for that player's position
  var grp={},order=[];propGroups().forEach(function(p){var k=gkey(p);if(!grp[k]){grp[k]=[];order.push(k);}grp[k].push(p);});
  order.sort(function(a,b){return grp[a][0].kickoff<grp[b][0].kickoff?-1:1;});
  var body=order.map(function(k){var L=grp[k],g0=L[0];var byP={};L.forEach(function(p){(byP[p.player]=byP[p.player]||[]).push(p);});
    return '<div class="grp">'+logo(g0.away,18)+'<b style="color:var(--text)">'+esc(short(g0.away))+' at '+esc(short(g0.home))+'</b>'+logo(g0.home,18)+'<span>'+kick(g0.kickoff)+'</span></div>'+Object.keys(byP).map(function(pn){var P=byP[pn],p0=P[0];
      return '<div class="dvrow"><div><b>'+esc(pn)+'</b> <span class="note">'+esc(short(p0.team))+(p0.pos?' &middot; '+({G:'G',F:'F',C:'C'})[p0.pos]:'')+' vs '+esc(short(p0.opponent))+'</span></div><div class="dvchips">'+
        P.sort(function(a,b){return ['Points','Rebounds','Assists','Threes'].indexOf(a.prop_market)-['Points','Rebounds','Assists','Threes'].indexOf(b.prop_market);}).map(function(p){var d=dvpOf(p);
          return '<div class="dvc '+(p.official?p.grade:'')+'"><div class="note">'+p.prop_market+'</div><div><b class="'+(p.side==='over'?'over':'under')+'">'+(p.side==='over'?'O':'U')+' '+p.line+'</b> <span class="note">proj '+f1(p.model)+'</span></div>'+
            '<div class="note">'+(d?'D allows '+f1(d.allowed)+' &middot; <span class="rk '+(d.rankMost<=d.n*0.25?'rk-hot':d.rankMost>d.n*0.75?'rk-cold':'')+'">#'+d.rankMost+'</span>':'no read')+'</div><div>'+(p.official?badge(p.grade):'')+' '+muChip(p)+'</div></div>';}).join('')+'</div></div>';}).join('');}).join('');
  return head+'<div class="pn">One chip per stat: the official play if there is one, else the line the model likes most. &ldquo;D allows&rdquo; = what the opponent gives up a game to his position; rank 1 = gives up the most.</div><div class="card">'+(body||'<div class="empty">No props posted yet.</div>')+'</div>';}
