#!/usr/bin/env python3
"""Buat halaman dan indeks Markdown dari anime-offline-database.

Pakai: python3 scripts/buat.py SUMBER.json [--skor 8.0] [--sejak 2025]
Di halaman anime, hanya blok di antara penanda data yang ditulis ulang.
"""
import argparse, collections, hashlib, json, pathlib, re, shutil, unicodedata

ROOT = pathlib.Path(__file__).resolve().parent.parent
MULAI, SELESAI = "<!-- data:mulai (dibuat otomatis, jangan disunting) -->", "<!-- data:selesai -->"
GENRE = ["action","adventure","comedy","drama","ecchi","fantasy","horror","mecha","music","mystery",
         "psychological","romance","sci-fi","slice of life","sports","supernatural","thriller",
         "shounen","shoujo","seinen","josei"]
MUSIM = {"WINTER": (1, "Winter"), "SPRING": (2, "Spring"), "SUMMER": (3, "Summer"), "FALL": (4, "Fall")}
TIPE = {"TV":"TV","MOVIE":"Film","OVA":"OVA","ONA":"ONA","SPECIAL":"Spesial"}
PER = 500

def esc(s):
    return re.sub(r"([\\`*_\[\]<>|#~])", r"\\\1", " ".join(str(s).split()))

def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:60].strip("-")

def kode(a):
    for awalan, pola in (("m", r"myanimelist\.net/anime/(\d+)"), ("a", r"anilist\.co/anime/(\d+)")):
        for url in a.get("sources") or []:
            if found := re.search(pola, url):
                return awalan + found[1]
    return "x" + hashlib.sha1((a["title"] + "".join(a.get("sources") or [])).encode()).hexdigest()[:10]

def skor(a):
    return (a.get("score") or {}).get("arithmeticMean") or 0

def tahun(a):
    return (a.get("animeSeason") or {}).get("year") or 0

def blok(a, k, semua):
    musim = MUSIM.get((a.get("animeSeason") or {}).get("season"), (0, ""))[1]
    baris = [MULAI, "", "| | |", "|---|---|",
             f"| Tipe | {TIPE.get(a.get('type'), '?')} |",
             f"| Episode | {a.get('episodes') or '?'} |",
             f"| Rilis | {(musim + ' ' + str(tahun(a) or '?')).strip()} |",
             f"| Studio | {esc(', '.join(a.get('studios') or [])) or '?'} |",
             f"| Skor | {f'{skor(a):.2f}' if skor(a) else '?'} |"]
    genre = [f"[{g}](../../indeks/genre/{slug(g)}-1.md)" for g in GENRE if g in (a.get("tags") or [])]
    if genre:
        baris.append(f"| Genre | {', '.join(genre)} |")
    referensi = [u for u in a.get("sources") or []
                 if re.fullmatch(r"https://(myanimelist\.net|anilist\.co)/anime/\d+", u)]
    if referensi:
        baris += ["", "**Referensi:** " + " · ".join(referensi)]
    terkait = sorted({semua[u] for u in a.get("relatedAnime") or [] if u in semua} - {k})
    if terkait:
        baris += ["", "**Terkait:**"] + [f"- [{esc(t)}](../{p})" for t, p in terkait_nama(terkait)]
    return "\n".join(baris + ["", SELESAI])

NAMA = {}
def terkait_nama(kunci):
    return [NAMA[k] for k in kunci if k in NAMA][:12]

def tulis_halaman(path, judul, isi_blok):
    if path.exists():
        lama = path.read_text(encoding="utf-8")
        if lama.count(MULAI) != 1 or lama.count(SELESAI) != 1:
            print(f"Dilewati, penanda data rusak: {path.relative_to(ROOT)}")
            return
        depan, sisa = lama.split(MULAI)
        belakang = sisa.split(SELESAI)[1]
        teks = depan + isi_blok + belakang
    else:
        teks = (f"# {esc(judul)}\n\n[🏠 Beranda](../../README.md) · [📚 Indeks](../../indeks/README.md) · "
                f"[💬 Diskusi](../../../../discussions)\n\n{isi_blok}\n\n"
                "## Sinopsis\n\n_Belum diisi._\n\n## Karakter\n\n_Belum diisi._\n\n## Trivia\n\n_Belum diisi._\n")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(teks, encoding="utf-8")

