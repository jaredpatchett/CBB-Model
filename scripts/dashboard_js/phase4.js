// ---- Phase 4 of the CFB-parity rebuild (12/2026): Injury Report, injury warnings, what changed since the last
// run, confidence tiers, matchup-grade and Model-favorites records, Totals page + breakdown, Model Performance by
// week, Tracker extras (export/import, tags, edit panel, add-a-play, grades file).
var INJ=D.injuries||[];
var BLOCK={'Out':1,'Out For Season':1,'IR':1,'Doubtful':1},WARN={'Questionable':1,'Game-Time Decision':1,'Day-To-Day':1};
function injPill(st){var c=BLOCK[st]?'neg':WARN[st]?'warn':'';return '<span class="ipill '+c+'">'+esc(st||'')+'</span>';}
// ---------------------------------------------------------------- Injury Report
window.__iq=function(v){S.iq=v;render();var e=document.getElementById('iq');if(e){e.focus();try{e.setSelectionRange(v.length,v.length);}catch(x){}}};
function keyOf(school,name){var L=((TT[school]||{}).lead)||[];for(var i=0;i<L.length;i++){var a=String(L[i][0]).toLowerCase().split(' '),b=String(name).toLowerCase().replace(/\./g,'').split(' ');
  if(a.length&&b.length&&a[0][0]===b[0][0]&&a[a.length-1]===b[b.length-1])return {rank:i+1,p:L[i]};}return null;}
function pageInjuries(){var today={};(D.games||[]).forEach(function(g){today[tName(g.home)]=g;today[tName(g.away)]=g;});
  var q=String(S.iq||'').toLowerCase(),st=S.ist||'all',by={},order=[];
  INJ.forEach(function(i){if(q&&(i.school+' '+i.player).toLowerCase().indexOf(q)<0)return;if(st==='out'&&!BLOCK[i.status])return;if(st==='q'&&!WARN[i.status])return;if(S.itoday&&!today[i.school])return;
    if(!by[i.school]){by[i.school]=[];order.push(i.school);}by[i.school].push(i);});
  order.sort(function(a,b){return (today[b]?1:0)-(today[a]?1:0)||(a<b?-1:1);});
  var head='<div class="sh"><h2>Injury Report</h2><span class="sub">'+INJ.length+' players &middot; from Covers&rsquo; college basketball page'+(D.injuries_at?' &middot; pulled '+kick(D.injuries_at):'')+'</span></div>';
  if(!INJ.length)return head+'<div class="empty">No injury list this run (the Covers page didn&rsquo;t load, or it&rsquo;s the first run since this was added). The model runs without it; nothing official depends on it except props for players listed Out.</div>';
  return head+'<div class="trk-tools"><input id="iq" class="f" placeholder="Search team or player" value="'+esc(S.iq||'')+'" oninput="window.__iq(this.value)">'+
    [['all','All'],['out','Out / Doubtful'],['q','Questionable']].map(function(x){return '<button class="tab'+(st===x[0]?' on':'')+'" onclick="window.__set(&quot;ist&quot;,&quot;'+x[0]+'&quot;)">'+x[1]+'</button>';}).join('')+
    '<button class="tab'+(S.itoday?' on':'')+'" onclick="window.__set(&quot;itoday&quot;,'+(!S.itoday)+')">Playing today</button></div>'+
    '<div class="card">'+(order.length?order.map(function(t){var g=today[t],e=TT[t]||{};return '<div class="grp">'+logo(t,22)+'<b style="color:var(--text)">'+esc(t)+'</b> <span>'+recTxt2(e)+(e.conf?' &middot; '+esc(e.conf):'')+'</span>'+(g?'<span class="tag new">'+esc(short(g.away))+' at '+esc(short(g.home))+', '+kick(g.kickoff)+'</span>':'')+'</div>'+
      by[t].map(function(i){var k=keyOf(t,i.player);return '<div class="irow"><div><b>'+esc(i.player)+'</b> <span class="note">'+esc(i.pos||'')+'</span>'+(k?' <span class="tag good" title="One of the team&rsquo;s top players by minutes">#'+k.rank+' in minutes &middot; '+f1(k.p[4])+' ppg</span>':'')+'</div>'+
        '<div>'+injPill(i.status)+'</div><div class="note">'+esc(i.injury||'')+(i.reported?' &middot; '+esc(i.reported):'')+(i.note?'<div>'+esc(i.note)+'</div>':'')+'</div></div>';}).join('');}).join(''):'<div class="empty">Nobody matches.</div>')+'</div>'+
    '<div class="pn" style="margin-top:8px">Entries come from team and media reports, not official filings, so treat them as strong hints. A player listed Out or Doubtful can&rsquo;t be an official prop. A questionable top player on our side of a Bet Card play turns the call to WAIT. Corrections go in config/injury_status_overrides.csv.</div>';}
