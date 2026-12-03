"""Vẽ thẻ project / thống kê / ngôn ngữ cho profile, theo phong cách pixel đại dương.

Chạy bằng GitHub Action mỗi ngày (xem .github/workflows/cards.yml), không phụ thuộc dịch vụ ngoài.
Dùng biến môi trường GITHUB_TOKEN nếu có (nhiều lượt gọi API hơn, lấy được số commit).
"""
import json
import os
import urllib.request
from html import escape
from pathlib import Path

USER = "thanhhfishyu"
OUT = Path(__file__).resolve().parent.parent / "assets" / "cards"

# Thứ tự thẻ trong README. Mô tả dùng khi repo chưa có description.
PINS = [
    ("TeamSailfish", "Sailfish-Classroom", "AI virtual students that help tutors practice teaching. Built with TeamSailfish."),
    (USER, "Fishyu-Hoshi", "Windows desktop assistant that works on your screen, in a background browser and on files."),
    (USER, "Fishyu-Sche", "Student planner for Android: scans your timetable, AI fits tasks into free slots."),
    (USER, "Fishyu-Translate", "Translates Chinese/Japanese on screen and overlays the translation in place."),
    (USER, "FishyuNoteblock", "Turns MIDI into Minecraft note block circuits, with a 3D preview."),
    (USER, "FLazy", "Flips pages and OCRs a whole book on Android."),
]

BG, EDGE, TITLE, TEXT, DIM, CORAL = "#0A1628", "#1B4F8A", "#8FD3E8", "#CAF0F8", "#5C7A99", "#F4A261"
LANG_COLORS = {
    "Python": "#3572A5", "Kotlin": "#A97BFF", "JavaScript": "#F1E05A", "TypeScript": "#3178C6",
    "HTML": "#E34C26", "CSS": "#563D7C", "Java": "#B07219", "Shell": "#89E051", "Batchfile": "#C1F12E",
    "Vue": "#41B883", "Dockerfile": "#384D54", "C++": "#F34B7D", "Go": "#00ADD8",
}
FONT = "font-family:Consolas,'Fira Code','Courier New',monospace"
TOKEN = os.environ.get("GITHUB_TOKEN", "")


def api(url, data=None):
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data else None)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "fishyu-cards")
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def wrap(text, width):
    lines, cur = [], ""
    for w in text.split():
        if len(cur) + len(w) + 1 > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return lines


def fish(x, y, color=CORAL, s=3):
    """Cá pixel nhỏ (7x5 ô)."""
    rows = ["...##..", "#.#####", "######o", "#.#####", "...##.."]
    out = []
    for j, r in enumerate(rows):
        for i, c in enumerate(r):
            if c != ".":
                out.append(f'<rect x="{x+i*s}" y="{y+j*s}" width="{s}" height="{s}" fill="{BG if c == "o" else color}"/>')
    return "".join(out)


