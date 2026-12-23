# SPDX-License-Identifier: GPL-3.0-or-later
"""Only for the first look: writes fuentes.json with what its makers publish now, and prints it."""
import hashlib, json, sys, urllib.request
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "lucius-pruebas"}), timeout=300) as answer:
        return answer.read()
loader, game, api = "0.20.1", "26.4.1", "0.170.0+26.4.1"
profile = json.loads(get(f"https://meta.fabricmc.net/v2/versions/loader/{game}/{loader}/profile/json"))
print(json.dumps(profile)[:6000])
pieces = []
for library in profile["libraries"]:
    group, name, version = library["name"].split(":")[:3]
    path = f"{group.replace('.', '/')}/{name}/{version}/{name}-{version}.jar"
    url = library["url"].rstrip("/") + "/" + path
    pieces.append({"ruta": path, "url": url, "sha256": hashlib.sha256(get(url)).hexdigest()})
url = f"https://maven.fabricmc.net/net/fabricmc/fabric-api/fabric-api/{api}/fabric-api-{api}.jar"
java = {}
for system in ("linux", "windows"):
    found = json.loads(get(f"https://api.adoptium.net/v3/assets/latest/25/hotspot?architecture=x64&image_type=jre&os={system}&vendor=eclipse"))[0]
    package = found["binary"]["package"]
    print(system, found["version"]["semver"], package["size"])
    java[system] = {"url": package["link"], "sha256": package["checksum"]}
text = json.dumps({"fabric": {"version": loader, "principal": profile["mainClass"], "bibliotecas": pieces,
                              "api": {"url": url, "sha256": hashlib.sha256(get(url)).hexdigest()}}, "java": java}, indent=2)
open(sys.argv[1], "w").write(text + "\n")
print("== fuentes.json"); print(text); print("== fin")
manifest = json.loads(get("https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"))
version = json.loads(get(next(v for v in manifest["versions"] if v["id"] == game)["url"]))
print("== version"); print(json.dumps({k: v for k, v in version.items() if k not in ("libraries",)}, indent=1)[:9000])
print(json.dumps([[l["name"], l.get("rules")] for l in version["libraries"]])[:9000]); print("== fin de la version")
