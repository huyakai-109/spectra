"""Draws the README flow diagrams: python3 guide/visualize/assets/gen-flows.py (writes flow-step.svg, flow-auto.svg, flow-mvp.svg, flow-bug.svg next to it)."""
import os
OUT=os.path.dirname(os.path.abspath(__file__))
P={"you":("#E1F5EE","#0F6E56","#085041"),"ai":("#EEEDFE","#534AB7","#3C3489"),"stop":("#FAECE7","#993C1D","#712B13"),
   "eng":("#F1EFE8","#888780","#444441"),"gh":("#F1EFE8","#888780","#444441")}
W=820; CX,CW=230,360; SX,SW=620,170; NH=56; GAP=26
def esc(s): return s.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
class D:
    def __init__(s): s.o=[]
    def text(s,x,y,t,size=12,w="400",fill="#5F5E5A",anchor="middle",mono=False):
        f=' font-family="ui-monospace, Menlo, Consolas, monospace"' if mono else ''
        s.o.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{w}"{f} fill="{fill}">{esc(t)}</text>')
    def box(s,x,y,w,h,kind,title,sub=None,num=None):
        f,st,tx=P[kind]
        s.o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{f}" stroke="{st}" stroke-width="0.8"/>')
        cx=x+w/2
        if sub:
            s.text(cx,y+h/2-3,title,14,"600",tx); s.text(cx,y+h/2+15,sub,12,"400",st)
        else:
            s.text(cx,y+h/2+5,title,14,"600",tx)
        if num is not None:
            s.o.append(f'<circle cx="{x+20}" cy="{y+h/2}" r="10" fill="#FFFFFF" stroke="{st}" stroke-width="0.8"/>')
            s.text(x+20,y+h/2+4,str(num),11,"600",tx)
    def arrow(s,d,dash=False):
        da=' stroke-dasharray="4 3"' if dash else ''
        s.o.append(f'<path d="{d}" fill="none" stroke="#73726C" stroke-width="1.3" marker-end="url(#a)"{da}/>')
    def zone(s,x,y,w,h,label):
        s.o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="none" stroke="#534AB7" stroke-width="1" stroke-dasharray="6 4"/>')
        for k,line in enumerate(label.split("|")):
            s.text(30,y+18+k*17,line,13 if k==0 else 12,"600" if k==0 else "400","#3C3489","start")
    def save(s,name,title,desc,h):
        legend=[("you","You"),("ai","AI agents"),("eng","Engine / GitHub"),("stop","You approve")]
        lx=30; ly=h-24
        for k,lab in legend:
            f,st,_=P[k]; s.o.append(f'<rect x="{lx}" y="{ly-11}" width="14" height="14" rx="3" fill="{f}" stroke="{st}" stroke-width="0.8"/>')
            s.text(lx+20,ly,lab,12,"400","#444441","start"); lx+=44+len(lab)*7
        svg=(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" role="img" font-family="-apple-system, Segoe UI, Helvetica, Arial, sans-serif">\n'
             f'<title>{esc(title)}</title><desc>{esc(desc)}</desc>\n'
             '<defs><marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M2 1L8 5L2 9" fill="none" stroke="#73726C" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></marker></defs>\n'
             f'<rect width="{W}" height="{h}" fill="#FFFFFF"/>\n'+"\n".join(s.o)+"\n</svg>\n")
        open(f"{OUT}/{name}.svg","w").write(svg)
        pass

def column(d,y,items):
    """items: (kind,title,sub,num) stacked in the centre column with arrows; returns list of (top,bottom)."""
    pos=[]
    for k,it in enumerate(items):
        kind,title,sub,num=it[:4]
        if len(it)>4: y+=it[4]
        d.box(CX,y,CW,NH,kind,title,sub,num); pos.append((y,y+NH)); y+=NH+GAP
    for a,b in zip(pos,pos[1:]): d.arrow(f"M{CX+CW/2} {a[1]} L{CX+CW/2} {b[0]-2}")
    return pos

# 1. step by step
d=D(); d.text(30,36,"Step by step: a new feature",20,"700","#2C2C2A","start")
d.text(30,58,"You type each phase skill in Claude Code and watch the agents. You approve after the spec, the design and the plan.",13,"400","#5F5E5A","start")
items=[("you","Spec: /spectra-specify","you + agents: questions, mockups",1),
       ("stop","You approve the spec","spectra approve",None),
       ("ai","Design: you type /spectra-design","PM, ux-designer, architect, backend-lead",2,24),
       ("stop","Stop 1: you approve","spectra approve design",None),
       ("ai","Plan: you type /spectra-plan","area leads, qa-engineer, architect",3),
       ("stop","Stop 2: you approve","spectra approve plan",None),
       ("ai","Build: you type /spectra-build","leads code, verify, UI check, QA, review, PR",4),
       ("eng","PR auto-merge","when CI is green",None,24),
       ("you","Deploy","runbook in report.md",None)]
