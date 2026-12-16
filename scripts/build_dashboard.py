#!/usr/bin/env python3
"""
Build docs/dashboard.html from docs/data/latest.json -- the CBB version of
the CFB dashboard, same look, same ideas:
  Edge Board   KPIs, Bet Card (spreads + totals, grade badges, bet-small tags),
               every game with a tap-to-open breakdown (team numbers, four
               factors, tempo, rest, what moves the model's number)
  Totals       official overs/unders, edge key from the backtest
  Player Props official props first, grade, hit chance, edge, matchup
  My Tracker   your own bets (this browser), +TRK from any play
  Performance  record by market and grade, history, backtest edge tiers,
               model accuracy
The page carries all its data; no server needed (GitHub Pages).
"""
import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import config

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>CBB EDGE</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Saira+Condensed:ital,wght@0,700;0,800;1,800;1,900&family=Inter:wght@400;500;600;700;800;900&family=Azeret+Mono:wght@500;700&display=swap" rel="stylesheet">
<style>
:root{--bg:#07090A;--panel:#0E1311;--panel2:#0A0E0C;--chip:#141B18;--rule:#1C2621;--rule2:#26332C;--text:#F1F5F2;--dim:#C9D3CD;--muted:#8B9A92;--muted2:#66756D;
--neon:#39F07A;--blue:#5EC8FF;--orange:#FF9F5E;--amber:#FFB020;--red:#FF6B6B;--purple:#C48CFF;--gold:#FFD24A;
--display:'Saira Condensed','Arial Narrow',sans-serif;--body:'Inter',system-ui,sans-serif;--mono:'Azeret Mono',ui-monospace,monospace}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font-family:var(--body);font-size:14px;-webkit-font-smoothing:antialiased}
button{font-family:inherit}
.top{position:sticky;top:0;z-index:20;background:rgba(7,9,10,.94);backdrop-filter:blur(8px);border-bottom:1px solid var(--rule);display:flex;align-items:center;gap:18px;padding:0 24px;height:64px}
.brand{font-family:var(--display);font-style:italic;font-weight:900;font-size:30px;letter-spacing:.02em;display:flex;align-items:center;gap:10px;white-space:nowrap}
.brand i{width:8px;height:26px;background:var(--neon);transform:skew(-18deg);display:inline-block;box-shadow:10px 0 0 var(--neon)}.brand b{color:var(--neon);font-weight:900}
.nav{display:flex;gap:4px;overflow-x:auto}.nav button{background:none;border:0;color:var(--muted);font-weight:600;font-size:13px;padding:22px 12px;cursor:pointer;border-bottom:2px solid transparent;white-space:nowrap}
.nav button.on{color:var(--neon);border-bottom-color:var(--neon)}
.asof{margin-left:auto;font-size:11px;color:var(--muted);white-space:nowrap}
.wrap{max-width:1320px;margin:0 auto;padding:20px 24px 90px}
.demo{background:rgba(255,176,32,.12);border:1px solid rgba(255,176,32,.5);color:var(--amber);border-radius:10px;padding:10px 14px;font-size:12px;font-weight:600;margin-bottom:16px}
h2{font-family:var(--display);font-style:italic;font-weight:900;font-size:26px;letter-spacing:.03em;text-transform:uppercase;margin:0}
.sh{display:flex;align-items:baseline;gap:12px;margin:22px 0 12px;flex-wrap:wrap}.sh .sub{font-size:11px;color:var(--muted);letter-spacing:.12em;text-transform:uppercase;font-weight:700}
.sh:before{content:'';width:4px;height:22px;background:var(--neon);border-radius:2px;align-self:center}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}.kpi{background:var(--panel);border:1px solid var(--rule);border-radius:14px;padding:16px 18px}
.kpi .l{font-size:10px;letter-spacing:.14em;text-transform:uppercase;color:var(--muted);font-weight:800}.kpi .v{font-size:28px;font-weight:900;margin-top:6px}.kpi .s{font-size:11px;color:var(--muted);margin-top:4px}
.kpi .v.g{color:var(--neon)}
.tabs{display:flex;gap:6px;flex-wrap:wrap;margin:8px 0 12px}.tab{background:var(--chip);border:1px solid var(--rule2);color:var(--dim);border-radius:8px;padding:7px 12px;font-weight:700;font-size:12px;cursor:pointer}.tab.on{background:var(--neon);color:#06120A;border-color:var(--neon)}
.grid2{display:grid;grid-template-columns:1.25fr 1fr;gap:18px;align-items:start}
.card{background:var(--panel);border:1px solid var(--rule);border-radius:14px;overflow:hidden}
.grp{padding:10px 14px;font-size:12px;color:var(--muted);border-bottom:1px solid var(--rule);display:flex;gap:8px;align-items:center}
.pill{font-size:10px;font-weight:900;letter-spacing:.08em;border-radius:999px;padding:3px 9px}.pill.sp{background:rgba(57,240,122,.14);color:var(--neon);border:1px solid rgba(57,240,122,.5)}.pill.tot{background:rgba(94,200,255,.14);color:var(--blue);border:1px solid rgba(94,200,255,.5)}.pill.pr{background:rgba(196,140,255,.14);color:var(--purple);border:1px solid rgba(196,140,255,.5)}
.row{display:grid;grid-template-columns:auto 1fr auto auto;gap:12px;align-items:center;padding:12px 14px;border-bottom:1px solid var(--rule);border-left:3px solid var(--purple);cursor:pointer}
.row.A{border-left-color:var(--neon)}.row.C{border-left-color:var(--red)}.row:hover{background:#111915}
.play{font-family:var(--display);font-weight:800;font-size:20px;letter-spacing:.02em}.note{font-size:11px;color:var(--muted);margin-top:2px}
.edge{font-size:19px;font-weight:900;text-align:right}.edge small{display:block;font-size:10px;color:var(--muted);font-weight:700}
.under{color:var(--blue)}.over{color:var(--orange)}.pos{color:var(--neon)}.neg{color:var(--red)}
.gb{display:inline-flex;align-items:center;gap:4px;font-weight:900;font-size:13px;border-radius:999px;padding:3px 10px;white-space:nowrap}
.gb.A{background:rgba(57,240,122,.18);color:var(--neon);border:1px solid rgba(57,240,122,.7)}.gb.B{background:rgba(196,140,255,.12);color:var(--purple);border:1px solid rgba(196,140,255,.5)}.gb.C{background:rgba(255,90,90,.12);color:var(--red);border:1px solid rgba(255,90,90,.55)}
.tag{font-size:10.5px;font-weight:800;padding:2px 8px;border-radius:999px;border:1px solid var(--rule2);background:var(--chip);color:var(--dim);white-space:nowrap}
.tag.new{background:var(--neon);color:#06120A;border-color:var(--neon)}.tag.top{background:#FFB020;color:#1A1200;border-color:#FFB020;font-weight:700}.tag.small{color:var(--amber);border-color:rgba(255,176,32,.5)}.tag.bad{color:var(--amber);border-color:rgba(255,176,32,.5)}.tag.good{color:var(--neon);border-color:rgba(57,240,122,.45)}
.tags{display:flex;gap:5px;flex-wrap:wrap;margin-top:6px}
.trk{background:var(--chip);border:1px solid var(--rule2);color:var(--neon);border-radius:7px;padding:5px 9px;font-weight:800;font-size:11px;cursor:pointer}.trk.in{color:var(--muted)}
table{width:100%;border-collapse:collapse}th{font-size:10px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);text-align:left;padding:10px 12px;border-bottom:1px solid var(--rule);font-weight:800}
td{padding:10px 12px;border-bottom:1px solid var(--rule);font-size:13px}tr.click{cursor:pointer}tr.click:hover td{background:#111915}td.num,th.num{text-align:right;font-family:var(--mono);font-size:12.5px}
.bd{background:var(--panel2);border-top:1px solid var(--rule);padding:16px 18px}
.bd h4{font-size:10px;letter-spacing:.14em;text-transform:uppercase;color:var(--neon);margin:14px 0 6px;font-weight:900}.bd h4:first-child{margin-top:0}
.cmp{display:grid;grid-template-columns:1fr 70px 70px;gap:4px 10px;font-size:12.5px}.cmp div{padding:3px 0;border-bottom:1px solid var(--rule)}.cmp .h{color:var(--muted);font-size:10px;letter-spacing:.1em;text-transform:uppercase;font-weight:800}.cmp .n{text-align:right;font-family:var(--mono)}.cmp .w{color:var(--neon);font-weight:800}
.drv{display:grid;grid-template-columns:170px 1fr 52px;gap:8px;align-items:center;font-size:12px;padding:3px 0}.bar{position:relative;height:10px;background:rgba(255,255,255,.05);border-radius:5px}.bar:after{content:'';position:absolute;left:50%;top:-2px;bottom:-2px;width:1px;background:rgba(255,255,255,.25)}
.bar i{position:absolute;top:0;bottom:0;border-radius:5px}.bar i.up{background:var(--orange)}.bar i.dn{background:var(--blue)}
.p{font-size:13px;line-height:1.55;color:var(--dim);margin:6px 0}
.empty{padding:22px;color:var(--muted);font-size:13px;text-align:center}
.keyrow{display:grid;grid-template-columns:110px 1fr 70px 70px auto;gap:10px;align-items:center;padding:6px 8px;border-radius:8px;font-size:13px}.keyrow.top{background:rgba(255,210,74,.08);border:1px solid rgba(255,210,74,.4)}
.kbar{height:10px;background:rgba(255,255,255,.06);border-radius:5px;overflow:hidden}.kbar i{display:block;height:100%;background:var(--neon)}.keyrow.top .kbar i{background:var(--gold)}
.dots{display:flex;gap:3px}.dot{font-size:9px;font-weight:800;width:22px;height:18px;display:inline-flex;align-items:center;justify-content:center;border-radius:4px}.dot.u{background:rgba(57,240,122,.2);color:var(--neon)}.dot.d{background:rgba(255,90,90,.2);color:var(--red)}
.panel{background:var(--panel);border:1px solid var(--rule);border-radius:14px;padding:16px 18px;margin-bottom:14px}.panel h3{margin:0 0 4px;font-family:var(--display);font-style:italic;font-weight:900;font-size:20px;text-transform:uppercase}.pn{font-size:11.5px;color:var(--muted);margin-bottom:10px}
.mnav{display:none}
.ipill{font-size:10.5px;font-weight:900;border-radius:6px;padding:2px 7px;border:1px solid var(--rule2);color:var(--dim)}.ipill.neg{color:var(--red);border-color:rgba(255,90,90,.55)}.ipill.warn{color:var(--amber);border-color:rgba(255,176,32,.55)}
.irow{display:grid;grid-template-columns:1fr 120px 1.2fr;gap:10px;align-items:center;padding:8px 14px;border-bottom:1px solid var(--rule)}
.chg{font-size:10px;font-weight:900;letter-spacing:.06em;border-radius:5px;padding:2px 6px;border:1px solid var(--rule2)}.c-new,.c-back{color:var(--neon);border-color:rgba(57,240,122,.5)}.c-dropped{color:var(--red);border-color:rgba(255,90,90,.5)}.c-line,.c-grade{color:var(--amber);border-color:rgba(255,176,32,.5)}
.v-wait{color:var(--blue);border-color:rgba(94,200,255,.6)}.bcrow.is-wait{border-left-color:var(--blue)}.tbtn{padding:0 14px 10px 86px;border-bottom:1px solid var(--rule)}.tedit{background:var(--panel2);padding:8px 14px;border-bottom:1px solid var(--rule)}
@media(max-width:900px){.irow{grid-template-columns:1fr auto}.irow>div:last-child{grid-column:1/-1}.tbtn{padding-left:14px}}
.tlogo{display:inline-block;object-fit:contain;vertical-align:middle;flex:0 0 auto;border-radius:4px}.tlogo.tb{display:inline-flex;align-items:center;justify-content:center;font-weight:900;letter-spacing:-.02em;border-radius:50%;font-family:var(--body)}
.tcell{display:inline-flex;align-items:center;gap:7px}.mlogos{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.oochips{display:flex;flex-wrap:wrap;gap:6px}.oochip{background:var(--chip);border:1px solid var(--rule2);color:var(--text);border-radius:9px;padding:6px 10px;cursor:pointer;font-size:12px;text-align:left}
.oochip.off{background:rgba(255,90,90,.12);border-color:rgba(255,90,90,.6)}.ootag{font-size:9.5px;font-weight:900;color:var(--red);letter-spacing:.08em}table.oo td{white-space:nowrap}
.shell{display:block}.side{display:none}
@media(min-width:1100px){.shell{display:grid;grid-template-columns:220px 1fr}.side{display:block;position:sticky;top:64px;height:calc(100vh - 64px);overflow:auto;border-right:1px solid var(--rule);padding:14px 10px;background:var(--panel2)}
 .top .nav{display:none}.side-g{font-size:10px;letter-spacing:.16em;text-transform:uppercase;color:var(--muted2);font-weight:800;margin:14px 10px 6px}
 .side button{display:flex;gap:10px;align-items:center;width:100%;background:none;border:0;color:var(--muted);font-weight:700;font-size:13px;padding:9px 10px;border-radius:9px;cursor:pointer;text-align:left}
 .side button:hover{background:var(--chip);color:var(--text)}.side button.on{background:rgba(57,240,122,.1);color:var(--neon)}.side svg{width:17px;height:17px;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}
 .side-rec{margin:18px 8px 0;padding:12px;border:1px solid var(--rule);border-radius:12px;background:var(--panel)}.side-rec .spark{width:100%;height:28px;margin-top:6px}.wrap{max-width:1500px}}
.spark{display:block;width:100%;height:30px;margin-top:8px}.kpi.kneon{border-color:rgba(57,240,122,.45)}
.bcrow{display:grid;grid-template-columns:62px 1fr auto;gap:10px;align-items:center;padding:11px 14px;border-bottom:1px solid var(--rule);border-left:3px solid var(--rule2)}
.bcrow.is-bet{border-left-color:var(--neon)}.bcrow.is-small{border-left-color:var(--amber)}.bcrow.is-pass{border-left-color:var(--red);opacity:.8}.bcrow.is-degen{border-left-color:var(--purple)}
.bc-main{cursor:pointer;min-width:0}.bc-why{margin-top:4px}.bc-act{font-size:11.5px;font-weight:700;margin-top:3px;color:var(--dim)}.bc-act.is-add{color:var(--neon)}.bc-act.is-remove{color:var(--red)}
.bc-v{display:flex;flex-direction:column;gap:6px;align-items:flex-end}.vpill{font-size:11px;font-weight:900;letter-spacing:.08em;border-radius:7px;padding:4px 9px;border:1px solid}
.v-bet{color:#06120A;background:var(--neon);border-color:var(--neon)}.v-small{color:var(--amber);border-color:rgba(255,176,32,.6)}.v-pass{color:var(--red);border-color:rgba(255,90,90,.6)}.v-degen{color:var(--purple);border-color:rgba(196,140,255,.6)}
.trk.bc-add{background:rgba(57,240,122,.15)}.egrid td{padding:8px 9px}.egrid td:first-child{min-width:190px}.ovc{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:12px}.grid2.eb{grid-template-columns:minmax(0,1.55fr) minmax(360px,1fr)}.grid2>div{min-width:0}
@media(max-width:900px){.ovc{grid-template-columns:1fr}.grid2.eb{grid-template-columns:1fr}}
.rk{font-size:10.5px;font-weight:800;color:var(--muted)}.rk.rk-top,.rk2.rk-top{color:var(--neon)}.rk.rk-bot,.rk2.rk-bot{color:var(--red)}.rk.rk-hot{color:var(--neon)}.rk.rk-cold{color:var(--red)}
.rk2{font-size:10px;color:var(--muted2);font-weight:700}th.sortable{cursor:pointer;white-space:nowrap}th.sortable.on{color:var(--neon)}tr.sel td{background:#111915}td.tdet{background:var(--panel2);padding:12px}
.rtab td{padding:7px 8px}.mwrap{display:grid;grid-template-columns:250px 1fr;gap:14px;align-items:start}.mlist{background:var(--panel);border:1px solid var(--rule);border-radius:14px;max-height:80vh;overflow:auto;position:sticky;top:76px}
.mli{padding:9px 12px;border-bottom:1px solid var(--rule);cursor:pointer;font-size:13px}.mli.on{background:#12201a;border-left:3px solid var(--neon)}.mli:hover{background:#111915}
.mhead{background:var(--panel);border:1px solid var(--rule);border-radius:14px;padding:14px 16px;margin-bottom:14px}.proj{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:10px}
.verd{display:grid;grid-template-columns:70px 1fr;gap:10px;align-items:center;padding:8px 0;border-bottom:1px solid var(--rule)}
.advc{width:34%}.advbar{position:relative;height:8px;background:var(--chip);border-radius:4px}.advbar span{position:absolute;top:0;bottom:0;border-radius:4px}.advbar:before{content:'';position:absolute;left:50%;top:-2px;bottom:-2px;width:1px;background:var(--rule2)}
.tm-over{font-size:12.5px;color:var(--dim);margin:0 0 10px}.tm-over b{color:var(--neon)}.tm-tabs{display:inline-flex;max-width:100%;gap:4px;background:var(--chip);border-radius:9px;padding:3px;flex-wrap:wrap}.tm-tabs button{background:none;border:0;color:var(--muted);font-weight:700;font-size:11.5px;padding:6px 10px;border-radius:7px;cursor:pointer}.tm-tabs button.is-on{background:var(--neon);color:#04130A}.tm-sum{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:12px 0 6px}.tm-sum>div{background:var(--panel2);border:1px solid var(--rule);border-radius:9px;padding:8px 10px;text-align:center}.tm-sum b{display:block;font-size:20px;font-weight:900}.tm-sum b.is-o{color:var(--neon)}.tm-sum b.is-d{color:var(--blue)}.tm-sum span{font-size:10.5px;color:var(--muted)}.tm-row{display:grid;grid-template-columns:minmax(96px,1fr) 104px minmax(70px,1.4fr) 104px 74px;gap:8px;align-items:center;padding:6px 0;border-bottom:1px solid var(--rule);font-size:12.5px}.tm-headrow{font-weight:800;font-size:10.5px;letter-spacing:.06em;text-transform:uppercase}.tm-headrow .tm-lab{color:var(--text);gap:5px}.tm-headrow .is-r{justify-content:flex-end}.tm-lab{color:var(--dim)}.tm-lab.is-r{text-align:right}.tm-v{display:flex;align-items:center;gap:6px;font-family:var(--mono);font-size:11.5px;color:var(--muted)}.tm-v.is-r{justify-content:flex-end}.tm-pill{font-family:var(--mono);font-weight:700;font-size:11.5px;min-width:42px;text-align:center;padding:3px 5px;border-radius:6px;background:var(--chip);color:var(--text);border:1px solid var(--rule2)}.tm-pill.is-top{color:var(--neon);border-color:rgba(57,240,122,.5);background:rgba(57,240,122,.08)}.tm-pill.is-bot{color:var(--red);border-color:rgba(255,107,107,.45);background:rgba(255,107,107,.07)}.tm-pill.is-na{color:var(--muted2)}.tm-bar{position:relative;height:8px;background:#17201C;border-radius:99px}.tm-bar .tm-mid{position:absolute;left:50%;top:-3px;bottom:-3px;width:1px;background:var(--rule2)}.tm-bar b{position:absolute;top:0;bottom:0;border-radius:99px}.tm-bar b.is-o{background:linear-gradient(270deg,var(--neon),rgba(57,240,122,.3))}.tm-bar b.is-d{background:linear-gradient(90deg,var(--blue),rgba(94,200,255,.3))}.tm-e{text-align:right}.tm-edge{display:inline-block;max-width:84px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;vertical-align:middle;font-size:9.5px;font-weight:800;letter-spacing:.05em;text-transform:uppercase;padding:2px 6px;border-radius:5px;color:var(--muted);border:1px solid var(--rule2)}.tm-edge.is-o{color:var(--neon);border-color:rgba(57,240,122,.45)}.tm-edge.is-d{color:var(--blue);border-color:rgba(94,200,255,.45)}@media(max-width:640px){.tm-row{grid-template-columns:78px 62px 1fr 62px 58px;gap:5px;font-size:11.5px}.tm-v>span:not(.tm-pill){display:none}.tm-pill{min-width:38px;font-size:11px}.tm-edge{max-width:64px}}table.cat th{font-size:9.5px}.drv2{display:grid;grid-template-columns:160px 1fr 46px;gap:8px;align-items:center;font-size:12px;margin:4px 0}
.dvrow{padding:10px 14px;border-bottom:1px solid var(--rule)}.dvchips{display:flex;gap:8px;flex-wrap:wrap;margin-top:6px}.dvc{background:var(--panel2);border:1px solid var(--rule);border-left:3px solid var(--rule2);border-radius:9px;padding:7px 9px;min-width:150px}
.dvc.A{border-left-color:var(--neon)}.dvc.B{border-left-color:var(--purple)}.dvc.C{border-left-color:var(--red)}
@media(max-width:900px){.mwrap{grid-template-columns:1fr}.mlist{position:static;max-height:220px}.proj{grid-template-columns:1fr}.drv2{grid-template-columns:110px 1fr 40px}}
.prow{display:grid;grid-template-columns:62px 1fr 96px 110px auto;gap:12px;align-items:center;padding:10px 14px;border-bottom:1px solid var(--rule);border-left:3px solid var(--purple)}
.prow.A{border-left-color:var(--neon)}.prow.C{border-left-color:var(--red)}.prow.off{border-left-color:var(--rule2)}.prow.open{background:#0d1512}
.pr-main{cursor:pointer;min-width:0}.pr-num{text-align:right}.pr-act{display:flex;gap:5px;align-items:center;justify-content:flex-end;flex-wrap:wrap}
.star{background:none;border:1px solid var(--rule2);color:var(--muted2);border-radius:7px;padding:4px 7px;cursor:pointer;font-size:12px}.star.on{color:var(--gold);border-color:rgba(255,210,74,.5)}
.mu{display:inline-flex;align-items:center;justify-content:center;min-width:28px;font-size:11px;font-weight:900;border-radius:6px;padding:2px 6px;border:1px solid var(--rule2)}
.mu.mAp{background:rgba(57,240,122,.25);color:var(--neon);border-color:var(--neon)}.mu.mA{background:rgba(57,240,122,.12);color:var(--neon);border-color:rgba(57,240,122,.55)}
.mu.mB{color:var(--blue);border-color:rgba(94,200,255,.5)}.mu.mC{color:var(--amber);border-color:rgba(255,176,32,.45)}.mu.mD{color:var(--red);border-color:rgba(255,90,90,.5)}.mu.na{color:var(--muted2)}
.cn{font-size:10px;opacity:.7;margin-left:3px}
.pfilter{background:var(--panel);border:1px solid var(--rule);border-radius:14px;padding:12px 16px;margin:14px 0}.pf-top{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:6px}
.pf-row{display:flex;flex-wrap:wrap;gap:14px;margin-top:6px}.pf-g{display:flex;flex-direction:column;gap:3px}.pf-g .tabs{margin:0}.pf-l{font-size:10px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);font-weight:800}
select.f{background:var(--chip);border:1px solid var(--rule2);color:var(--text);border-radius:8px;padding:7px 8px;font-size:12px}
.pdet{background:var(--panel2);border-bottom:1px solid var(--rule);padding:14px}.pd-grid{display:grid;grid-template-columns:repeat(7,1fr);gap:8px;margin-bottom:12px}
.pd-cell{background:var(--panel);border:1px solid var(--rule);border-radius:10px;padding:9px 10px}.pd-l{font-size:9.5px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);font-weight:800}.pd-v{font-size:18px;font-weight:900;margin-top:3px}
.pd-two{display:grid;grid-template-columns:1fr 1fr;gap:12px}.pd-p{margin-bottom:12px}.pd-p h4{font-size:10px;letter-spacing:.14em;text-transform:uppercase;color:var(--neon);margin:0 0 8px;font-weight:900}
table.mini td,table.mini th{padding:5px 7px;font-size:12px}table.mini tr.dim td{opacity:.5}.glog td.hit{color:var(--neon);font-weight:800}.glog td.miss{color:var(--red);font-weight:800}
.tscroll{overflow:auto;max-width:100%}.lchart{width:100%;height:92px;margin-top:8px;display:block}.pd-mu{display:flex;gap:10px;align-items:center;margin-bottom:6px}
.wi{display:flex;gap:6px;align-items:center;flex-wrap:wrap}.wi-out{margin-top:8px;font-size:13px}
.favs{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:8px}.fav{background:var(--panel2);border:1px solid var(--rule);border-radius:10px;padding:10px}
.slip-sum{display:flex;gap:16px;align-items:center;margin:10px 0}.prec{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}.prec h4{font-size:10px;letter-spacing:.14em;text-transform:uppercase;color:var(--neon);margin:0 0 4px}
@media(max-width:900px){.prow{grid-template-columns:48px 1fr auto}.prow .pr-act{grid-column:1/-1;justify-content:flex-start}.pd-grid{grid-template-columns:repeat(2,1fr)}.pd-two{grid-template-columns:1fr}.prec{grid-template-columns:1fr 1fr}}
.trk-tools{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:4px 0 14px}.trk-tools input.f{min-width:200px}
.trow{display:grid;grid-template-columns:62px 1fr auto auto;gap:12px;align-items:center;padding:10px 14px;border-bottom:1px solid var(--rule);border-left:3px solid var(--purple)}
.trow.A{border-left-color:var(--neon)}.trow.C{border-left-color:var(--red)}.trow.off{opacity:.55}
.tplay{font-weight:800;font-size:14px;display:flex;gap:6px;align-items:center;flex-wrap:wrap}.tres{text-align:right;min-width:86px}.tu{display:flex;gap:4px;align-items:center;justify-content:flex-end;min-width:70px}
.rp{display:inline-block;font-size:10.5px;font-weight:900;letter-spacing:.08em;border-radius:6px;padding:3px 8px;border:1px solid var(--rule2);background:var(--chip);color:var(--dim)}
.rp.pos{color:var(--neon);border-color:rgba(57,240,122,.55)}.rp.neg{color:var(--red);border-color:rgba(255,90,90,.55)}.rp.dropped{color:var(--muted2)}.rp.pending{color:var(--amber);border-color:rgba(255,176,32,.45)}
input.f.sm{width:54px;padding:2px 5px;font-size:11px}.tab.sm{padding:3px 7px;font-size:11px}
@media(max-width:900px){.trow{grid-template-columns:50px 1fr auto}.trow .tu{grid-column:2/-1;justify-content:flex-start}.trk-tools input.f{min-width:0;width:100%;flex:1 1 100%}}
input.f{background:var(--chip);border:1px solid var(--rule2);color:var(--text);border-radius:8px;padding:7px 10px;font-size:12px}
@media(max-width:900px){.grid2{grid-template-columns:1fr}.kpis{grid-template-columns:1fr 1fr}.nav,.asof{display:none}.top{padding:0 16px}.wrap{padding:14px 12px 96px}
.mnav{display:flex;position:fixed;bottom:0;left:0;right:0;background:rgba(7,9,10,.97);border-top:1px solid var(--rule);z-index:30;overflow-x:auto}
.mnav button{flex:1;min-width:70px;background:none;border:0;color:var(--muted);font-size:11px;font-weight:700;padding:12px 4px 18px}.mnav button.on{color:var(--neon)}
.row{grid-template-columns:auto 1fr auto}.row .hide-m{display:none}.drv{grid-template-columns:110px 1fr 44px}.keyrow{grid-template-columns:1fr 60px 56px}.keyrow .kbar{display:none}.keyrow .dots{grid-column:1/-1}
.hide-m{display:none}td,th{padding:8px 6px}}
.foot{max-width:1100px;margin:24px auto 90px;padding:0 16px;font-size:11px;color:var(--muted,#8a94a6);text-align:center;line-height:1.5}
</style></head><body>
<div class="top"><div class="brand"><i></i>CBB <b>EDGE</b></div><div class="nav" id="nav"></div><div class="asof" id="asof"></div></div>
<div class="shell"><aside class="side" id="side"></aside><div class="wrap" id="app"></div></div><div class="foot">For entertainment and information only. Not betting advice. Past results don&rsquo;t guarantee future results. 21+. Gambling problem? Call 1-800-GAMBLER.</div><div class="mnav" id="mnav"></div>
<script>
window.MODEL_DATA = __DATA__;
(function(){
var D = window.MODEL_DATA, S = {page:'overview', open:null, totShow:'all', propShow:'official', propMk:'ALL', hist:'all', perfMk:'spread', tv:'model', tm:'all', tg:'all', ts:'all', td:'all', tq:'', tn:150, tpre:false, unit:100};
try { var su = parseFloat(localStorage.getItem('cbb_unit')); if (su > 0) S.unit = su; } catch(e) {}
try { var sp = localStorage.getItem('cbb_page'); if (sp) S.page = sp; } catch(e) {}
var PAGES = [['overview','Overview'],['edge','Edge Board'],['matchups','Matchups'],['props','Player Props'],['totals','Totals'],['ratings','Power Ratings'],['dvp','D vs Position'],['injuries','Injury Report'],['onoff','On / Off'],['tracker','Tracker'],['perf','Model Performance']];
var GM = {A:['&#128293;','Bet it'],B:['&#127922;','Degen play, not a bet'],C:['&#128683;','Don&rsquo;t play']};
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
function sg(x,d){if(x==null||isNaN(x))return '&ndash;';return (x>0?'+':'')+Number(x).toFixed(d==null?1:d);}
function kick(iso){try{return new Date(iso).toLocaleString([], {weekday:'short',month:'numeric',day:'numeric',hour:'numeric',minute:'2-digit'});}catch(e){return iso;}}
var SCHOOL={};(D.games||[]).forEach(function(g){if(g.home_school)SCHOOL[g.home]=g.home_school;if(g.away_school)SCHOOL[g.away]=g.away_school;});
(D.spreads||[]).concat(D.totals||[],D.props||[]).forEach(function(p){if(p.home_cbbd)SCHOOL[p.home]=p.home_cbbd;if(p.away_cbbd)SCHOOL[p.away]=p.away_cbbd;});
function short(n){return SCHOOL[n]||n;}
function badge(g){return g?'<span class="gb '+g+'">'+GM[g][0]+' '+g+'</span>':'';}
function rec(o){if(!o||!(o.w+o.l))return '0-0';return o.w+'-'+o.l+(o.p?'-'+o.p:'');}
function gameOf(p){for(var i=0;i<D.games.length;i++){var g=D.games[i];if(g.home===p.home&&g.away===p.away&&g.kickoff===p.kickoff)return i;}return -1;}
// ---- tracker (this browser only)
function trk(){var t;try{t=JSON.parse(localStorage.getItem('cbb_trk')||'[]');}catch(e){return [];}
  // 12/2026: ids gained the prop stat (two props on one player and side used to share an id). Upgrade old ones once.
  var ch=false;t.forEach(function(x){if(String(x.id).split('|').length===6){var lb=String(x.label||'').toLowerCase(),hit=null;
    (D.tracker||[]).concat(D.props||[]).forEach(function(r){var rid=r.id||pid(r),pm=String(r.pm||r.prop_market||'');if(rid.indexOf(x.id+'|')===0&&(!pm||lb.indexOf(pm.toLowerCase())>=0))hit=rid;});
    x.id=hit||(x.id+'|'+(x.market==='prop'?(['points','rebounds','assists','threes'].filter(function(k){return lb.indexOf(k)>=0;})[0]||'').replace(/^./,function(c){return c.toUpperCase();}):''));ch=true;}});
  if(ch)trkSave(t);return t;}
function trkSave(t){try{localStorage.setItem('cbb_trk',JSON.stringify(t));}catch(e){}}
function pid(p){return [p.market,p.home,p.away,p.kickoff,p.side,p.player||'',p.prop_market||''].join('|');}
function inTrk(p){return trk().some(function(x){return x.id===pid(p);});}
window.__trk=function(i,list){var p=(list==='props'?D.props:list==='totals'?D.totals:D.spreads)[i];var t=trk();if(!t.some(function(x){return x.id===pid(p);})){t.push({id:pid(p),label:label(p),grade:p.grade,market:p.market,kickoff:p.kickoff,line:p.line,price:p.price||-110,res:null,at:new Date().toISOString()});trkSave(t);}render();};
window.__res=function(id,r){var t=trk();t.forEach(function(x){if(x.id===id)x.res=x.res===r?null:r;});trkSave(t);render();};
window.__del=function(id){trkSave(trk().filter(function(x){return x.id!==id;}));render();};
function label(p){
  if(p.market==='spread'){var team=p.side==='home'?p.home:p.away;var ln=p.side==='home'?p.line:-p.line;return short(team)+' '+(ln>0?'+':'')+ln;}
  if(p.market==='total')return (p.side==='under'?'UNDER ':'OVER ')+p.line;
  return p.player+' '+(p.side==='over'?'O':'U')+p.line+' '+p.prop_market.toLowerCase();}
function trkBtn(i,list,p){return inTrk(p)?'<span class="trk in">&#10003; TRK</span>':'<button class="trk" onclick="event.stopPropagation();window.__trk('+i+',&quot;'+list+'&quot;)">+TRK</button>';}
function tags(p){var t=[];if(p.new)t.push('<span class="tag new">NEW</span>');if(p.tier)t.push('<span class="tag">'+esc(p.tier)+(p.market==='prop'?'% edge':' pts')+'</span>');
  if(p.move>0)t.push('<span class="tag small" title="The market moved toward us since the model flagged it: the best number is gone.">line moved our way &middot; bet small</span>');
  if(p.move<0)t.push('<span class="tag bad">line moved against us</span>');
  if(p.matchup)t.push('<span class="tag '+((p.mu_pts>0)?'good':(p.mu_pts<0?'bad':''))+'">vs '+esc(p.matchup)+'</span>');return t.join('');}
// ---- breakdown
function teamName(g,side){return short(side==='home'?g.home:g.away);}
function breakdown(g){
  if(!g||!g.enough_games)return '<div class="bd"><p class="p">Not enough games yet for one of these teams (the model needs 2+ this season).</p></div>';
  var H=g.home_stats||{},A=g.away_stats||{},h=teamName(g,'home'),a=teamName(g,'away');
  var rows=[['Offense (pts/100 poss)','r_adj_off',1,1],['Defense (pts/100 allowed)','r_adj_def',1,-1],['Tempo (poss/40)','r_tempo',1,0],
    ['eFG% (offense)','r_efg_o',100,1],['eFG% allowed','r_efg_d',100,-1],['Turnover rate','r_tov_o',100,-1],['Forced TO rate','r_tov_d',100,1],
    ['Off. rebound %','r_orb_o',100,1],['Off. reb % allowed','r_orb_d',100,-1],['FT rate','r_ftr_o',100,1],['3PA rate','r_three_rate_o',100,0],['Last season net rating','prior_net',1,1],['Games played','games_prior',1,0]];
  var cmp='<div class="cmp"><div class="h">Per game, recent weighted</div><div class="h n">'+esc(a)+'</div><div class="h n">'+esc(h)+'</div>'+rows.map(function(r){
    var av=A[r[1]],hv=H[r[1]];var f=function(v){return v==null?'&ndash;':(Number(v)*r[2]).toFixed(1);};
    var better=r[3]&&av!=null&&hv!=null?((av-hv)*r[3]>0?'a':(av-hv)*r[3]<0?'h':''):'';
    return '<div>'+r[0]+'</div><div class="n'+(better==='a'?' w':'')+'">'+f(av)+'</div><div class="n'+(better==='h'?' w':'')+'">'+f(hv)+'</div>';}).join('')+'</div>';
  var why=[];var tp=(A.r_tempo+H.r_tempo)/2;
  if(H.r_adj_off!=null){why.push('<b>Efficiency:</b> '+esc(a)+' scores '+A.r_adj_off.toFixed(1)+' per 100 possessions and allows '+A.r_adj_def.toFixed(1)+'; '+esc(h)+' scores '+H.r_adj_off.toFixed(1)+' and allows '+H.r_adj_def.toFixed(1)+' (adjusted for who they played). That gap per 100 trips is the core of the number.');}
  if(tp)why.push('<b>Tempo:</b> about '+tp.toFixed(1)+' possessions expected. '+(tp>70?'A fast game: more possessions means more points and more variance, which helps the underdog.':tp<65?'A slow, grinding game: fewer possessions means fewer points and less variance, which helps the favorite.':'An average pace.'));
  if(H.r_tov_o!=null){var tovEdge=(A.r_tov_d-H.r_tov_o)*100,tovEdge2=(H.r_tov_d-A.r_tov_o)*100;why.push('<b>Turnovers:</b> '+(Math.abs(tovEdge)>Math.abs(tovEdge2)?esc(a)+'&rsquo;s defense forces turnovers at '+(A.r_tov_d*100).toFixed(1)+'% against the '+esc(h)+' offense that gives it away '+(H.r_tov_o*100).toFixed(1)+'% of the time.':esc(h)+'&rsquo;s defense forces turnovers at '+(H.r_tov_d*100).toFixed(1)+'% against the '+esc(a)+' offense at '+(A.r_tov_o*100).toFixed(1)+'%.')+' Live-ball turnovers turn into easy points the other way.');}
  if(H.r_orb_o!=null){why.push('<b>Glass:</b> '+esc(h)+' grabs '+(H.r_orb_o*100).toFixed(1)+'% of its misses; '+esc(a)+' '+(A.r_orb_o*100).toFixed(1)+'%. Second chances matter most in close games.');}
  if(g.home_rest!=null){var r1=g.home_rest,r2=g.away_rest;if(Math.min(r1,r2)<=1)why.push('<b>Rest:</b> '+(r1<=1?esc(h):esc(a))+' is on a back-to-back. Tired legs show up in jump shooting late.');}
  if(g.neutral)why.push('<b>Neutral court:</b> no home-court edge.');
  var drv=function(list,lab){if(!list||!list.length)return '';var mx=Math.max.apply(null,list.map(function(d){return Math.abs(d[1]);}).concat([1]));
    return '<h4>What moves the model&rsquo;s '+lab+'</h4>'+list.map(function(d){var w=Math.abs(d[1])/mx*50,up=d[1]>0;return '<div class="drv"><span>'+esc(d[0])+'</span><span class="bar"><i class="'+(up?'up':'dn')+'" style="'+(up?'left':'right')+':50%;width:'+w.toFixed(0)+'%"></i></span><b class="'+(up?'over':'under')+'" style="text-align:right">'+sg(d[1])+'</b></div>';}).join('');};
  var plays='';[['spread_play','Spread'],['total_play','Total']].forEach(function(x){var p=g[x[0]];if(!p)return;
    var lab=x[1]==='Spread'?(p.side==='home'?h:a)+' '+(function(){var ln=p.side==='home'?g.market_spread:-g.market_spread;return (ln>0?'+':'')+ln;})():(p.side==='under'?'UNDER ':'OVER ')+g.market_total;
    plays+='<div class="p">'+(p.official?badge(p.grade):'<span class="tag">lean</span>')+' <b>'+esc(lab)+'</b> &middot; edge '+p.edge+' pts'+(p.official?'':' &middot; <i>not official: '+esc(p.why_not)+'</i>')+'</div>';});
  return '<div class="bd"><h4>The plays</h4>'+(plays||'<div class="p">No lean.</div>')+
    '<div class="p">Model: '+esc(h)+' '+sg(-g.model_margin)+' (market '+(g.market_spread==null?'&ndash;':sg(g.market_spread))+'), total '+g.model_total+' (market '+(g.market_total==null?'&ndash;':g.market_total)+'), '+esc(h)+' wins '+(g.home_win_prob*100).toFixed(0)+'%</div>'+
    '<h4>Why</h4>'+why.map(function(x){return '<p class="p">'+x+'</p>';}).join('')+'<h4>Team numbers</h4>'+cmp+drv(g.drivers_spread,'spread')+drv(g.drivers_total,'total')+'</div>';}
window.__open=function(k){S.open=S.open===k?null:k;render();};
window.__go=function(p){S.page=p;S.open=null;try{localStorage.setItem('cbb_page',p);}catch(e){}render();window.scrollTo(0,0);};
window.__set=function(k,v){S[k]=v;render();};
function playRow(p,i,list){var gi=gameOf(p),key=list+i,open=S.open===key,g=D.games[gi];
  var edgeTxt=p.market==='prop'?sg(p.edge)+'%':p.edge;
  var sub=p.market==='spread'?short(p.away)+' at '+short(p.home)+' &middot; '+kick(p.kickoff)+' &middot; model '+sg(p.model)+' &middot; cover '+(p.cover_prob?(p.cover_prob*100).toFixed(0)+'%':'')
    :p.market==='total'?short(p.away)+' at '+short(p.home)+' &middot; '+kick(p.kickoff)+' &middot; model '+p.model
    :esc(short(p.team))+' vs '+esc(short(p.opponent))+' &middot; '+kick(p.kickoff)+' &middot; proj '+p.model+' (avg '+p.avg+', '+p.minutes+' min) &middot; hits '+(p.hit_prob*100).toFixed(0)+'%';
  return '<div class="row '+p.grade+'" onclick="window.__open(&quot;'+key+'&quot;)"><div>'+badge(p.grade)+'</div><div><div class="play">'+esc(label(p))+'</div><div class="note">'+sub+'</div><div class="tags">'+tags(p)+'</div></div>'+
    '<div class="edge '+(p.market==='total'?p.side:p.market==='prop'?'pos':'pos')+'">'+edgeTxt+'<small>'+(p.market==='prop'?'edge':'pts '+(p.market==='total'?p.side:'edge'))+'</small></div><div class="hide-m">'+trkBtn(i,list,p)+'</div></div>'+
    (open?(p.market==='prop'?'<div class="bd"><p class="p">'+esc(p.player)+' is projected for <b>'+p.model+'</b> '+esc(p.prop_market.toLowerCase())+' against a line of '+p.line+' ('+(p.hit_prob*100).toFixed(0)+'% to go '+p.side+'). He averages '+p.avg+' in '+p.minutes+' minutes over '+p.games+' games, and the opponent&rsquo;s defense grades as '+esc(p.matchup)+'.</p><div class="p">'+trkBtn(i,list,p)+'</div></div>':breakdown(g)):'');}
function card(list,title,cls,arr,empty){return '<div class="card"><div class="grp"><span class="pill '+cls+'">'+title+'</span> official, bet the &#128293; A&rsquo;s <span style="margin-left:auto">'+arr.length+'</span></div>'+
  (arr.length?arr.map(function(p,i){return playRow(p,i,list);}).join(''):'<div class="empty">'+empty+'</div>')+'</div>';}
function kpis(){var R=D.record||{},M=R.markets||{};var a=0;['spread','total','prop'].forEach(function(m){var o=(M[m]||{}).grades||{};a+=0;});
  var nA=D.spreads.filter(function(p){return p.grade==='A';}).length+D.totals.filter(function(p){return p.grade==='A';}).length+D.props.filter(function(p){return p.official&&p.grade==='A';}).length;
  var all=R.all||{};return '<div class="kpis"><div class="kpi"><div class="l">&#128293; A plays today</div><div class="v g">'+nA+'</div><div class="s">'+(D.spreads.length+D.totals.length+D.props.filter(function(p){return p.official;}).length)+' official in all</div></div>'+
  '<div class="kpi"><div class="l">Games on the slate</div><div class="v">'+D.games.length+'</div><div class="s">'+D.games.filter(function(g){return g.enough_games;}).length+' with enough data</div></div>'+
  '<div class="kpi"><div class="l">Official record</div><div class="v">'+rec(all)+'</div><div class="s">'+(all.w+all.l?sg(all.units)+'u &middot; '+sg(all.roi)+'%':'tracking starts with the first graded play')+'</div></div>'+
  '<div class="kpi"><div class="l">Model accuracy</div><div class="v">'+(((D.lab||{}).accuracy||{}).margin_mae||'&ndash;')+'</div><div class="s">avg miss on the margin (market '+(((D.lab||{}).accuracy||{}).market_spread_mae||'&ndash;')+')</div></div></div>';}
/*__LINES_JS__*/
function edgeKey(block,side){var b=(((D.lab||{})[block]||{}).vs_open||{});if(side)b=b[side]||{};var T=(b.tiers||[]).filter(function(t){return t.n;});if(!T.length)return '<div class="pn">Run the backtest (Actions &rarr; Backtest lab) to fill this in.</div>';
  var mx=Math.max.apply(null,T.map(function(t){return Math.abs(t.roi);}).concat([1]));
  return T.map(function(t){var top=t.every&&t.roi>=10&&Object.keys(t.seasons).length>=3;return '<div class="keyrow'+(top?' top':'')+'"><span>'+(top?'&#127942; ':'')+esc(t.label)+'</span><span class="kbar"><i style="width:'+(Math.max(0,t.roi)/mx*100).toFixed(0)+'%"></i></span><b class="'+(t.roi>=0?'pos':'neg')+'" style="text-align:right">'+sg(t.roi)+'%</b><span class="note">'+t.w+'-'+t.l+'</span><span class="dots">'+Object.keys(t.seasons).sort().map(function(y){var v=t.seasons[y];return '<i class="dot '+(v>=0?'u':'d')+'" title="'+y+': '+sg(v)+'%">'+String(y).slice(2)+'</i>';}).join('')+'</span></div>';}).join('');}
/*__PHASE4_JS__*/
/*__ONOFF_JS__*/
/*__PROPS_JS__*/
/*__RESEARCH_JS__*/
// ---- Tracker (12/2026, Rod: "a tracker of all the spreads, totals, and player props like the CFB model").
// Two views. Model plays: every official play the model has made, logged and graded by the pipeline
// (D.tracker, read from the play log), so it is the same on every device. My bets: what you tracked
// with +TRK (this browser), now graded automatically at YOUR line from the same scores/box scores.
var TR=D.tracker||[],TRI={};TR.forEach(function(r){TRI[r.id]=r;});
function trLine(r,ln){if(r.m==='spread'){var v=r.side==='home'?ln:-ln;return (v>0?'+':'')+v;}return ln;}
function trLabel(r,ln){ln=ln==null?r.l1:ln;
  if(r.m==='spread')return short(r.side==='home'?r.home:r.away)+' '+trLine(r,ln);
  if(r.m==='total')return (r.side==='under'?'Under ':'Over ')+ln;
  return (r.pl||'')+' '+(r.side==='over'?'O':'U')+ln+' '+String(r.pm||'').toLowerCase();}
function dayKey(iso){try{return new Date(iso).toLocaleDateString('en-CA');}catch(e){return String(iso).slice(0,10);}}
function dayName(k){var d=new Date(k+'T12:00:00');return d.toLocaleDateString([], {weekday:'short',month:'short',day:'numeric'});}
function payout(res,price){var pr=Number(price)||-110;return res==='W'?(pr>0?pr/100:100/Math.abs(pr)):res==='L'?-1:0;}
// grade a bet at its own line from the final score ("away-home") or the player's actual line
function settleAt(r,line){if(!r)return null;if(r.r==='V')return 'V';line=Number(line);if(isNaN(line))return null;var d;
  if((r.m==='prop'&&r.act==null)||(r.m!=='prop'&&!r.sc))return r.r&&Number(line)===Number(r.l1)?r.r:null;
  if(r.m==='prop'){d=(r.act-line)*(r.side==='over'?1:-1);}
  else{if(!r.sc)return null;var s=String(r.sc).split('-'),ap=Number(s[0]),hp=Number(s[1]);if(isNaN(ap)||isNaN(hp))return null;
    if(r.m==='spread'){var c=(hp-ap)+line;d=r.side==='home'?c:-c;}else d=(hp+ap-line)*(r.side==='over'?1:-1);}
  return d>0?'W':d<0?'L':'P';}
function summ(list){var w=0,l=0,p=0,u=0;list.forEach(function(x){if(x.res==='W')w++;else if(x.res==='L')l++;else if(x.res==='P')p++;else return;u+=x.u||0;});var n=w+l+p;return {w:w,l:l,p:p,u:u,n:n,roi:n?u/n*100:null};}
function recTxt(o){return o.n?o.w+'-'+o.l+(o.p?'-'+o.p:''):'&ndash;';}
function uTxt(o,d){return o.n?'<span class="'+(o.u>=0?'pos':'neg')+'">'+sg(o.u,d==null?1:d)+'u</span>':'&ndash;';}
function resPill(res,st){var t={W:'W',L:'L',P:'PUSH',V:'VOID'}[res]||(st==='dropped'?'DROPPED':'PENDING');
  var c=res==='W'?'pos':res==='L'?'neg':'';return '<span class="rp '+c+(res?'':' '+(st||'pending'))+'">'+t+'</span>';}
var MKN={spread:'Spreads',total:'Totals',prop:'Props'};
var MKP={spread:'<span class="pill sp">SPREAD</span>',total:'<span class="pill tot">TOTAL</span>',prop:'<span class="pill pr">PROP</span>'};
window.__tset=function(k,v){S[k]=v;S.tn=150;render();};
window.__tq=function(v){S.tq=v;S.tn=150;render();var e=document.getElementById('tq');if(e){e.focus();try{e.setSelectionRange(v.length,v.length);}catch(x){}}};
window.__tmore=function(){S.tn=(S.tn||150)+200;render();};
window.__trkRow=function(id){var r=TRI[id];if(!r)return;var t=trk();if(!t.some(function(x){return x.id===id;})){
  t.push({id:id,label:trLabel(r),grade:r.g,market:r.m,kickoff:r.ko,line:r.l1,price:r.pr||-110,res:null,at:new Date().toISOString()});trkSave(t);}render();};
function awaySpread(x){var a=String(x.id).split('|');return a[0]==='spread'&&a[4]==='away';}
window.__tedit=function(id,k,v){var t=trk();t.forEach(function(x){if(x.id===id){var n=parseFloat(v);if(!isNaN(n)){if(k==='line'&&awaySpread(x))n=-n;x[k]=n;var r=TRI[id];if(r&&k==='line')x.label=trLabel(r,n);}}});trkSave(t);render();};
window.__unit=function(v){var n=parseFloat(v);if(!isNaN(n)&&n>0){S.unit=n;try{localStorage.setItem('cbb_unit',String(n));}catch(e){}}render();};
// 12/2026 (Rod): a W/L/P set by hand in My bets fills in a model play that's still pending
// (e.g. night games before the next run), so it shows as graded and counts in the records.
// Tagged "graded by you"; the automatic grade replaces it as soon as a run grades the play.
function trWithMine(){var man={};trk().forEach(function(x){if(x.res==='W'||x.res==='L'||x.res==='P')man[x.id]=x;});
  return TR.map(function(r){var x=man[r.id];if(!x||r.st!=='pending')return r;
    var o={};for(var k in r)o[k]=r[k];o.r=x.res;o.st='graded';o.u=payout(x.res,r.pr||x.price);o.mine=1;return o;});}
function trFilter(){var q=String(S.tq||'').toLowerCase().trim(),now=Date.now(),days=S.td==='today'?0:S.td==='7'?7:S.td==='30'?30:null,today=dayKey(new Date().toISOString());
  return trWithMine().filter(function(r){
    if(r.pre&&!S.tpre)return false;
    if(days!=null){if(days===0){if(dayKey(r.ko)!==today)return false;}else if(now-Date.parse(r.ko)>days*864e5)return false;}
    if(q&&(r.home+' '+r.away+' '+(r.pl||'')+' '+short(r.home)+' '+short(r.away)).toLowerCase().indexOf(q)<0)return false;
    return true;});}
function pageTracker(){
  var view=S.tv||'model';
  var head='<div class="sh"><h2>Tracker</h2><span class="sub">'+(view==='model'?'every official spread, total &amp; prop &middot; graded automatically &middot; same on every device':'your bets &middot; saved in this browser &middot; graded automatically at your line')+'</span></div>'+
    '<div class="tabs">'+[['model','Model plays'],['mine','My bets ('+trk().length+')']].map(function(v){return '<button class="tab'+(view===v[0]?' on':'')+'" onclick="window.__tset(&quot;tv&quot;,&quot;'+v[0]+'&quot;)">'+v[1]+'</button>';}).join('')+'</div>';
  return head+(view==='model'?trModel():trMine());}
function trModel(){
  var base=trFilter(),mk=S.tm||'all',gr=S.tg||'all',st=S.ts||'all';
  var F=base.filter(function(r){return (mk==='all'||r.m===mk)&&(gr==='all'||r.g===gr)&&(st==='all'||r.st===st||(st==='graded'&&r.st==='void'));});
  var res=function(list){return list.filter(function(r){return !r.pre;}).map(function(r){return {res:r.r==='V'?null:r.r,u:r.u,m:r.m,g:r.g};});};
  var all=summ(res(F)),pend=F.filter(function(r){return r.st==='pending';}).length;
  var sel=function(k,opts,cur){return '<div class="tabs" style="margin:0">'+opts.map(function(o){return '<button class="tab'+(cur===o[0]?' on':'')+'" onclick="window.__tset(&quot;'+k+'&quot;,&quot;'+o[0]+'&quot;)">'+o[1]+'</button>';}).join('')+'</div>';};
  var tools='<div class="trk-tools">'+sel('tm',[['all','All'],['spread','Spreads'],['total','Totals'],['prop','Props']],mk)+
    sel('tg',[['all','All grades'],['A','&#128293; A'],['B','&#127922; B'],['C','&#128683; C']],gr)+
    sel('ts',[['all','Any status'],['pending','Pending'],['graded','Graded'],['dropped','Dropped']],st)+
    sel('td',[['all','Season'],['30','30 days'],['7','7 days'],['today','Today']],S.td||'all')+
    '<input id="tq" class="f" placeholder="Search team or player" value="'+esc(S.tq||'')+'" oninput="window.__tq(this.value)">'+
    '<label class="note" style="display:flex;gap:6px;align-items:center;cursor:pointer"><input type="checkbox" '+(S.tpre?'checked':'')+' onchange="window.__tset(&quot;tpre&quot;,this.checked)">pre-launch (Nov 17-19)</label></div>';
  var kp='<div class="kpis"><div class="kpi"><div class="l">Record</div><div class="v">'+(all.n?recTxt(all):'0-0')+'</div><div class="s">'+(all.n?Math.round(all.w/Math.max(1,all.w+all.l)*100)+'% hit':'')+'</div></div>'+
    '<div class="kpi"><div class="l">Units</div><div class="v '+(all.u>=0?'g':'')+'" style="'+(all.u<0?'color:var(--red)':'')+'">'+sg(all.u,1)+'</div><div class="s">1 unit a play, at the price</div></div>'+
    '<div class="kpi"><div class="l">ROI</div><div class="v">'+(all.roi==null?'&ndash;':sg(all.roi)+'%')+'</div></div>'+
    '<div class="kpi"><div class="l">Pending</div><div class="v">'+pend+'</div><div class="s">'+F.length+' plays shown</div></div></div>';
  // market x grade, for the date/search filter only (always the full grid)
  var B=res(base),cell=function(m,g){var o=summ(B.filter(function(x){return (m==='all'||x.m===m)&&(g==='all'||x.g===g);}));
    return '<td class="num">'+recTxt(o)+'<div class="note">'+uTxt(o)+(o.roi!=null?' &middot; '+sg(o.roi)+'%':'')+'</div></td>';};
  var grid='<div class="panel" style="margin-top:14px"><h3>By market and grade</h3><div class="pn">Graded at the last line before tip, 1 unit a play. Dropped plays (pulled before tip) and voids don&rsquo;t count'+(S.tpre?'; pre-launch plays never count':'')+'.</div><table><tr><th></th><th class="num">&#128293; A</th><th class="num">&#127922; B</th><th class="num">&#128683; C</th><th class="num">All</th></tr>'+
    ['spread','total','prop','all'].map(function(m){return '<tr><td><b>'+(m==='all'?'All':MKN[m])+'</b></td>'+['A','B','C','all'].map(function(g){return cell(m,g);}).join('')+'</tr>';}).join('')+'</table></div>';
  // Totals under-155 rule (12/16, Rod): its own record. Live = official total unders, last line before tip under 155
  // (date/search filter applies; plays before the 12/15 rule count when they fit it). Backtest = lab_detail, 4 seasons vs opener.
  var U=base.filter(function(r){return !r.pre&&r.m==='total'&&r.side==='under'&&r.l1!=null;}),u155=U.filter(function(r){return r.l1<155;});
  var urow=function(lab,list){var o=summ(list.map(function(r){return {res:r.r==='V'?null:r.r,u:r.u};}));
    return '<tr><td><b>'+lab+'</b></td><td class="num">'+recTxt(o)+'</td><td class="num"><span class="'+(o.u>=0?'pos':'neg')+'">'+(o.n?sg(o.u,1):'&ndash;')+'</span></td><td class="num">'+(o.roi==null?'&ndash;':sg(o.roi)+'%')+'</td><td class="num">'+(o.n?Math.round(o.w/Math.max(1,o.w+o.l)*100)+'%':'&ndash;')+'</td></tr>';};
  var since=function(list){return list.filter(function(r){return String(r.ko)>='2026-12-15';});};
  var ut='<table><tr><th>Live (official plays)</th><th class="num">Record</th><th class="num">Units</th><th class="num">ROI</th><th class="num">Hit</th></tr>'+
    urow('&#128293; A &middot; 10+ pt edge',u155.filter(function(r){return r.g==='A';}))+urow('&#127922; B &middot; 5-10 pt edge',u155.filter(function(r){return r.g==='B';}))+
    urow('All under 155',u155)+urow('Since the rule (12/15)',since(u155))+
    '<tr><td class="note">For comparison: unders at 155+ (no longer official)</td>'+(function(){var o=summ(U.filter(function(r){return r.l1>=155;}).map(function(r){return {res:r.r==='V'?null:r.r,u:r.u};}));return '<td class="num note">'+recTxt(o)+'</td><td class="num note">'+(o.n?sg(o.u,1):'&ndash;')+'</td><td class="num note">'+(o.roi==null?'&ndash;':sg(o.roi)+'%')+'</td><td></td>';})()+'</tr></table>';
  var bt=[['13+ pt edge (best spots)','58-31','+21.7','+24.4%','3 of 4'],['&#128293; A &middot; 10+ pt edge','151-104','+33.3','+13.0%','4 of 4'],['&#127922; B &middot; 5-10 pt edge','637-530','+49.1','+4.2%','3 of 4'],['All 5+ under 155','788-634','+82.4','+5.8%','&ndash;']];
  var bth='<table style="margin-top:12px"><tr><th>Backtest (4 seasons, vs opener)</th><th class="num">Record</th><th class="num">Units</th><th class="num">ROI</th><th class="num">Seasons up</th></tr>'+bt.map(function(b){return '<tr><td>'+b[0]+'</td><td class="num">'+b[1]+'</td><td class="num"><span class="pos">'+b[2]+'</span></td><td class="num">'+b[3]+'</td><td class="num">'+b[4]+'</td></tr>';}).join('')+'</table>';
  var u155p='<div class="panel" style="margin-top:14px"><h3>Totals: unders under 155</h3><div class="pn">The totals rule since 12/15: unders only, total under 155, 10+ pt edge = A, 5-10 = B. Live counts every official under whose last line before tip was under 155 (earlier plays that fit the rule count too), 1 unit a play. Follows the date and search filters above.</div>'+ut+bth+'<div class="note" style="margin-top:8px">Backtest: 2023-24 to 2026-27 (through 12/3), every game the model priced, graded at the opening line at -110; the 155 cut uses the closing total. Bet at the opener: against the close only the 10+ unders still made money.</div></div>';
  var mine={};trk().forEach(function(x){mine[x.id]=1;});
  var n=S.tn||150,shown=F.slice(0,n),days=[],by={};
  shown.forEach(function(r){var k=dayKey(r.ko);if(!by[k]){by[k]=[];days.push(k);}by[k].push(r);});
  var rows=days.map(function(k){var ds=summ(res(F.filter(function(r){return dayKey(r.ko)===k;})));
    return '<div class="grp"><b style="color:var(--text)">'+dayName(k)+'</b><span>'+(ds.n?recTxt(ds)+' &middot; '+uTxt(ds,2):by[k].length+' plays')+'</span></div>'+by[k].map(function(r){
      var moved=r.l0!=null&&r.l0!==r.l1?'flagged at '+trLine(r,r.l0)+' &middot; ':'';
      var gch=r.g0&&r.g0!==r.g?' <span class="note">(flagged '+r.g0+')</span>':'';
      var detail=r.m==='prop'?(r.act!=null?'had '+r.act:''):(r.sc?esc(short(r.away))+' '+String(r.sc).split('-')[0]+', '+esc(short(r.home))+' '+String(r.sc).split('-')[1]:'');
      var edge=r.m==='prop'?sg(r.ed)+'% edge':(r.ed!=null?r.ed+' pt edge':'');
      var btn=r.st==='pending'?(mine[r.id]?'<span class="trk in">&#10003; TRK</span>':'<button class="trk" onclick="window.__trkRow(&quot;'+esc(r.id).replace(/'/g,'&#39;')+'&quot;)">+TRK</button>'):'';
      return '<div class="trow '+(r.g||'')+(r.st==='dropped'?' off':'')+'"><div>'+badge(r.g)+'</div>'+
        '<div><div class="tplay">'+MKP[r.m]+' '+(r.m==='spread'?logo(r.side==='home'?r.home:r.away,18):'<span class="tcell">'+logo(r.away,16)+logo(r.home,16)+'</span>')+esc(trLabel(r))+(r.pr&&r.m==='prop'?' <span class="note">('+(r.pr>0?'+':'')+r.pr+')</span>':'')+gch+(r.pre?' <span class="tag">pre-launch</span>':'')+(r.rg?' <span class="tag" title="'+esc(r.rg)+'">regraded</span>':'')+(r.mine?' <span class="tag" title="Set by you in My bets; replaced by the automatic grade after the next run">graded by you</span>':'')+'</div>'+
        '<div class="note">'+esc(short(r.away))+' at '+esc(short(r.home))+' &middot; '+new Date(r.ko).toLocaleTimeString([], {hour:'numeric',minute:'2-digit'})+' &middot; '+moved+(r.md!=null?'model '+(r.m==='spread'?trLine(r,Math.round(r.md*10)/10):r.md)+' &middot; ':'')+edge+'</div></div>'+
        '<div class="tres">'+resPill(r.r,r.st)+'<div class="note">'+detail+'</div></div>'+
        '<div class="num tu">'+(r.r&&r.r!=='V'&&r.u!=null?'<span class="'+(r.u>=0?'pos':'neg')+'">'+sg(r.u,2)+'</span>':'')+btn+'</div></div>';}).join('');}).join('');
  var more=F.length>n?'<div style="padding:12px;text-align:center"><button class="tab" onclick="window.__tmore()">Show more ('+(F.length-n)+' left)</button></div>':'';
  return tools+kp+grid+u155p+'<div class="card">'+(rows||'<div class="empty">No plays match.</div>')+more+'</div>';}
function trMine(){
  var unit=S.unit||100,t=trk().slice().sort(function(a,b){return a.kickoff<b.kickoff?1:-1;});
  if(S.ttag)t=t.filter(function(x){return (x.tags||[]).indexOf(S.ttag)>=0;});
  var L=t.map(function(x){var r=TRI[x.id],auto=settleAt(r,x.line),res=x.res||auto;return {x:x,r:r,auto:auto,res:res==='V'?null:res,void:res==='V',u:payout(res,x.price),m:x.market||(r&&r.m),g:x.grade};});
  if(S.tst)L=L.filter(function(o){return S.tst==='pending'?(!o.res&&!o.void):o.res===S.tst;});
  var all=summ(L),pend=L.filter(function(o){return !o.res&&!o.void;}).length,dollars=L.reduce(function(a,o){return a+(o.res?o.u*(o.x.stake!=null?o.x.stake:unit):0);},0);
  var kp='<div class="kpis"><div class="kpi"><div class="l">Record</div><div class="v">'+(all.n?recTxt(all):'0-0')+'</div></div>'+
    '<div class="kpi"><div class="l">Units</div><div class="v '+(all.u>=0?'g':'')+'" style="'+(all.u<0?'color:var(--red)':'')+'">'+sg(all.u,2)+'</div><div class="s">'+(all.roi==null?'':sg(all.roi)+'% ROI')+'</div></div>'+
    '<div class="kpi"><div class="l">Profit</div><div class="v" style="color:'+(dollars>=0?'var(--neon)':'var(--red)')+'">'+(dollars<0?'-':'')+'$'+Math.abs(dollars).toFixed(0)+'</div><div class="s">at $<input class="f" style="width:64px;padding:3px 6px" value="'+unit+'" onchange="window.__unit(this.value)"> a unit</div></div>'+
    '<div class="kpi"><div class="l">Pending</div><div class="v">'+pend+'</div></div></div>';
  var grid='<div class="panel" style="margin-top:14px"><h3>By market</h3><table><tr><th></th><th class="num">Record</th><th class="num">Units</th><th class="num">ROI</th></tr>'+
    ['spread','total','prop'].map(function(m){var o=summ(L.filter(function(z){return z.m===m;}));return '<tr><td><b>'+MKN[m]+'</b></td><td class="num">'+recTxt(o)+'</td><td class="num">'+uTxt(o,2)+'</td><td class="num">'+(o.roi==null?'&ndash;':sg(o.roi)+'%')+'</td></tr>';}).join('')+
    '<tr><td><b>&#128293; A only</b></td>'+(function(){var o=summ(L.filter(function(z){return z.g==='A';}));return '<td class="num">'+recTxt(o)+'</td><td class="num">'+uTxt(o,2)+'</td><td class="num">'+(o.roi==null?'&ndash;':sg(o.roi)+'%')+'</td>';})()+'</tr></table></div>';
  var rows=L.map(function(o){var x=o.x,id=esc(JSON.stringify(x.id));
    return '<div class="trow '+(x.grade||'')+'"><div>'+badge(x.grade)+'</div><div><div class="tplay">'+(MKP[o.m]||'')+' '+esc(x.label)+'</div>'+
      '<div class="note">'+kick(x.kickoff)+' &middot; line <input class="f sm" value="'+(awaySpread(x)?-x.line:x.line)+'" onchange=\'window.__tedit('+id+',"line",this.value)\'> odds <input class="f sm" value="'+x.price+'" onchange=\'window.__tedit('+id+',"price",this.value)\'>'+
      (o.r&&o.r.st==='dropped'?' &middot; <span style="color:var(--amber)">model dropped this play before tip</span>':'')+'</div></div>'+
      '<div class="tres">'+(o.void?resPill('V'):resPill(o.res))+'<div class="note">'+(x.res?'set by you':o.auto?'auto':'')+'</div></div>'+
      '<div class="num tu">'+(o.res?'<span class="'+(o.u>=0?'pos':'neg')+'">'+sg(o.u,2)+'</span> ':'')+
      ['W','L','P'].map(function(r){return '<button class="tab sm'+(x.res===r?' on':'')+'" title="Set it yourself (tap again to go back to automatic)" onclick=\'window.__res('+id+',"'+r+'")\'>'+r+'</button>';}).join('')+
      '<button class="trk" title="Edit: stake, note, tags" onclick=\'window.__set("tedit",'+(S.tedit===x.id?'null':id)+')\'>&#9998;</button><button class="trk" onclick=\'window.__del('+id+')\'>&times;</button></div></div>'+
      ((x.tags&&x.tags.length)||x.note?'<div class="note" style="padding:0 14px 8px 86px">'+(x.tags||[]).map(function(g){return '<span class="tag">'+esc(g)+'</span>';}).join(' ')+(x.note?' '+esc(x.note):'')+'</div>':'')+(S.tedit===x.id?editPanel(x):'');}).join('');
  return kp+trExtras(L)+grid+'<div class="card">'+(rows||'<div class="empty">Tap +TRK on any play (Edge Board, Totals, Props, or Model plays here) to track it.</div>')+'</div>'+
    '<div class="pn" style="margin-top:8px">Graded automatically from the final score or box score at the line and odds you entered. W/L/P set it by hand; tap it again to go back to automatic. Saved in this browser only.</div>';}

function pagePerf(){var R=D.record||{},M=(R.markets||{})[S.perfMk]||{},G=M.grades||{};var mk=S.perfMk;
  var grow=function(g){var o=G[g]||{},n=(o.w||0)+(o.l||0);return '<tr><td>'+badge(g)+' '+GM[g][1]+'</td><td class="num">'+rec(o)+'</td><td class="num '+((o.units||0)>=0?'pos':'neg')+'">'+(n?sg(o.units)+'u':'&ndash;')+'</td><td class="num">'+(o.roi==null?'&ndash;':sg(o.roi)+'%')+'</td><td class="num hide-m">'+(n?Math.round(o.w/n*100)+'%':'&ndash;')+'</td></tr>';};
  var hist=(R.history||[]).filter(function(h){return h.market===mk&&(S.hist==='all'||h.final_grade===S.hist);}).slice(0,60);
  var acc=(D.lab||{}).accuracy||{},pa=(D.lab||{}).props_accuracy||{},diag=D.diagnostics||{};
  return '<div class="sh"><h2>Model Performance</h2><span class="sub">official plays, graded automatically</span></div>'+
  '<div class="tabs">'+[['spread','Spreads'],['total','Totals'],['prop','Props']].map(function(m){return '<button class="tab'+(mk===m[0]?' on':'')+'" onclick="window.__set(&quot;perfMk&quot;,&quot;'+m[0]+'&quot;)">'+m[1]+'</button>';}).join('')+'</div>'+
  '<div class="panel"><h3>Record by grade</h3><div class="pn">'+(R.since?'Tracked since '+new Date(R.since).toLocaleDateString()+'. ':'')+'Graded at the last line before tip, 1 unit a play.</div><table><tr><th>Grade</th><th class="num">Record</th><th class="num">Units</th><th class="num">ROI</th><th class="num hide-m">Hit</th></tr>'+['A','B','C'].map(grow).join('')+'</table></div>'+
  pageAs()+clvPanel()+weeklyPanel()+confidencePanel()+(mk==='prop'?muRecordPanel():'')+
  '<div class="panel"><h3>History</h3><div class="tabs">'+['all','A','B','C'].map(function(g){return '<button class="tab'+(S.hist===g?' on':'')+'" onclick="window.__set(&quot;hist&quot;,&quot;'+g+'&quot;)">'+(g==='all'?'All':GM[g][0]+' '+g)+'</button>';}).join('')+'</div>'+
  (hist.length?'<table>'+hist.map(function(h){return '<tr><td><b class="'+(h.result==='W'?'pos':h.result==='L'?'neg':'')+'">'+h.result+'</b></td><td>'+badge(h.final_grade)+' '+esc(h.market==='prop'?h.player+' '+(h.side==='over'?'O':'U')+h.final_line+' '+(h.prop_market||'').toLowerCase():h.market==='total'?(h.side==='under'?'U ':'O ')+h.final_line:short(h.side==='home'?h.home:h.away)+' '+(function(){var l=h.side==='home'?h.final_line:-h.final_line;return (l>0?'+':'')+l;})())+'</td><td class="note hide-m">'+esc(short(h.away))+' at '+esc(short(h.home))+'</td><td class="num">'+(h.actual!=null?h.actual:h.final_score||'')+'</td></tr>';}).join('')+'</table>':'<div class="pn">No graded plays yet.</div>')+'</div>'+
  (mk!=='prop'?'<div class="panel"><h3>Edge key &middot; '+(mk==='spread'?'spreads':'totals')+'</h3><div class="pn">Backtest vs opening lines, each season predicted by a model trained only on earlier seasons. &#127942; = up every season.</div>'+edgeKey(mk)+'</div>':'')+
  '<div class="panel"><h3>Accuracy</h3><div class="pn">Average miss in points (lower is better), backtest.</div><table><tr><th></th><th class="num">Model</th><th class="num">Market</th></tr><tr><td>Margin</td><td class="num">'+(acc.margin_mae||'&ndash;')+'</td><td class="num">'+(acc.market_spread_mae||'&ndash;')+'</td></tr><tr><td>Total</td><td class="num">'+(acc.total_mae||'&ndash;')+'</td><td class="num">'+(acc.market_total_mae||'&ndash;')+'</td></tr>'+
  Object.keys(pa).map(function(k){return '<tr><td>'+k+' (vs recent avg)</td><td class="num">'+pa[k].model_mae+'</td><td class="num">'+pa[k].recent_avg_mae+'</td></tr>';}).join('')+'</table></div>';}
function pageAs(){
  // every A play flagged since the model went live: official ones plus the pre-launch days (labeled)
  var off=((D.record||{}).history||[]).filter(function(h){return h.final_grade==='A';}).map(function(h){h._pre=0;return h;});
  var pre=(((D.prelaunch||{}).history)||[]).filter(function(h){return h.final_grade==='A';}).map(function(h){h._pre=1;return h;});
  var all=off.concat(pre).sort(function(a,b){return a.kickoff<b.kickoff?1:-1;});
  if(!all.length)return '';
  var by={};all.forEach(function(h){var k=h.market;by[k]=by[k]||{w:0,l:0,u:0};if(h.result==='W')by[k].w++;else if(h.result==='L')by[k].l++;by[k].u+=+(h.units||0);});
  var names={spread:'Spreads',total:'Totals',prop:'Props'};
  return '<div class="panel"><h3>&#128293; Every A play since launch</h3><div class="pn">All A grades the model has flagged, graded at the last line before tip, 1 unit each. '+
    'Plays marked <b>pre-launch</b> came before the official rules were set on 11/19 (then a 7+ pt spread edge was an A; now a spread needs a 10+ pt edge) and are not in the official record.</div>'+
    '<table><tr><th>Market</th><th class="num">W-L</th><th class="num">Units</th></tr>'+Object.keys(by).map(function(k){var b=by[k];return '<tr><td>'+(names[k]||k)+'</td><td class="num">'+b.w+'-'+b.l+'</td><td class="num '+(b.u>=0?'pos':'neg')+'">'+(b.u>=0?'+':'')+b.u.toFixed(1)+'u</td></tr>';}).join('')+'</table>'+
    '<table style="margin-top:10px">'+all.slice(0,80).map(function(h){var what=h.market==='prop'?esc(h.player||'')+' '+esc(h.prop_market||'')+' '+esc(h.side||'')+' '+h.final_line:
      esc(h.away||'')+' @ '+esc(h.home||'')+' &middot; '+(h.market==='total'?esc(h.side||'')+' '+h.final_line:esc(h.side==='home'?h.home:h.away)+' '+(h.side==='home'?(h.final_line>0?'+':'')+h.final_line:((-h.final_line)>0?'+':'')+(-h.final_line)));
      return '<tr><td><b class="'+(h.result==='W'?'pos':h.result==='L'?'neg':'')+'">'+(h.result||'&ndash;')+'</b></td><td>'+what+(h._pre?' <span class="pn">pre-launch</span>':'')+'</td><td class="num">'+(h.final_score||'')+'</td><td class="num">'+new Date(h.kickoff).toLocaleDateString()+'</td></tr>';}).join('')+'</table></div>';}
function render(){
  document.getElementById('nav').innerHTML=PAGES.map(function(p){return '<button class="'+(S.page===p[0]?'on':'')+'" onclick="window.__go(&quot;'+p[0]+'&quot;)">'+p[1]+'</button>';}).join('');
  document.getElementById('mnav').innerHTML=PAGES.map(function(p){return '<button class="'+(S.page===p[0]?'on':'')+'" onclick="window.__go(&quot;'+p[0]+'&quot;)">'+p[1].replace('Model ','').replace('Player ','')+'</button>';}).join('');
  document.getElementById('asof').textContent='Updated '+kick(D.meta.generated_at);
  var GROUPS=[['Trading',['overview','edge','matchups','props','totals']],['Research',['ratings','dvp','injuries','onoff']],['Results',['tracker','perf']]],PN={};PAGES.forEach(function(p){PN[p[0]]=p[1];});
  var ICO={overview:'M3 3h8v10H3zM13 3h8v6h-8zM13 11h8v10h-8zM3 15h8v6H3z',edge:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',matchups:'M3 4h7v16H3zM14 4h7v16h-7z',props:'M4 15l5-5 4 4 7-7M14 7h6v6',
    totals:'M12 4v16M5 9l7-5 7 5M5 15l7 5 7-5',ratings:'M4 20V10M10 20V4M16 20v-7M22 20H2',dvp:'M12 3l8 4v6c0 4-3.5 7-8 8-4.5-1-8-4-8-8V7z',injuries:'M3 3h18v18H3zM12 8v8M8 12h8',onoff:'M7 7h10a5 5 0 010 10H7A5 5 0 017 7zM7 10a2 2 0 100 4 2 2 0 000-4',tracker:'M3 3h18v18H3zM8 12l3 3 5-6',perf:'M3 3v18h18M7 15l4-4 3 3 6-7'};
  var sideRec=(function(){var all=gradedOfficial(),o=summ(all.map(function(r){return {res:r.r,u:r.u};}));return o.n?'<div class="side-rec"><div class="pd-l">Official record</div><b>'+recTxt(o)+'</b> <span class="'+(o.u>=0?'pos':'neg')+'">'+sg(o.u,1)+'u</span>'+spark(cumUnits(all),170,28)+'</div>':'';})();
  document.getElementById('side').innerHTML=GROUPS.map(function(g){return '<div class="side-g">'+g[0]+'</div>'+g[1].filter(function(id){return PN[id];}).map(function(id){return '<button class="'+(S.page===id?'on':'')+'" onclick="window.__go(&quot;'+id+'&quot;)"><svg viewBox="0 0 24 24"><path d="'+ICO[id]+'"/></svg>'+PN[id]+'</button>';}).join('');}).join('')+sideRec;
  var banner=D.meta.demo?'<div class="demo">&#9888; DEMO DATA: every number on this page is made up to preview the layout. Real numbers appear after the first run with API keys. Official rules are provisional until the backtest sets them.</div>':
    '<div class="demo" style="border-color:rgba(94,200,255,.4);color:var(--blue);background:rgba(94,200,255,.08)">Rules (from the backtest): unders 10+ and spreads 10+ = &#128293; A, unders 5-10 = &#127922; B. The edge is vs opening lines, so bet early.</div>';
  var body={overview:pageOverview,edge:pageEdge,matchups:pageMatchups,totals:pageTotals,props:pageProps,ratings:pageRatings,dvp:pageDvp,injuries:pageInjuries,onoff:pageOnOff,tracker:pageTracker,perf:pagePerf}[S.page]||pageEdge;
  document.getElementById('app').innerHTML=banner+body();}
render();
})();
</script></body></html>"""


def main():
    data = json.load(open(f"{config.DOCS_DATA_DIR}/latest.json"))
    # Tracker (12/2026): every official play, read straight from the play log so
    # it is the same on every device and doesn't wait on the export.
    from src.analysis import play_log
    lp = f"{config.DOCS_DATA_DIR}/play_log.json"
    pp = f"{config.DOCS_DATA_DIR}/play_log_provisional_nov17-19.json"
    if os.path.exists(lp):
        _log = play_log.load(lp)
        data["tracker"] = play_log.tracker(_log, play_log.load(pp) if os.path.exists(pp) else None)
        data["changes"] = play_log.changes(_log, (data.get("meta") or {}).get("generated_at") or "")
    js_dir = os.path.join(os.path.dirname(__file__), "dashboard_js")
    tpl = TEMPLATE.replace("/*__PROPS_JS__*/", open(os.path.join(js_dir, "props.js")).read())
    tpl = tpl.replace("/*__RESEARCH_JS__*/", open(os.path.join(js_dir, "research.js")).read())
    tpl = tpl.replace("/*__LINES_JS__*/", open(os.path.join(js_dir, "lines.js")).read())
    tpl = tpl.replace("/*__PHASE4_JS__*/", open(os.path.join(js_dir, "phase4.js")).read())
    tpl = tpl.replace("/*__ONOFF_JS__*/", open(os.path.join(js_dir, "onoff.js")).read())
    html = tpl.replace("__DATA__", json.dumps(data, default=str).replace("</", "<\\/"))
    with open("docs/dashboard.html", "w") as f:
        f.write(html)
    with open("docs/index.html", "w") as f:
        f.write('<meta http-equiv="refresh" content="0; url=dashboard.html">')
    print(f"Wrote docs/dashboard.html ({len(data.get('games', []))} games)")


if __name__ == "__main__":
    main()
