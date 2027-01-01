"""python make.py        (for the makers of Claude+) writes packs.json again: the newest version of each collection and the fingerprint of every skill"""
import json, re, subprocess, time
from concurrent.futures import ThreadPoolExecutor
import packs as P
WANT = {
 "design": ("Better looking pages and motion", {"emilkowalski/skills": ["animate", "break-ui", "choreograph", "fix-layout-shift", "review-animations"], "pbakaus/impeccable": ["impeccable"], "Nutlope/hallmark": ["hallmark"], "heydamir/unslop": ["unslop"], "anthropics/skills": ["frontend-design"]}),
 "code": ("Review, tidy up, test web apps, build MCP servers, find more skills", {"DietrichGebert/ponytail": "*", "caldoai/skills": ["untangle-codebase"], "anthropics/skills": ["webapp-testing", "mcp-builder"], "mattpocock/skills": ["handoff"], "vercel-labs/skills": ["find-skills"]}),
 "video": ("Videos made in code", {"heygen-com/hyperframes": "skills/", "latent-spaces/brag": "*", "HUANGCHIHHUNGLeo/claude-real-video@v0.10.7": ["claude-real-video"]}),
 "blender": ("Models, light, rigs and export in Blender", {"EL4CTEO/blender-skills": "*", "mromidev/claude-blender-skills": "*", "arjun988/blender-skills": ["blender-modeler", "procedural-modeling", "prop-artist"], "majidmanzarpour/blender-game-skills": ["blender-image-to-3d"]}),
 "roblox": ("Roblox games", {"TabooHarmony/roblox-brain": ["roblox-analytics", "roblox-animation-vfx", "roblox-architecture", "roblox-audio", "roblox-building", "roblox-camera", "roblox-cloud", "roblox-data", "roblox-debugging", "roblox-growth", "roblox-input", "roblox-luau", "roblox-monetization", "roblox-networking", "roblox-npc-ai", "roblox-performance", "roblox-physics", "roblox-publish-checklist", "roblox-security", "roblox-studio-mcp", "roblox-text", "roblox-tooling"], "gamedev-skills/awesome-gamedev-agent-skills": ["roblox-ui", "game-ui-ux"], "AshExplained/roblox-skills": ["roblox-animation-audio-feedback", "roblox-asset-pipeline", "roblox-creator-store-security-audit", "roblox-datastore-persistence", "roblox-debugging-bugfix", "roblox-game-ux", "roblox-luau-architecture", "roblox-performance-optimization", "roblox-playtest-qa", "roblox-quest-progression-systems", "roblox-security-economy", "roblox-studio-workflow", "roblox-ui-implementation", "roblox-world-level-design", "setup-roblox-skills", "write-a-skill", "zoom-out"]}),
 "music": ("Songs and music theory in Python", {"kennethreitz/pytheory-skill": "*"}),
 "web3d": ("3D web pages and quick 3D models", {"MengTo/Skills": ["build-threejs-scroll-worlds"]}),
}
OWN = {"design": ["design-proof", "visual-critic"], "code": ["plan-gaps"], "video": ["film-music", "epic-edit", "make-music", "release-video", "film-recipe", "film-series", "morph-promo", "video-sort", "visual-critic"], "music": ["make-music", "film-music"], "web3d": ["photoreal-threejs", "quick-3d"], "roblox": ["roblox-game-foundations", "roblox-stylized-world"]}      # ours, in the folder own
PROGRAM = {"video": {"claude-real-video": ["claude-real-video[whisper]==0.10.7", "claude_real_video"]}}      # skill: what pip installs, and how Python starts it; the skill is taken from the same version
SHORT = ("blender", "roblox", "music")      # big collections with telling names: a short line each
KIND = [("Apache", "Apache-2.0"), ("Attribution 4.0", "CC-BY-4.0"), ("MIT License", "MIT"), ("Permission is hereby granted", "MIT")]


def one(job):
    (repo, _, tag), names = job[0].partition("@"), job[1]; commit = subprocess.run(["git", "ls-remote", f"https://github.com/{repo}", *([f"refs/tags/{tag}^{{}}", f"refs/tags/{tag}"] if tag else ["HEAD"])], capture_output=True, text=True, check=True, timeout=30).stdout.split()[0]; t = time.time()
    files = P.fetch(repo, commit, [names] if names == "skills/" else [""]); found = {}; print(f"{time.time() - t:5.1f} s {sum(map(len, files.values())) / 2**20:6.1f} MB  {repo}", flush=True)
    for f in sorted(files, key=lambda f: (bool(tag) and not f.startswith("skills/"), f.count("/"), f)):
        if not f.endswith("/SKILL.md"): continue
        path = f[:-9]; m = re.search(rb"^name: *[\"']?([\w-]+)", files[f], re.M); n = m[1].decode() if m else path.split("/")[-1]
        if n not in found and (isinstance(names, str) or n in names): found[n] = path
    if "SKILL.md" in files and not found: print("NOTE", repo, "is one skill at its top; not taken")
    out, kinds = {}, set()
    for n, path in sorted(found.items()):
        s = P.pick(files, path); text = next((b.decode("utf-8", "ignore") for f, b in s.items() if P.LICENCE.match(f)), ""); kind = next((k for w, k in KIND if w in text), None)
        if not kind: print("LEFT OUT, no clear licence:", repo, n); continue
        kinds.add(kind); out[n] = [path, P.mark(s)]
    if not isinstance(names, str) and set(names) - set(found): print("NOT FOUND:", repo, set(names) - set(found))
    return {"commit": commit, "licence": ", ".join(sorted(kinds)), "skills": out}


if __name__ == "__main__":
    jobs = [(p, r, n) for p, (_, rs) in WANT.items() for r, n in rs.items()]
    with ThreadPoolExecutor(6) as ex: got = list(ex.map(lambda j: one(j[1:]), jobs))
    d = {p: {"what": w, "own": OWN.get(p, []), **({"short": True} if p in SHORT else {}), **({"program": PROGRAM[p]} if p in PROGRAM else {}), "from": {}} for p, (w, _) in WANT.items()}
    for (p, r, _), g in zip(jobs, got):
        if g["skills"]: d[p]["from"][r.partition("@")[0]] = g
    (P.HERE / "packs.json").write_text(json.dumps(d, indent=1), encoding="utf-8", newline="\n")
