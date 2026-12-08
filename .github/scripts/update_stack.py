#!/usr/bin/env python3
"""Rebuild the Tech Stack table in README.md from your public repositories."""
import json
import os
import re
import sys
import urllib.request

# ---- Settings you can edit ------------------------------------------------
# Skills that code cannot reveal, or that live in private repos.
ALWAYS = ["git", "github", "vscode", "postman", "figma"]
# Forks are skipped unless named here (add team projects you worked on).
INCLUDE_FORKS = []
# Repositories to ignore.
EXCLUDE = []
# ---------------------------------------------------------------------------

CATEGORIES = {
    "Languages": "js ts java kotlin py html css c cpp cs php go dart swift",
    "Frontend": "react nextjs vue angular redux vite tailwind bootstrap materialui",
    "Backend": "nodejs express spring django flask fastapi",
    "Databases": "mongodb mysql postgres sqlite redis firebase",
    "Mobile & DevOps": "androidstudio gradle docker kubernetes rabbitmq kafka",
    "Tools": "git github vscode postman figma jest",
}
LANGUAGES = {
    "JavaScript": "js", "TypeScript": "ts", "Java": "java", "Kotlin": "kotlin",
    "Python": "py", "HTML": "html", "CSS": "css", "C": "c", "C++": "cpp",
    "C#": "cs", "PHP": "php", "Go": "go", "Dart": "dart", "Swift": "swift",
}
NPM = {
    "react": "react", "next": "nextjs", "vue": "vue", "@angular/core": "angular",
    "redux": "redux", "@reduxjs/toolkit": "redux", "vite": "vite",
    "tailwindcss": "tailwind", "bootstrap": "bootstrap",
    "react-bootstrap": "bootstrap", "@mui/material": "materialui",
    "express": "express", "mongoose": "mongodb", "mongodb": "mongodb",
    "mysql": "mysql", "mysql2": "mysql", "pg": "postgres", "sqlite3": "sqlite",
    "redis": "redis", "ioredis": "redis", "firebase": "firebase",
    "firebase-admin": "firebase", "amqplib": "rabbitmq", "kafkajs": "kafka",
    "jest": "jest",
}
# Text searched for in Java, Python and Docker Compose files.
KEYWORDS = {
    "spring-boot": "spring", "org.springframework.boot": "spring",
    "django": "django", "flask": "flask", "fastapi": "fastapi",
    "mysql": "mysql", "postgres": "postgres", "mongo": "mongodb",
    "redis": "redis", "rabbitmq": "rabbitmq", "kafka": "kafka",
    "firebase": "firebase",
}
MANIFEST = re.compile(
    r"(^|/)(package\.json|pom\.xml|build\.gradle(\.kts)?|libs\.versions\.toml|"
    r"requirements\.txt|pyproject\.toml|Dockerfile|(docker-)?compose\.ya?ml)$"
)
START, END = "<!-- STACK:START -->", "<!-- STACK:END -->"


def detect(path, text):
    """Return the icons suggested by one project file."""
    name, found = path.rsplit("/", 1)[-1], set()
    if name == "Dockerfile":
        return {"docker"}
    if name == "package.json":
        try:
            data = json.loads(text)
        except ValueError:
            return found
        found.add("nodejs")
        for key in ("dependencies", "devDependencies"):
            found.update(NPM[d] for d in data.get(key, {}) if d in NPM)
        return found
    low = text.lower()
    found.update(icon for word, icon in KEYWORDS.items() if word in low)
    if "gradle" in name or name == "libs.versions.toml":
        found.add("gradle")
        if "com.android" in low or "android.application" in low:
            found.add("androidstudio")
    if "compose." in name:
        found.add("docker")
    return found


def api(url, raw=False):
    headers = {"Accept": "application/vnd.github.raw+json" if raw
               else "application/vnd.github+json"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    request = urllib.request.Request("https://api.github.com" + url, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        body = response.read().decode("utf-8", "replace")
    return body if raw else json.loads(body)


def scan(user):
    repos, page = [], 1
    while True:
        batch = api(f"/users/{user}/repos?type=owner&per_page=100&page={page}")
        repos += batch
        if len(batch) < 100:
            break
        page += 1

    icons = set()
    for repo in repos:
        name = repo["name"]
        if name == user or name in EXCLUDE or not repo["size"]:
            continue
        if repo["fork"] and name not in INCLUDE_FORKS:
            continue
        base = f"/repos/{user}/{name}"
        for language, size in api(base + "/languages").items():
            if language in LANGUAGES and size > 2000:
                icons.add(LANGUAGES[language])
        branch = urllib.request.quote(repo["default_branch"], safe="")
        tree = api(f"{base}/git/trees/{branch}?recursive=1")["tree"]
        files = [f["path"] for f in tree if f["type"] == "blob"
                 and MANIFEST.search(f["path"]) and "node_modules/" not in f["path"]]
        for path in files[:40]:
            text = api(f"{base}/contents/{urllib.request.quote(path)}", raw=True)
            icons |= detect(path, text)
        print("Scanned", name)
    return icons


def table(icons):
    rows = ["| Area | Technologies |", "| :--- | :--- |"]
    for title, ids in CATEGORIES.items():
        used = [i for i in ids.split() if i in icons]
        if used:
            rows.append(
                f'| **{title}** | <img src="https://skillicons.dev/icons?i='
                f'{",".join(used)}" alt="{", ".join(used)}" /> |')
    return "\n".join(rows)


def main():
    icons = scan(os.environ.get("GITHUB_REPOSITORY_OWNER", "nadilliyanage"))
    if not icons:
        sys.exit("Nothing detected, README left unchanged.")
    with open("README.md", encoding="utf-8") as f:
        readme = f.read()
    if START not in readme or END not in readme:
        sys.exit("STACK markers are missing from README.md")
    before, rest = readme.split(START, 1)
    after = rest.split(END, 1)[1]
    with open("README.md", "w", encoding="utf-8") as f:
        f.write(f"{before}{START}\n{table(icons | set(ALWAYS))}\n{END}{after}")


if __name__ == "__main__":
    main()