function injList(L,team){if(!L||!L.length)return '<div class="note">Nobody on the report.</div>';
  return '<table class="mini">'+L.map(function(i){var tw=team&&typeof teamWithout==='function'?teamWithout(team,i.player):null;
    return '<tr><td>'+esc(i.player)+' <span class="note">'+esc(i.pos||'')+'</span>'+(i.key?' <span class="tag good">'+f1(i.key[1])+' min &middot; '+f1(i.key[2])+' ppg</span>':'')+
      (tw?'<div class="note">Team without him: '+tw.wo.w+'-'+tw.wo.l+', '+sg(tw.wo.mar,1)+' a game (with him '+tw.w.w+'-'+tw.w.l+', '+sg(tw.w.mar,1)+')</div>':'')+'</td><td>'+injPill(i.status)+'</td><td class="note">'+esc(i.injury||'')+(i.reported?' &middot; '+esc(i.reported):'')+'</td></tr>';}).join('')+'</table>'+
    (team&&BX[team]&&L.some(function(i){return teamWithout(team,i.player);})?'<button class="tab sm" style="margin-top:6px" onclick="window.__ooOpen(&quot;'+esc(team)+'&quot;)">On/Off for '+esc(short(team))+' &rarr;</button>':'');}
// injury read for a Bet Card play: WAIT if a top player on our side is questionable; a heads-up if one is out
function injRead(p){var g=D.games[gameOf(p)];if(!g)return null;var mine=p.market==='spread'?(p.side==='home'?g.inj_home:g.inj_away):(g.inj_home||[]).concat(g.inj_away||[]);
  var q=(mine||[]).filter(function(i){return i.key&&WARN[i.status];}),o=(mine||[]).filter(function(i){return i.key&&BLOCK[i.status];});
  if(!q.length&&!o.length)return null;return {q:q,o:o};}
// what changed since the last run
function changesPanel(filter){var C=(D.changes||[]).filter(filter||function(){return true;});if(!C.length)return '';
  var W={new:'NEW',dropped:'DROPPED',back:'BACK ON',line:'LINE',grade:'GRADE'};
  var lab=function(c){if(c.market==='prop')return esc(c.player)+' '+(c.side==='over'?'O':'U')+' '+c.line+' '+esc(String(c.prop_market||'').toLowerCase());
    if(c.market==='total')return (c.side==='under'?'Under ':'Over ')+c.line+' <span class="note">'+esc(short(c.away))+' at '+esc(short(c.home))+'</span>';
    var t=c.side==='home'?c.home:c.away,l=c.side==='home'?c.line:-c.line;return esc(short(t))+' '+(l>0?'+':'')+l+' <span class="note">vs '+esc(short(c.side==='home'?c.away:c.home))+'</span>';};
  var det=function(c){if(c.what==='line')return 'was '+c.was+(c.was_grade&&c.was_grade!==c.grade?', grade '+c.was_grade+' &rarr; '+c.grade:'');if(c.what==='grade')return c.was_grade+' &rarr; '+c.grade;if(c.what==='dropped')return 'no longer clears the rules'+(c.was!==c.line?' (line '+c.was+' &rarr; '+c.line+')':'');return c.edge!=null?(c.market==='prop'?sg(c.edge,1)+'%':c.edge+' pt')+' edge':'';};
  var order={new:0,back:1,line:2,grade:3,dropped:4};C=C.slice().sort(function(a,b){return order[a.what]-order[b.what]||(a.market<b.market?-1:1);});
  return '<div class="panel"><h3>Since the last run</h3><div class="pn">What the latest model run ('+kick(D.meta.generated_at)+') changed for plays still to tip.</div><table class="mini">'+
    C.slice(0,S.chall?200:14).map(function(c){return '<tr><td><span class="chg c-'+c.what+'">'+W[c.what]+'</span></td><td>'+badge(c.grade)+' '+lab(c)+'</td><td class="note">'+det(c)+'</td></tr>';}).join('')+'</table>'+
    (C.length>14&&!S.chall?'<button class="tab sm" onclick="window.__set(&quot;chall&quot;,true)">All '+C.length+' changes</button>':'')+'</div>';}