def frame(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="8" fill="{BG}" stroke="{EDGE}"/>{body}</svg>')


def pin_card(owner, name, fallback):
    r = api(f"https://api.github.com/repos/{owner}/{name}")
    desc = r.get("description") or fallback
    lang = r.get("language") or ""
    lines = wrap(desc, 52)[:2]
    body = [fish(16, 17), f'<text x="44" y="30" style="{FONT};font-size:15px;font-weight:700" fill="{TITLE}">{escape(name)}</text>']
    if owner != USER:
        body.append(f'<text x="384" y="30" text-anchor="end" style="{FONT};font-size:11px" fill="{DIM}">{escape(owner)}</text>')
    for i, l in enumerate(lines):
        body.append(f'<text x="16" y="{58 + i*17}" style="{FONT};font-size:12px" fill="{TEXT}">{escape(l)}</text>')
    x = 16
    if lang:
        body.append(f'<rect x="{x}" y="96" width="9" height="9" fill="{LANG_COLORS.get(lang, TITLE)}"/>')
        body.append(f'<text x="{x+15}" y="105" style="{FONT};font-size:12px" fill="{TEXT}">{escape(lang)}</text>')
        x += 30 + len(lang) * 7
    body.append(f'<text x="{x}" y="105" style="{FONT};font-size:12px" fill="{CORAL}">★ {r.get("stargazers_count", 0)}</text>')
    x += 50
    if r.get("forks_count"):
        body.append(f'<text x="{x}" y="105" style="{FONT};font-size:12px" fill="{DIM}">⑂ {r["forks_count"]}</text>')
    return frame(400, 122, "".join(body))


def own_repos():
    return [r for r in api(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner") if not r["fork"]]


def rank_of(commits, prs, issues, reviews, stars, followers):
    """Công thức rank của github-readme-stats: trung vị và trọng số từng chỉ số, ra phần trăm xếp hạng."""
    exp_cdf = lambda x: 1 - 2 ** -x
    log_cdf = lambda x: x / (1 + x)
    parts = [
        (2, exp_cdf(commits / 250)), (3, exp_cdf(prs / 50)), (1, exp_cdf(issues / 25)),
        (1, exp_cdf(reviews / 2)), (4, log_cdf(stars / 50)), (1, log_cdf(followers / 10)),
    ]
    rank = 1 - sum(w * v for w, v in parts) / sum(w for w, _ in parts)
    pct = rank * 100
    for t, lv in zip([1, 12.5, 25, 37.5, 50, 62.5, 75, 87.5, 100], ["S", "A+", "A", "A-", "B+", "B", "B-", "C+", "C"]):
        if pct <= t:
            return lv, pct
    return "C", pct


def stats_card(repos):
    stars = sum(r["stargazers_count"] for r in repos)
    commits = prs = issues = reviews = followers = 0
    if TOKEN:
        q = """query($u:String!){user(login:$u){
                 contributionsCollection{totalCommitContributions restrictedContributionsCount totalPullRequestReviewContributions}
                 pullRequests{totalCount} issues{totalCount} followers{totalCount}}}"""
        u = api("https://api.github.com/graphql", {"query": q, "variables": {"u": USER}})["data"]["user"]
        c = u["contributionsCollection"]
        commits = c["totalCommitContributions"] + c["restrictedContributionsCount"]
        prs, issues = u["pullRequests"]["totalCount"], u["issues"]["totalCount"]
        reviews, followers = c["totalPullRequestReviewContributions"], u["followers"]["totalCount"]
    rows = [("commits (this year)", commits), ("pull requests", prs), ("issues", issues),
            ("stars earned", stars), ("public repos", len(repos))]
    level, pct = rank_of(commits, prs, issues, reviews, stars, followers)

    body = [fish(16, 17), f'<text x="44" y="30" style="{FONT};font-size:15px;font-weight:700" fill="{TITLE}">~/stats</text>']
    for i, (k, v) in enumerate(rows):
        y = 60 + i * 22
        body.append(f'<text x="20" y="{y}" style="{FONT};font-size:13px" fill="{TEXT}">{k}</text>')
        body.append(f'<text x="290" y="{y}" text-anchor="end" style="{FONT};font-size:13px;font-weight:700" fill="{CORAL}">{v}</text>')
    # Vòng rank: phần tô màu = phần trăm người bạn vượt qua.
    cx, cy, r = 385, 88, 40
    circ = 2 * 3.14159 * r
    done = circ * (100 - pct) / 100
    body.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{EDGE}" stroke-width="7"/>')
    body.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{CORAL}" stroke-width="7" '
                f'stroke-dasharray="{done:.1f} {circ:.1f}" transform="rotate(-90 {cx} {cy})"/>')
    body.append(f'<text x="{cx}" y="{cy+9}" text-anchor="middle" style="{FONT};font-size:26px;font-weight:700" fill="{TEXT}">{level}</text>')
    body.append(f'<text x="{cx}" y="{cy+r+22}" text-anchor="middle" style="{FONT};font-size:11px" fill="{DIM}">top {pct:.0f}%</text>')
    return frame(460, 60 + len(rows) * 22, "".join(body))


def langs_card(repos):
    total = {}
    for r in repos:
        for k, v in api(r["languages_url"]).items():
            total[k] = total.get(k, 0) + v
    top = sorted(total.items(), key=lambda kv: -kv[1])[:6]
    s = sum(v for _, v in top) or 1
    body = [fish(16, 17), f'<text x="44" y="30" style="{FONT};font-size:15px;font-weight:700" fill="{TITLE}">~/languages</text>']
    # Thanh tỉ lệ dạng pixel
    x = 20
    for k, v in top:
        w = max(4, round(296 * v / s / 4) * 4)
        body.append(f'<rect x="{x}" y="46" width="{w}" height="10" fill="{LANG_COLORS.get(k, TITLE)}"/>')
        x += w
    for i, (k, v) in enumerate(top):
        cx, cy = 20 + (i % 2) * 160, 82 + (i // 2) * 22
        body.append(f'<rect x="{cx}" y="{cy-9}" width="9" height="9" fill="{LANG_COLORS.get(k, TITLE)}"/>')
        body.append(f'<text x="{cx+15}" y="{cy}" style="{FONT};font-size:12px" fill="{TEXT}">{escape(k)} {100*v/s:.1f}%</text>')
    return frame(350, 82 + ((len(top) + 1) // 2) * 22, "".join(body))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for owner, name, desc in PINS:
        try:
            (OUT / f"pin-{name}.svg").write_text(pin_card(owner, name, desc), encoding="utf-8")
        except Exception as e:  # giữ thẻ cũ nếu lần này lỗi
            print("skip", name, e)
    repos = own_repos()
    (OUT / "stats.svg").write_text(stats_card(repos), encoding="utf-8")
    (OUT / "langs.svg").write_text(langs_card(repos), encoding="utf-8")
    print("ok", sorted(p.name for p in OUT.iterdir()))


if __name__ == "__main__":
    main()