pos=column(d,90,items)
d.zone(CX-30,pos[2][0]-34,CW+60,pos[6][1]-pos[2][0]+48,"In Claude Code|you type each|phase skill and|watch the agents")
# fix loop beside build
by=pos[6][0]; d.box(SX+20,by,SW-20,NH,"ai","Fix","max 3 rounds")
d.arrow(f"M{CX+CW+30} {by+18} L{SX+18} {by+18}"); d.arrow(f"M{SX+20} {by+40} L{CX+CW+32} {by+40}")
d.text(SX+20+(SW-20)/2,by-8,"UI, QA or review fails",11,"400","#5F5E5A")
h=pos[-1][1]+70
d.save("flow-step","Spectra: step by step","A new feature, step by step: you write the spec with the agents and approve it, then type /spectra-design, approve the design, type /spectra-plan, approve the plan, type /spectra-build; the build checks the UI against the mockups in a browser after verify; the pull request merges when CI is green and you deploy.",h)

# 2. automatic with stops
d=D(); d.text(30,36,"Automatic, with stops",20,"700","#2C2C2A","start")
d.text(30,58,"Each approval with --run starts a Claude Code session in the background (/spectra-run). It runs to the next stop and ends.",13,"400","#5F5E5A","start")
items=[("you","Spec: /spectra-specify","you + agents: questions, mockups",1),
       ("stop","You approve the spec","spectra approve --run",None),
       ("ai","Design (the /spectra-design work)","PM, ux-designer, architect, backend-lead",2,24),
       ("stop","Stop 1: you approve","spectra approve design --run",None,24),
       ("ai","Plan (the /spectra-plan work)","area leads, qa-engineer, architect",3,24),
       ("stop","Stop 2: you approve","spectra approve plan --run",None,24),
       ("ai","Build (the /spectra-build work)","leads code, verify, UI check, QA, review, PR",4,24),
       ("eng","PR auto-merge","when CI is green",None),
       ("you","Deploy","runbook in report.md",None,24)]
pos=column(d,90,items)
for i,lab in ((2,"Background run 1|/spectra-run, no window;|ends at stop 1"),(4,"Background run 2|/spectra-run;|ends at stop 2"),(6,"Background run 3|/spectra-run;|ends at the PR")):
    d.zone(CX-30,pos[i][0]-34,CW+60,NH+48,lab) if i!=6 else d.zone(CX-30,pos[6][0]-34,CW+60,pos[7][1]-pos[6][0]+48,lab)
by=pos[6][0]; d.box(SX+20,by,SW-20,NH,"ai","Fix","max 3 rounds")
d.arrow(f"M{CX+CW+30} {by+18} L{SX+18} {by+18}"); d.arrow(f"M{SX+20} {by+40} L{CX+CW+32} {by+40}")
d.text(SX+20+(SW-20)/2,by-8,"UI, QA or review fails",11,"400","#5F5E5A")
# explanation on the left of run 1
y1=pos[2][0]
for k,l in enumerate(["Progress: /spectra-status","Log: .claude/state/runs/"]):
    d.text(30,y1+52+k*16,l,12,"400","#5F5E5A","start")
h=pos[-1][1]+70
d.save("flow-auto","Spectra: automatic with stops","The same stops as step by step, but each approval with --run starts /spectra-run in the background: it does the next phase's work with the same agents and ends at the next stop.",h)

# 3. MVP
d=D(); d.text(30,36,"MVP: the whole app, approved once",20,"700","#2C2C2A","start")
d.text(30,58,"You describe the app once; the agents write one spec per feature. One approval, then one pull request per feature, in order.",13,"400","#5F5E5A","start")
items=[("you","Describe the app: /spectra-specify --mvp","mvp.md + one spec and mockups per feature",1),
       ("stop","You approve the whole MVP","spectra approve mvp --run --no-stops",None),
       ("ai","Next feature: design, plan, build","same agents, no stops (policy gate checks the plan)",2,24),
       ("eng","Its PR merges","when CI is green",3),
       ("eng","Queue: go on with the next feature","it starts on the merged code",4),
       ("you","All merged: you deploy","runbook in each report.md",None,24)]