// ---------------------------------------------------------------- records that need the new log fields
function tierOf(wp){return wp==null?null:wp>=0.7?'High (70%+)':wp>=0.55?'Medium (55-70%)':'Low (under 55%)';}
function confidencePanel(){var L=(D.tracker||[]).filter(function(r){return r.m==='spread'&&!r.pre&&r.wp!=null&&(r.r==='W'||r.r==='L');});
  var rows=['High (70%+)','Medium (55-70%)','Low (under 55%)'].map(function(t){var o=summ(L.filter(function(r){return tierOf(r.wp)===t;}).map(function(r){return {res:r.r,u:r.u};}));
    return '<tr><td>'+t+'</td><td class="num">'+recTxt(o)+'</td><td class="num">'+uTxt(o,1)+'</td><td class="num">'+(o.roi==null?'&ndash;':sg(o.roi,1)+'%')+'</td></tr>';}).join('');
  return '<div class="panel"><h3>Spreads by model confidence</h3><div class="pn">The model&rsquo;s win % for the side it picked, at the time of the play. Logged from 12/8 on. In the backtest the model&rsquo;s win % ran about 10 points high, so watch whether High actually wins more.</div><table class="mini"><tr><th>Tier</th><th class="num">Record</th><th class="num">Units</th><th class="num">ROI</th></tr>'+rows+'</table>'+(L.length?'':'<div class="note">No graded spreads with a logged win % yet.</div>')+'</div>';}
function muRecordPanel(){var L=(D.tracker||[]).filter(function(r){return r.m==='prop'&&!r.pre&&r.mu&&(r.r==='W'||r.r==='L');});
  var g=S.prg||'A',f=function(r){return g==='all'||r.g===g;};
  var rows=['A+','A','B','C','D'].map(function(m){var o=summ(L.filter(function(r){return r.mu===m&&f(r);}).map(function(r){return {res:r.r,u:r.u};}));
    return o.n?'<tr><td>'+muChip({mu_letter:m,mu_score:'',side:''})+'</td><td class="num">'+recTxt(o)+'</td><td class="num">'+Math.round(o.w/Math.max(1,o.w+o.l)*100)+'%</td><td class="num">'+uTxt(o,1)+'</td><td class="num">'+sg(o.roi,1)+'%</td></tr>':'';}).join('');
  var F=(D.tracker||[]).filter(function(r){return r.fav&&!r.pre&&(r.r==='W'||r.r==='L');}),fo=summ(F.map(function(r){return {res:r.r,u:r.u};}));
  return '<div class="pd-two"><div class="panel"><h3>By matchup grade</h3><div class="pn">Official props'+(g==='all'?'':', '+g+' grade')+', by the matchup grade when flagged (logged from 12/8 on).</div>'+(rows?'<table class="mini"><tr><th></th><th class="num">W-L</th><th class="num">Hit</th><th class="num">Units</th><th class="num">ROI</th></tr>'+rows+'</table>':'<div class="note">No graded props with a logged matchup grade yet.</div>')+'</div>'+
    '<div class="panel"><h3>Model favorites</h3><div class="pn">Every prop that made the favorites list (official A, matchup A/A+, better than -150), graded.</div>'+(fo.n?'<div class="pd-v">'+recTxt(fo)+' <span class="'+(fo.u>=0?'pos':'neg')+'">'+sg(fo.u,1)+'u</span></div><div class="note">'+sg(fo.roi,1)+'% ROI &middot; '+Math.round(fo.w/Math.max(1,fo.w+fo.l)*100)+'% hit</div>':'<div class="note">Logging started 12/8; results show once they grade.</div>')+'</div></div>';}
