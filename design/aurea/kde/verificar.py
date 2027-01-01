import json,pathlib,xml.etree.ElementTree as ET,sys
r=pathlib.Path(__file__).parent; ok=[]
def c(n,cond): ok.append((n,bool(cond))); print(("PASS " if cond else "FAIL ")+n)
for p in r.rglob("*.json"): json.loads(p.read_text())
c("json valido",True)
for p in r.rglob("*.svg"): ET.parse(p)
c("svg valido",True)
t=json.loads((r/"tokens/aurea-v1.json").read_text())
c("opacidad 88/82/100",t["glass"]["dia"]["opacity"]==0.88 and t["glass"]["noche"]["opacity"]==0.82 and t["glass"]["esencial"]["opacity"]==1.0)
c("fundido 160 atomico",t["motion"]["decorativeFadeMs"]==160 and t["motion"]["atomicTextSwap"])
for k in ("dia","noche","esencial"):
 c(f"look-and-feel {k}",(r/f"plasma/look-and-feel/org.lucius.aurea.{k}/contents/defaults").exists())
 c(f"cielo {k}",(r/f"wallpapers/aurea-cielo-{k}/contents/images/1920x1080.svg").exists())
q=(r/"sddm/themes/aurea/Main.qml").read_text()
c("login sin red, foco pass","http" not in q and "focus: true" in q)
lay=(r/"plasma/look-and-feel/org.lucius.aurea.dia/contents/layouts/org.kde.plasma.desktop-layout.js").read_text()
c("panel+Arca","floating = true" in lay and "kickoff" in lay)
print(f"{sum(v for _,v in ok)}/{len(ok)} PASS"); sys.exit(0 if all(v for _,v in ok) else 1)
