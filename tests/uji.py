import json, pathlib, re, shutil, subprocess, sys, tempfile
root = pathlib.Path(__file__).resolve().parent.parent
mal = "https://myanimelist.net/anime/"
rows = [
 {"title":"Death Note","type":"TV","episodes":37,"animeSeason":{"season":"FALL","year":2006},"tags":["mystery"],"score":{"arithmeticMean":8.6},"sources":[mal+"1535"],"relatedAnime":[mal+"2994"]},
 {"title":"Death Note: Rewrite","type":"SPECIAL","animeSeason":{"season":"SUMMER","year":2007},"score":{"arithmeticMean":7.7},"sources":[mal+"2994"]},
 {"title":"[Contoh] *aneh* | <x>","type":"TV","score":{"arithmeticMean":9},"sources":[mal+"9"]},
 {"title":"Dilewati","tags":["hentai"],"sources":[mal+"5"]}]
with tempfile.TemporaryDirectory() as d:
    repo = pathlib.Path(d) / "r"
    shutil.copytree(root, repo, ignore=shutil.ignore_patterns("anime", "indeks", ".git"))
    (repo / "data/halaman.txt").write_text("")
    src = pathlib.Path(d) / "s.json"
    src.write_text(json.dumps({"lastUpdate": "2026-07-03", "data": rows}))
    run = lambda: subprocess.run([sys.executable, repo / "scripts/buat.py", src], check=True)
    run()
    page = next((repo / "anime").glob("*/death-note-m1535.md"))
    page.write_text(page.read_text().replace("_Belum diisi._", "Tulisan anggota.", 1))
    rows[0]["episodes"] = 38
    src.write_text(json.dumps({"lastUpdate": "2026-07-03", "data": rows}))
    run()
    assert "Tulisan anggota." in page.read_text() and "| Episode | 38 |" in page.read_text()
    assert len(list((repo / "anime").glob("*/*.md"))) == 2
    # Semua tautan relatif antarfile harus ada.
    for f in [*repo.glob("anime/*/*.md"), *repo.glob("indeks/**/*.md")]:
        for link in re.findall(r"(?<!\\)\]\(([^)]+\.md)\)", f.read_text()):
            assert (f.parent / link).exists(), (f.name, link)
    assert "Dilewati" not in (repo / "indeks/a-z/d-1.md").read_text()
print("OK")