// ---------------------------------------------------------------- weekly results (Mon-Sun, Arizona-ish local)
function weekKey(iso){var d=new Date(iso);var day=(d.getDay()+6)%7;d.setDate(d.getDate()-day);return d.toLocaleDateString('en-CA');}
function weeklyPanel(f,title){var L=gradedOfficial(f),by={},keys=[];L.forEach(function(r){var k=weekKey(r.ko);if(!by[k]){by[k]=[];keys.push(k);}by[k].push(r);});
  var run=0,rows=keys.map(function(k){var a=by[k],o=summ(a.map(function(r){return {res:r.r,u:r.u};})),oa=summ(a.filter(function(r){return r.g==='A';}).map(function(r){return {res:r.r,u:r.u};}));run+=o.u;
    var mk=function(m){var q=summ(a.filter(function(r){return r.m===m;}).map(function(r){return {res:r.r,u:r.u};}));return q.n?recTxt(q)+' <span class="'+(q.u>=0?'pos':'neg')+'">'+sg(q.u,1)+'</span>':'&ndash;';};
    return '<tr><td>Week of '+new Date(k+'T12:00:00').toLocaleDateString([], {month:'short',day:'numeric'})+'</td><td class="num hide-m">'+mk('spread')+'</td><td class="num hide-m">'+mk('total')+'</td><td class="num hide-m">'+mk('prop')+'</td><td class="num">'+(oa.n?recTxt(oa)+' <span class="'+(oa.u>=0?'pos':'neg')+'">'+sg(oa.u,1)+'</span>':'&ndash;')+'</td><td class="num">'+recTxt(o)+' '+uTxt(o,1)+'</td><td class="num '+(run>=0?'pos':'neg')+'">'+sg(run,1)+'u</td></tr>';}).reverse().join('');
  return '<div class="panel"><h3>'+(title||'By week')+'</h3><div class="pn">Official plays by the week they tipped (Monday to Sunday), 1 unit each, with the running total.</div>'+(rows?'<div class="tscroll"><table class="mini"><tr><th>Week</th><th class="num hide-m">Spreads</th><th class="num hide-m">Totals</th><th class="num hide-m">Props</th><th class="num">&#128293; A only</th><th class="num">All</th><th class="num">Running</th></tr>'+rows+'</table></div>':'<div class="note">No graded plays yet.</div>')+'</div>';}
