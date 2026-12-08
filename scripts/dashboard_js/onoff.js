// ---- On/Off (12/2026, Rod: "an on/off tool for injuries ... how certain players perform and their overall
// minutes played with a certain player injured"). From this season's box scores for every team on the slate
// (D.boxes): switch one or more players off, and every teammate's minutes and stats are split into games
// those players missed vs games they played, with the team's record, margin, scoring and pace both ways.
// A player 'missed' a game when his team played and he has no line in the box score.
var BX=D.boxes||{};
function ilKey(n){var p=String(n||'').toLowerCase().replace(/[.'’]/g,'').replace(/\b(jr|sr|ii|iii|iv)\b/g,'').split(/\s+/).filter(Boolean);return p.length>1?p[0][0]+'|'+p[p.length-1]:null;}
function boxAid(team,name){var b=BX[team];if(!b)return null;var k=ilKey(name);for(var a in b.p){if(ilKey(b.p[a][0])===k)return a;}return null;}
function teamInj(team){var L=[];(D.games||[]).forEach(function(g){if(g.home_school===team)L=L.concat(g.inj_home||[]);if(g.away_school===team)L=L.concat(g.inj_away||[]);});
  if(!L.length)INJ.forEach(function(i){if(i.school===team)L.push(i);});var seen={};return L.filter(function(i){if(seen[i.player])return false;seen[i.player]=1;return true;});}
// split games by whether every 'off' player missed (without) or every one played (with)
function splitGames(team,off){var b=BX[team];if(!b)return null;var played={};b.s.forEach(function(r){(played[r[0]]=played[r[0]]||{})[r[1]]=1;});
  var w=[],wo=[];b.g.forEach(function(g,i){var pl=played[i]||{},on=off.filter(function(a){return pl[a];}).length;if(on===0)wo.push(i);else if(on===off.length)w.push(i);});return {w:w,wo:wo};}
function avgLine(rows,ix){var v=rows.map(function(r){return r[ix];}).filter(function(x){return x!=null;});return v.length?v.reduce(function(a,b){return a+b;},0)/v.length:null;}
function playerSplit(team,aid,sp){var b=BX[team],W={},WO={};sp.w.forEach(function(i){W[i]=1;});sp.wo.forEach(function(i){WO[i]=1;});
  var rw=b.s.filter(function(r){return r[1]===aid&&W[r[0]];}),ro=b.s.filter(function(r){return r[1]===aid&&WO[r[0]];});
  var f=function(rows,n){return {g:rows.length,of:n,min:avgLine(rows,2),pts:avgLine(rows,3),reb:avgLine(rows,4),ast:avgLine(rows,5),tpm:avgLine(rows,6),st:rows.filter(function(r){return r[7];}).length,rows:rows};};
  return {w:f(rw,sp.w.length),wo:f(ro,sp.wo.length)};}
function teamSplit(team,idx){var b=BX[team],G=idx.map(function(i){return b.g[i];});var w=G.filter(function(g){return g[4]>g[5];}).length;
  var pos=G.map(function(g){return g[6];}).filter(function(x){return x;});
  return {n:G.length,w:w,l:G.length-w,mar:G.length?avgLine(G.map(function(g){return [g[4]-g[5]];}),0):null,pf:avgLine(G,4),pa:avgLine(G,5),pace:pos.length?pos.reduce(function(a,b){return a+b;},0)/pos.length:null};}
function dlt(a,b,d){if(a==null||b==null)return '';var x=b-a;if(Math.abs(x)<0.05)return '';return ' <span class="'+(x>0?'pos':'neg')+'">'+(x>0?'+':'')+x.toFixed(d==null?1:d)+'</span>';}
window.__ooTeam=function(t){S.ooteam=t;S.ooff=null;render();};
window.__ooTog=function(a){var o=(S.ooff||[]).slice(),i=o.indexOf(a);if(i>=0)o.splice(i,1);else o.push(a);S.ooff=o;render();};
function defaultOff(team){var b=BX[team];if(!b)return [];return teamInj(team).filter(function(i){return BLOCK[i.status]||WARN[i.status];}).map(function(i){return boxAid(team,i.player);}).filter(Boolean);}
function pageOnOff(){var teams=Object.keys(BX);
  var head='<div class="sh"><h2>On / Off</h2><span class="sub">how a team and every teammate change when a player sits &middot; this season&rsquo;s box scores</span></div>';
  if(!teams.length)return head+'<div class="empty">Shows after the next model run (box scores for every team on the slate).</div>';
  head+=todaysImpact();
  var injTeams=teams.filter(function(t){return defaultOff(t).length;});
  teams.sort(function(a,b){return (injTeams.indexOf(b)>=0)-(injTeams.indexOf(a)>=0)||(a<b?-1:1);});
  var team=S.ooteam&&BX[S.ooteam]?S.ooteam:(injTeams[0]||teams[0]);var b=BX[team];
  if(S.ooff==null||S.ooteam!==team){S.ooteam=team;S.ooff=defaultOff(team);}
  var off=S.ooff.filter(function(a){return b.p[a];});
  var tot={};b.s.forEach(function(r){tot[r[1]]=(tot[r[1]]||0)+(r[2]||0);});
  var gp={};b.s.forEach(function(r){gp[r[1]]=(gp[r[1]]||0)+1;});
  var roster=Object.keys(b.p).sort(function(x,y){return (tot[y]||0)-(tot[x]||0);});
  var inj={};teamInj(team).forEach(function(i){var a=boxAid(team,i.player);if(a)inj[a]=i;});
  var G=(D.games||[]).slice().sort(function(x,y){return x.kickoff<y.kickoff?-1:1;}),seenT={};
  var opt=function(t){seenT[t]=1;var ni=defaultOff(t).length;return '<option value="'+esc(t)+'"'+(t===team?' selected':'')+'>'+esc(t)+(ni?' &middot; '+ni+' on injury report':'')+'</option>';};
  var groups=G.map(function(g){var a=g.away_school,h=g.home_school;if(!BX[a]&&!BX[h])return '';return '<optgroup label="'+esc(short(g.away))+' at '+esc(short(g.home))+', '+esc(kick(g.kickoff))+'">'+(BX[a]?opt(a):'')+(BX[h]?opt(h):'')+'</optgroup>';}).join('');
  var rest=teams.filter(function(t){return !seenT[t];});
  var gm=G.filter(function(g){return g.home_school===team||g.away_school===team;})[0];
  var sel='<div class="trk-tools"><span class="tcell">'+logo(team,28)+'</span><select class="f" onchange="window.__ooTeam(this.value)">'+groups+(rest.length?'<optgroup label="Props only">'+rest.map(opt).join('')+'</optgroup>':'')+'</select>'+
    '<span class="note">'+b.g.length+' games this season'+(gm?' &middot; today: '+esc(short(gm.away))+' at '+esc(short(gm.home))+', '+kick(gm.kickoff)+(gm.market_spread!=null?' &middot; '+esc(short(gm.home))+' '+(gm.market_spread>0?'+':'')+gm.market_spread:''):'')+'</span>'+
    (gm?'<button class="tab sm" onclick="window.__mgOpen('+D.games.indexOf(gm)+')">Matchup &rarr;</button>':'')+'</div>';
  var chips='<div class="panel"><h3>Switch players off</h3><div class="pn">Tap a player to see the team without him (players on today&rsquo;s injury report start switched off). With two or more off, &ldquo;without&rdquo; = games all of them missed.</div><div class="oochips">'+
    roster.map(function(a){var on=off.indexOf(a)>=0,i=inj[a];return '<button class="oochip'+(on?' off':'')+'" onclick="window.__ooTog(&quot;'+a+'&quot;)"><b>'+esc(b.p[a][0])+'</b> <span class="note">'+esc(b.p[a][1]||'')+' &middot; '+gp[a]+' gp &middot; '+((tot[a]||0)/Math.max(1,gp[a])).toFixed(1)+' min</span>'+(i?' '+injPill(i.status):'')+(on?' <span class="ootag">OFF</span>':'')+'</button>';}).join('')+'</div></div>';
  if(!off.length)return head+sel+chips+'<div class="empty">Switch a player off to see the splits.</div>';
  var sp=splitGames(team,off),tw=teamSplit(team,sp.w),two=teamSplit(team,sp.wo);
  var names=off.map(function(a){return esc(b.p[a][0]);}).join(' + ');
  if(!sp.wo.length)return head+sel+chips+'<div class="empty">'+(off.length>1?names+' haven&rsquo;t all missed the same game':names+' hasn&rsquo;t missed a game')+' this season, so there&rsquo;s no &ldquo;without&rdquo; split yet. '+(off.length>1?'Try switching one off at a time.':'')+'</div>';
  var small=sp.wo.length<3?'<div class="demo" style="margin-top:10px">Only '+sp.wo.length+' game'+(sp.wo.length===1?'':'s')+' without '+names+' this season: a small sample, read it as a hint.</div>':'';
  var tcard='<div class="panel"><h3>'+esc(short(team))+' with vs without '+names+'</h3>'+small+
    '<table class="mini"><tr><th></th><th class="num">With</th><th class="num">Without</th></tr>'+
    '<tr><td>Games</td><td class="num">'+tw.n+'</td><td class="num">'+two.n+'</td></tr>'+
    '<tr><td>Record</td><td class="num">'+tw.w+'-'+tw.l+'</td><td class="num">'+two.w+'-'+two.l+'</td></tr>'+
    '<tr><td>Avg margin</td><td class="num">'+sg(tw.mar,1)+'</td><td class="num">'+sg(two.mar,1)+dlt(tw.mar,two.mar)+'</td></tr>'+
    '<tr><td>Points scored</td><td class="num">'+f1(tw.pf)+'</td><td class="num">'+f1(two.pf)+dlt(tw.pf,two.pf)+'</td></tr>'+
    '<tr><td>Points allowed</td><td class="num">'+f1(tw.pa)+'</td><td class="num">'+f1(two.pa)+(two.pa!=null&&tw.pa!=null?' <span class="'+(two.pa-tw.pa>0?'neg':'pos')+'">'+sg(two.pa-tw.pa,1)+'</span>':'')+'</td></tr>'+
    '<tr><td>Pace (possessions)</td><td class="num">'+f1(tw.pace)+'</td><td class="num">'+f1(two.pace)+dlt(tw.pace,two.pace)+'</td></tr></table>'+
    '<div class="note" style="margin-top:6px">Without games: '+sp.wo.map(function(i){var g=b.g[i];return g[1].slice(5).replace('-','/')+' '+(g[3]==='A'?'@ ':'vs ')+esc(g[2])+' '+(g[4]>g[5]?'W':'L')+' '+g[4]+'-'+g[5];}).join(' &middot; ')+'</div></div>';
  // teammates
  var mates=roster.filter(function(a){return off.indexOf(a)<0;}).map(function(a){return {a:a,s:playerSplit(team,a,sp)};}).filter(function(x){return x.s.w.g+x.s.wo.g>0;});
  mates.sort(function(x,y){return ((y.s.wo.min||0)-(y.s.w.min||0))-((x.s.wo.min||0)-(x.s.w.min||0));});
  var props={};(D.props||[]).forEach(function(p){var pa=boxAid(team,p.player);if(pa&&off.indexOf(pa)>=0)return;if(p.team===team&&(p.official||!props[p.player+'|'+p.prop_market]))props[p.player+'|'+p.prop_market]=p;});
  var tbl='<div class="panel"><h3>Every teammate, with vs without</h3><div class="pn">Per game in the games he played. Sorted by the biggest jump in minutes. Green = goes up without '+names+'.</div><div class="tscroll"><table class="mini oo"><tr><th>Player</th><th class="num">GP w / w/o</th><th class="num">Starts w/o</th><th class="num">Min</th><th class="num">Pts</th><th class="num">Reb</th><th class="num">Ast</th><th class="num">3PM</th></tr>'+
    mates.map(function(x){var w=x.s.w,o=x.s.wo,c=function(k){return '<td class="num">'+f1(w[k])+' &rarr; <b>'+f1(o[k])+'</b>'+dlt(w[k],o[k])+'</td>';};
      return '<tr><td>'+esc(b.p[x.a][0])+' <span class="note">'+esc(b.p[x.a][1]||'')+'</span>'+(inj[x.a]?' '+injPill(inj[x.a].status):'')+'</td><td class="num">'+w.g+' / '+o.g+'</td><td class="num">'+o.st+'/'+o.g+'</td>'+c('min')+c('pts')+c('reb')+c('ast')+c('tpm')+'</tr>';}).join('')+'</table></div></div>';
  // today's prop lines vs the without split
  var pk=Object.keys(props);
  var ptab=pk.length?'<div class="panel"><h3>Today&rsquo;s props, in games without '+names+'</h3><div class="pn">Each player&rsquo;s line against what he did in the games '+names+' missed.</div><table class="mini"><tr><th>Prop</th><th class="num">Model</th><th class="num">Avg with</th><th class="num">Avg without</th><th class="num">Hit at the line, without</th></tr>'+
    pk.map(function(k){var p=props[k],a=boxAid(team,p.player);if(!a)return '';var s=playerSplit(team,a,sp),ix={Points:3,Rebounds:4,Assists:5,Threes:6}[p.prop_market];
      var vals=s.wo.rows.map(function(r){return r[ix];}),hr=hitRate(vals,p.line,p.side),aw=avgLine(s.w.rows,ix),ao=avgLine(s.wo.rows,ix);
      return '<tr><td>'+(p.official?badge(p.grade):'')+' '+esc(p.player)+' <span class="'+(p.side==='over'?'over':'under')+'">'+(p.side==='over'?'O':'U')+' '+p.line+'</span> '+esc(p.prop_market.toLowerCase())+'</td><td class="num">'+f1(p.model)+'</td><td class="num">'+f1(aw)+'</td><td class="num"><b>'+f1(ao)+'</b>'+dlt(aw,ao)+'</td><td class="num">'+(hr.n?hr.h+'/'+hr.n:'&ndash;')+'</td></tr>';}).join('')+'</table>'+
    '<div class="note" style="margin-top:6px">The model doesn&rsquo;t know who&rsquo;s out; it only sees his recent numbers. When a big piece sits, this table is the check on its projection.</div></div>':'';
  return head+sel+chips+(ptab?'<div class="grid2"><div>'+tcard+'</div><div>'+ptab+'</div></div>':tcard)+tbl;}
// prop Details: his numbers in games each injured teammate missed
function propOnOff(p){var team=p.team;if(!BX[team])return '';var me=boxAid(team,p.player);if(!me)return '';
  var L=teamInj(team).filter(function(i){return (BLOCK[i.status]||WARN[i.status])&&ilKey(i.player)!==ilKey(p.player);});
  var ix={Points:3,Rebounds:4,Assists:5,Threes:6}[p.prop_market],rows=[];
  L.forEach(function(i){var a=boxAid(team,i.player);if(!a)return;var sp=splitGames(team,[a]);if(!sp.wo.length)return;var s=playerSplit(team,me,sp);
    var vals=s.wo.rows.map(function(r){return r[ix];}),hr=hitRate(vals,p.line,p.side);
    rows.push('<tr><td>'+esc(i.player)+' '+injPill(i.status)+'</td><td class="num">'+s.wo.g+'</td><td class="num">'+f1(s.w.min)+' &rarr; '+f1(s.wo.min)+'</td><td class="num">'+f1(avgLine(s.w.rows,ix))+' &rarr; <b>'+f1(avgLine(s.wo.rows,ix))+'</b></td><td class="num">'+(hr.n?hr.h+'/'+hr.n:'&ndash;')+'</td></tr>');});
  if(!rows.length)return '';
  return '<div class="panel pd-p"><h4>Without injured teammates</h4><table class="mini"><tr><th>Teammate out</th><th class="num">Games</th><th class="num">His min</th><th class="num">His '+STAT_SHORT[p.prop_market]+'</th><th class="num">Hit at '+p.line+' ('+p.side+')</th></tr>'+rows.join('')+'</table>'+
    '<button class="tab sm" style="margin-top:6px" onclick="window.__ooOpen(&quot;'+esc(team)+'&quot;)">Open On/Off for '+esc(short(team))+' &rarr;</button></div>';}
window.__ooOpen=function(t){S.ooteam=t;S.ooff=null;S.page='onoff';try{localStorage.setItem('cbb_page','onoff');}catch(e){}render();window.scrollTo(0,0);};
// ---- On/Off tied to today's board (12/2026, Rod: "turn that on/off to games being played today ... or props that
// are on the model ... transparency and continuity"). One read per prop: for each injured teammate (Out / Doubtful /
// Questionable) who has missed games, his hit rate at today's line in those games. Cached per prop.
var OO_CACHE={};
function propWithout(p){var k=p._key||pkey(p);if(OO_CACHE[k]!==undefined)return OO_CACHE[k];var team=p.team,out=null;
  if(BX[team]){var me=boxAid(team,p.player),ix={Points:3,Rebounds:4,Assists:5,Threes:6}[p.prop_market];
    if(me){var L=teamInj(team).filter(function(i){return (BLOCK[i.status]||WARN[i.status])&&ilKey(i.player)!==ilKey(p.player);});
      L.forEach(function(i){var a=boxAid(team,i.player);if(!a)return;var sp=splitGames(team,[a]);if(!sp.wo.length)return;var s=playerSplit(team,me,sp);if(!s.wo.g)return;
        var hr=hitRate(s.wo.rows.map(function(r){return r[ix];}),p.line,p.side),aw=avgLine(s.w.rows,ix),ao=avgLine(s.wo.rows,ix);
        var r={who:i.player,status:i.status,key:!!i.key,n:s.wo.g,hr:hr,aw:aw,ao:ao,mw:s.w.min,mo:s.wo.min,aid:a};
        // the read that matters most: the injured player with the most missed games, key players first
        if(!out||(r.key&&!out.key)||(r.key===out.key&&r.n>out.n))out=r;});}}
  OO_CACHE[k]=out;return out;}
function lastName(n){var p=String(n||'').replace(/\b(Jr|Sr|II|III|IV)\.?$/,'').trim().split(/\s+/);return p[p.length-1];}
function woChip(p){var w=propWithout(p);if(!w||!w.hr.n)return '';var pct=w.hr.h/w.hr.n,c=w.hr.n<2?'':pct>=0.6?'good':pct<0.4?'bad':'';
  return '<span class="tag '+c+'" title="'+esc(w.who)+' ('+w.status+') missed '+w.n+' games: '+p.side+' '+p.line+' hit '+w.hr.h+' of '+w.hr.n+'; his avg '+f1(w.aw)+' with, '+f1(w.ao)+' without">w/o '+esc(lastName(w.who))+' '+w.hr.h+'/'+w.hr.n+'</span>';}
function todaysImpact(){var rows=propGroups().filter(function(p){return Date.parse(p.kickoff)>Date.now()-3*3600e3;}).map(function(p){return {p:p,w:propWithout(p)};}).filter(function(x){return x.w&&x.w.hr.n;});
  rows.sort(function(a,b){return (b.p.official-a.p.official)||({A:0,B:1,C:2}[a.p.grade]-{A:0,B:1,C:2}[b.p.grade])||(b.w.n-a.w.n);});
  if(!rows.length)return '<div class="panel"><h3>Today&rsquo;s props with a teammate out</h3><div class="note">No prop on today&rsquo;s board has an injured teammate who&rsquo;s missed a game this season.</div></div>';
  return '<div class="panel"><h3>Today&rsquo;s props with a teammate out</h3><div class="pn">Every prop on today&rsquo;s board whose team has someone on the injury report who&rsquo;s already missed games. The model doesn&rsquo;t know who&rsquo;s out, so this is the check on its number. Green = the without games back the model&rsquo;s side, red = they don&rsquo;t.</div><div class="tscroll"><table class="mini"><tr><th>Prop</th><th class="num">Model</th><th>Teammate out</th><th class="num">His min w &rarr; w/o</th><th class="num">His avg w &rarr; w/o</th><th class="num">Hit at line w/o</th><th></th></tr>'+
    rows.slice(0,S.ooall?300:25).map(function(x){var p=x.p,w=x.w,pct=w.hr.h/w.hr.n,c=w.hr.n<2?'':pct>=0.6?'pos':pct<0.4?'neg':'';
      return '<tr><td>'+logo(p.team,18)+' '+(p.official?badge(p.grade):'<span class="note">not official</span>')+' '+esc(p.player)+' <span class="'+(p.side==='over'?'over':'under')+'">'+(p.side==='over'?'O':'U')+' '+p.line+'</span> '+esc(p.prop_market.toLowerCase())+' <span class="note">'+new Date(p.kickoff).toLocaleTimeString([], {hour:'numeric',minute:'2-digit'})+'</span></td>'+
        '<td class="num">'+f1(p.model)+'</td><td>'+esc(w.who)+' '+injPill(w.status)+' <span class="note">'+w.n+' gm</span></td><td class="num">'+f1(w.mw)+' &rarr; '+f1(w.mo)+'</td><td class="num">'+f1(w.aw)+' &rarr; <b>'+f1(w.ao)+'</b>'+dlt(w.aw,w.ao)+'</td><td class="num '+c+'"><b>'+w.hr.h+'/'+w.hr.n+'</b></td>'+
        '<td><button class="tab sm" onclick="window.__ooOpen(&quot;'+esc(p.team)+'&quot;)">On/Off</button></td></tr>';}).join('')+'</table></div>'+
    (rows.length>25&&!S.ooall?'<button class="tab sm" onclick="window.__set(&quot;ooall&quot;,true)">All '+rows.length+'</button>':'')+'</div>';}
// team record without an injured key player (Matchups injuries panel)
function teamWithout(team,player){if(!BX[team])return null;var a=boxAid(team,player);if(!a)return null;var sp=splitGames(team,[a]);if(!sp.wo.length)return null;
  return {wo:teamSplit(team,sp.wo),w:teamSplit(team,sp.w)};}