pos=column(d,90,items)
d.zone(CX-30,pos[2][0]-34,CW+60,pos[4][1]-pos[2][0]+48,'/spectra-run in the|background, one|feature at a time')
# loop back from queue to next feature
qy=pos[4][0]+NH/2; ny=pos[2][0]+NH/2
d.arrow(f"M{CX} {qy} L{CX-50} {qy} L{CX-50} {ny} L{CX-2} {ny}",dash=True)
d.text(CX-58,qy-14,"repeat:",12,"600","#3C3489","end"); d.text(CX-58,qy+2,"0002, 0003 ...",12,"400","#3C3489","end")
# stuck side
sy=pos[2][0]
f_,st_,tx_=P["stop"]
d.o.append(f'<rect x="{SX+20}" y="{sy}" width="{SW-20}" height="{NH+16}" rx="8" fill="{f_}" stroke="{st_}" stroke-width="0.8"/>')
d.text(SX+20+(SW-20)/2,sy+22,"Stuck?",14,"600",tx_)
d.text(SX+20+(SW-20)/2,sy+42,"the queue waits:",12,"400",st_); d.text(SX+20+(SW-20)/2,sy+58,"answer in report.md",12,"400",st_)
d.arrow(f"M{CX+CW+30} {sy+NH/2} L{SX+18} {sy+NH/2}",dash=True)
d.text(SX+20,pos[3][0]+20,"Progress:",12,"600","#444441","start"); d.text(SX+20,pos[3][0]+36,"spectra queue status",12,"600","#444441","start"); d.text(SX+20,pos[3][0]+54,"MVP queue: 1/3 merged,",12,"400","#5F5E5A","start"); d.text(SX+20,pos[3][0]+70,"now 0002-products",12,"400","#5F5E5A","start")
h=pos[-1][1]+70
d.save("flow-mvp","Spectra: an MVP","Describe the whole app once with /spectra-specify --mvp; approve every feature with one command; /spectra-run builds them one after another in the background, each to its own pull request, starting the next one after the merge.",h)
# 4. bug lane
d=D(); d.text(30,36,"Bug fix: the bug lane",20,"700","#2C2C2A","start")
d.text(30,58,"For a feature that exists and works wrong. The fix starts with a test that fails because of the bug; the AI may not change that test.",13,"400","#5F5E5A","start")
items=[("you","Found a bug: /spectra-plan --bug","describe what is wrong and how to reproduce it",1),
       ("stop","You approve the plan","spectra approve plan",None),
       ("ai","Failing test first","it shows the bug; spectra red: verify fails",2,24),
       ("eng","The test is locked","the hook blocks every edit to it",None),
       ("ai","Fix the code","until verify passes",3),
       ("eng","The PR opens: the lock ends","people review, accept and merge",None,24),
       ("you","Deploy","runbook in report.md",None)]
pos=column(d,90,items)
d.zone(CX-30,pos[2][0]-34,CW+60,pos[4][1]-pos[2][0]+48,"/spectra-build|test first,|then the fix")
ly=pos[3][0]; d.box(SX+20,ly,SW-20,NH,"stop","Test itself wrong?","you: spectra unlock")
d.arrow(f"M{CX+CW+30} {ly+NH/2} L{SX+18} {ly+NH/2}",dash=True)
fy=pos[4][0]; d.box(SX+20,fy,SW-20,NH,"eng","AI edits the test?","blocked by the hook")
d.arrow(f"M{CX+CW+30} {fy+NH/2} L{SX+18} {fy+NH/2}",dash=True)
ux=SX+20; uy=pos[0][0]+4
for k,(line,bold) in enumerate([("Use it when",True),("a feature that exists",False),("works wrong, low risk",False),
                                ("",False),("Not for",True),("new features; sign-in,",False),("payments, data,",False),
                                ("migrations: use",False),("/spectra-specify",False)]):
    if line:
        d.text(ux,uy+k*16,line,12,"600" if bold else "400","#444441" if bold else "#5F5E5A","start")
h=pos[-1][1]+70
d.save("flow-bug","Spectra: a bug fix","A bug fix in the bug lane: you describe the bug with /spectra-plan --bug and approve the plan; the AI first writes a test that fails because of the bug and records it with spectra red, the hook locks that test, the AI fixes the code until verify passes, and the lock ends when the pull request opens. Only a person can unlock a wrong test.",h)
print("ok")