// ---------------------------------------------------------------- Totals page (CFB parity)
function totalBreakdown(p){var g=D.games[gameOf(p)];if(!g)return '';var H=tOf(g.home)||{},A=tOf(g.away)||{},hs=H.s||{},as=A.s||{};
  var hS=(g.model_total+g.model_margin)/2,aS=(g.model_total-g.model_margin)/2,tp=(hs.r_tempo&&as.r_tempo)?(hs.r_tempo+as.r_tempo)/2:null;
  var lines=[];
  lines.push('<b>Forecast:</b> '+esc(short(g.home))+' '+Math.round(hS)+', '+esc(short(g.away))+' '+Math.round(aS)+' &middot; total '+f1(g.model_total)+' vs '+g.market_total+' ('+(p.side)+' by '+f1(Math.abs(g.model_total-g.market_total))+').');
  if(tp)lines.push('<b>Pace:</b> '+esc(short(g.home))+' '+f1(hs.r_tempo)+' and '+esc(short(g.away))+' '+f1(as.r_tempo)+' possessions per 40 (#'+((H.rk||{}).r_tempo||'?')+' and #'+((A.rk||{}).r_tempo||'?')+' fastest of '+NT+'): about '+f1(tp)+'. '+(tp<66?'Slow games mean fewer possessions and fewer points.':tp>71?'A fast pace works against an under.':'An average pace.'));
  if(hs.r_adj_off)lines.push('<b>Offense vs defense:</b> '+esc(short(g.home))+' scores '+f1(hs.r_adj_off)+' per 100 (#'+(H.rk||{}).r_adj_off+') against a #'+(A.rk||{}).r_adj_def+' defense; '+esc(short(g.away))+' '+f1(as.r_adj_off)+' (#'+(A.rk||{}).r_adj_off+') against a #'+(H.rk||{}).r_adj_def+' defense.');
  if(hs.r_three_rate_o!=null)lines.push('<b>Shooting profile:</b> threes are '+fmtS('r_three_rate_o',hs.r_three_rate_o)+' and '+fmtS('r_three_rate_o',as.r_three_rate_o)+' of their shots; more threes = more variance in the total.');
  var ir=injRead(p);if(ir)lines.push('<b>Injuries:</b> '+ir.o.concat(ir.q).map(function(i){return esc(i.player)+' ('+i.status+')';}).join(', ')+'. The model line doesn&rsquo;t adjust for these.');
  return '<div class="bd">'+lines.map(function(x){return '<p class="p">'+x+'</p>';}).join('')+drivers(g.drivers_total,'What moves the total (+ = more points)')+'</div>';}
function totalsEdgeRecord(){var L=gradedOfficial(function(r){return r.m==='total';});var tb=function(e){return e<7?'5-7':e<10?'7-10':'10+';};
  var rows=['10+','7-10','5-7'].map(function(t){var o=summ(L.filter(function(r){return tb(r.ed||0)===t;}).map(function(r){return {res:r.r,u:r.u};}));
    return '<tr><td>Unders '+t+' pts</td><td class="num">'+recTxt(o)+'</td><td class="num">'+uTxt(o,1)+'</td><td class="num">'+(o.roi==null?'&ndash;':sg(o.roi,1)+'%')+'</td></tr>';}).join('');
  return '<div class="panel"><h3>Live record by edge</h3><div class="pn">Official totals, graded at the last line before tip.</div><table class="mini"><tr><th></th><th class="num">Record</th><th class="num">Units</th><th class="num">ROI</th></tr>'+rows+'</table></div>';}
function pageTotals(){var arr=S.totShow==='a'?(D.totals||[]).filter(function(p){return p.grade==='A';}):(D.totals||[]);
  var open=S.topen;
  var rows=arr.map(function(p,i){var k='t'+(D.totals||[]).indexOf(p);return betRow(p,(D.totals||[]).indexOf(p),'totals')+'<div class="tbtn"><button class="tab sm" onclick="window.__set(&quot;topen&quot;,'+(open===k?'null':'&quot;'+k+'&quot;')+')">'+(open===k?'Hide breakdown':'Breakdown &amp; forecast')+'</button></div>'+(open===k?totalBreakdown(p):'');}).join('');
  var all=(D.games||[]).filter(function(g){return g.total_play&&g.total_play.edge!=null;}).sort(function(a,b){return b.total_play.edge-a.total_play.edge;}).slice(0,10);
  return '<div class="sh"><h2>Game Totals</h2><span class="sub">official unders &middot; one call per play &middot; tap for the forecast</span></div>'+
    '<div class="tabs"><button class="tab'+(S.totShow==='a'?' on':'')+'" onclick="window.__set(&quot;totShow&quot;,&quot;a&quot;)">&#128293; A plays</button><button class="tab'+(S.totShow!=='a'?' on':'')+'" onclick="window.__set(&quot;totShow&quot;,&quot;all&quot;)">All official</button></div>'+
    '<div class="grid2"><div><div class="card"><div class="grp"><span class="pill tot">TOTALS</span> official <span style="margin-left:auto">'+arr.length+'</span></div>'+(rows||'<div class="empty">No official totals right now.</div>')+'</div>'+changesPanel(function(c){return c.market==='total';})+'</div>'+
    '<div>'+totalsEdgeRecord()+'<div class="panel"><h3>Biggest total edges on the slate</h3><div class="pn">Official or not. Official = unders on totals under 155 (10+ pt edge = A, 5-10 = B). Overs and totals of 155+ are never official (backtest).</div><table class="mini">'+all.map(function(g){var tp=g.total_play;return '<tr class="click" onclick="window.__mgOpen('+D.games.indexOf(g)+')"><td>'+esc(short(g.away))+' at '+esc(short(g.home))+'</td><td>'+(tp.side==='under'?'U ':'O ')+g.market_total+'</td><td class="num">'+tp.edge+'</td><td>'+(tp.official?badge(tp.grade):'<span class="note">'+esc(tp.why_not||'')+'</span>')+'</td></tr>';}).join('')+'</table></div>'+
    '<div class="panel"><h3>Edge key &middot; unders</h3><div class="pn">How each edge size did in the backtest vs opening totals, by season.</div>'+edgeKey('total','under')+'</div><div class="panel"><h3>Edge key &middot; overs</h3>'+edgeKey('total','over')+'</div></div></div>';}