def tulis_daftar(folder, nama, judul, item):
    """Tulis daftar berhalaman: nama-1.md, nama-2.md, ..."""
    folder.mkdir(parents=True, exist_ok=True)
    total = max(1, -(-len(item) // PER))
    for n in range(total):
        nav = ["[🏠 Beranda](../../README.md)", "[📚 Indeks](../README.md)"]
        if n:
            nav.append(f"[← Sebelumnya]({nama}-{n}.md)")
        if n + 1 < total:
            nav.append(f"[Berikutnya →]({nama}-{n + 2}.md)")
        menu = " · ".join(nav)
        teks = (f"# {judul}\n\n{menu}\n\n{len(item)} judul · halaman {n + 1}/{total}\n\n"
                + "\n".join(item[n * PER:(n + 1) * PER]) + f"\n\n{menu}\n")
        (folder / f"{nama}-{n + 1}.md").write_text(teks, encoding="utf-8")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("sumber")
    p.add_argument("--skor", type=float, default=8.0)
    p.add_argument("--sejak", type=int, default=2025)
    args = p.parse_args()
    data = json.loads(pathlib.Path(args.sumber).read_text(encoding="utf-8"))
    anime = [a for a in data["data"] if a.get("title") and "hentai" not in (a.get("tags") or [])]
    diminta = {l.split("#")[0].strip() for l in (ROOT / "data/halaman.txt").read_text().splitlines()} - {""}
    ada = {f.stem.rsplit("-", 1)[-1]: f for f in (ROOT / "anime").glob("*/*.md")}

    semua, pilihan, jalur = {}, [], {}
    for a in anime:
        k = kode(a)
        for u in a.get("sources") or []:
            semua[u] = k
        # Skor saja tidak cukup untuk anime baru, jadi keduanya digabung.
        if k in ada or k in diminta or skor(a) >= args.skor or (tahun(a) >= args.sejak and skor(a) >= 7):
            s = slug(a["title"])
            path = ada.get(k) or ROOT / "anime" / (s[:1] or "0") / f"{s or 'anime'}-{k}.md"
            jalur[k] = path.relative_to(ROOT / "anime").as_posix()
            NAMA[k] = (a["title"], jalur[k])
            pilihan.append((a, k, path))
    for a, k, path in pilihan:
        tulis_halaman(path, a["title"], blok(a, k, semua))

    az, genre, musim = (collections.defaultdict(list) for _ in range(3))
    for a in sorted(anime, key=lambda a: a["title"].casefold()):
        k = kode(a)
        info = " · ".join(x for x in (TIPE.get(a.get("type"), ""), str(tahun(a) or "")) if x)
        if k in jalur:
            baris = f"- 📄 [{esc(a['title'])}](../../anime/{jalur[k]}) {info}"
        else:
            baris = f"- {esc(a['title'])} {info} `{k}`"
        huruf = slug(a["title"])[:1]
        az[huruf if huruf.isalpha() else "0-9"].append(baris)
        for g in GENRE:
            if g in (a.get("tags") or []):
                genre[g].append(baris)
        nomor = MUSIM.get((a.get("animeSeason") or {}).get("season"), (0, ""))[0]
        if tahun(a):
            musim[(tahun(a), nomor)].append(baris)

    indeks = ROOT / "indeks"
    shutil.rmtree(indeks, ignore_errors=True)
    for h, item in az.items():
        tulis_daftar(indeks / "a-z", h, f"Judul: {h.upper()}", item)
    for g in GENRE:
        tulis_daftar(indeks / "genre", slug(g), f"Genre: {g}", genre[g])
    nama_musim = {n: t for n, t in MUSIM.values()}
    nama_musim[0] = "Lainnya"
    for (t, n), item in musim.items():
        tulis_daftar(indeks / "musim", f"{t}-{nama_musim[n].lower()}", f"{nama_musim[n]} {t}", item)

    teks = ["# 📚 Indeks", "", "[🏠 Beranda](../README.md)", "",
            f"Data per {data.get('lastUpdate', '?')}. 📄 berarti halaman wikinya sudah ada.", "",
            "## A–Z", "", " · ".join(f"[{h.upper()}](a-z/{h}-1.md)" for h in sorted(az)), "",
            "## Genre", "", " · ".join(f"[{g}](genre/{slug(g)}-1.md)" for g in GENRE), "", "## Musim", ""]
    for t in sorted({t for t, _ in musim}, reverse=True):
        teks.append(f"- **{t}:** " + " · ".join(
            f"[{nama_musim[n]}](musim/{t}-{nama_musim[n].lower()}-1.md)" for n in range(5) if (t, n) in musim))
    (indeks / "README.md").write_text("\n".join(teks) + "\n", encoding="utf-8")
    print(f"{len(anime)} judul diindeks, {len(pilihan)} halaman anime")

if __name__ == "__main__":
    main()