// ---------------------------------------------------------------- Tracker extras
window.__trkExport=function(){var blob=new Blob([JSON.stringify({version:2,exported:new Date().toISOString(),bets:trk()},null,1)],{type:'application/json'});
  var a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='cbb-tracker-'+new Date().toISOString().slice(0,10)+'.json';document.body.appendChild(a);a.click();setTimeout(function(){a.remove();},500);};
window.__trkImport=function(inp){var f=inp.files&&inp.files[0];if(!f)return;var rd=new FileReader();rd.onload=function(){var j;try{j=JSON.parse(rd.result);}catch(e){S.tmsg='That file is not valid JSON.';render();return;}
  var t=trk(),ids={};t.forEach(function(x){ids[x.id]=x;});
  if(j.grades){var n=0;j.grades.forEach(function(g){var r={win:'W',loss:'L',push:'P',W:'W',L:'L',P:'P'}[g.status];if(!r)return;t.forEach(function(x){if((g.id&&x.id===g.id)||(g.play&&String(x.label).indexOf(g.play)===0)){x.res=r;n++;}});});trkSave(t);S.tmsg='Applied '+n+' grades.';render();return;}
  var bets=j.bets||(Array.isArray(j)?j:null);if(!bets){S.tmsg='That file is not a tracker export.';render();return;}
  var add=0;bets.forEach(function(b){if(b&&b.id&&!ids[b.id]){t.push(b);ids[b.id]=b;add++;}});trkSave(t);S.tmsg='Imported '+add+' bets ('+(bets.length-add)+' already here).';render();};rd.readAsText(f);inp.value='';};
window.__tag=function(id,tag){tag=String(tag||'').trim();if(!tag)return;var t=trk();t.forEach(function(x){if(x.id===id){x.tags=x.tags||[];if(x.tags.indexOf(tag)<0)x.tags.push(tag);}});trkSave(t);render();};
window.__untag=function(id,tag){var t=trk();t.forEach(function(x){if(x.id===id)x.tags=(x.tags||[]).filter(function(y){return y!==tag;});});trkSave(t);render();};
window.__tset2=function(id,k,v){var t=trk();t.forEach(function(x){if(x.id===id){if(k==='stake'){var n=parseFloat(v);x.stake=isNaN(n)?null:n;}else x[k]=v;}});trkSave(t);render();};
window.__addPlay=function(){var g=function(i){return (document.getElementById(i)||{}).value||'';};var desc=g('ap-desc').trim();if(!desc){S.tmsg='Enter a description.';render();return;}
  var mk=g('ap-mk'),ln=parseFloat(g('ap-line')),pr=parseFloat(g('ap-odds'))||-110,dt=g('ap-date')||new Date().toISOString().slice(0,10);
  var t=trk();t.push({id:'manual|'+Date.now(),label:desc,grade:null,market:mk,kickoff:dt+'T19:00:00Z',line:isNaN(ln)?null:ln,price:pr,res:null,manual:1,at:new Date().toISOString()});trkSave(t);S.tadd=false;S.tmsg='Added.';render();};
var TAG_PRESETS=['Power play','PrizePicks','Betr','Onyx','Sportsbook','Half unit','Live'];
function trExtras(L){var tags={};trk().forEach(function(x){(x.tags||[]).forEach(function(t){tags[t]=1;});});
  return '<div class="trk-tools"><button class="tab sm" onclick="window.__trkExport()">Export (backup)</button><label class="tab sm" style="cursor:pointer">Import / grades file<input type="file" accept=".json,application/json" style="display:none" onchange="window.__trkImport(this)"></label>'+
    '<button class="tab sm'+(S.tadd?' on':'')+'" onclick="window.__set(&quot;tadd&quot;,'+(!S.tadd)+')">+ Add a play</button>'+
    (Object.keys(tags).length?'<select class="f" onchange="window.__set(&quot;ttag&quot;,this.value)"><option value="">All tags</option>'+Object.keys(tags).sort().map(function(t){return '<option'+(S.ttag===t?' selected':'')+'>'+esc(t)+'</option>';}).join('')+'</select>':'')+
    '<select class="f" onchange="window.__set(&quot;tst&quot;,this.value)">'+[['','All statuses'],['pending','Not graded yet'],['W','Wins'],['L','Losses'],['P','Pushes']].map(function(o){return '<option value="'+o[0]+'"'+((S.tst||'')===o[0]?' selected':'')+'>'+o[1]+'</option>';}).join('')+'</select>'+
    (S.tmsg?'<span class="note pos">'+esc(S.tmsg)+'</span>':'')+'</div>'+
    (S.tadd?'<div class="panel"><h3>Add a play</h3><div class="pn">For a bet the model didn&rsquo;t flag. Graded by hand (W/L/P).</div><div class="trk-tools"><input id="ap-desc" class="f" style="min-width:260px" placeholder="e.g. Houston -4.5, or 3-leg power play"><select id="ap-mk" class="f"><option value="spread">Spread</option><option value="total">Total</option><option value="prop">Prop</option><option value="other">Other</option></select>'+
      '<input id="ap-line" class="f sm" placeholder="line"><input id="ap-odds" class="f sm" placeholder="odds"><input id="ap-date" class="f" type="date"><button class="tab on" onclick="window.__addPlay()">Add</button></div></div>':'');}
function editPanel(x){var id=esc(JSON.stringify(x.id));return '<div class="tedit"><div class="trk-tools">'+
  '<span class="note">Stake $</span><input class="f sm" value="'+(x.stake==null?'':x.stake)+'" placeholder="'+(S.unit||100)+'" onchange=\'window.__tset2('+id+',"stake",this.value)\'>'+
  '<span class="note">Note</span><input class="f" style="min-width:220px" value="'+esc(x.note||'')+'" onchange=\'window.__tset2('+id+',"note",this.value)\'>'+
  '<span class="note">Tags</span>'+(x.tags||[]).map(function(t){return '<span class="tag">'+esc(t)+' <a href="javascript:void 0" onclick=\'window.__untag('+id+','+esc(JSON.stringify(t))+')\'>&times;</a></span>';}).join('')+
  TAG_PRESETS.filter(function(t){return (x.tags||[]).indexOf(t)<0;}).slice(0,5).map(function(t){return '<button class="tab sm" onclick=\'window.__tag('+id+','+esc(JSON.stringify(t))+')\'>+ '+t+'</button>';}).join('')+
  '<input class="f sm" style="width:90px" placeholder="new tag" onchange=\'window.__tag('+id+',this.value)\'></div></div>';}
