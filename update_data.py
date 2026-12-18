#!/usr/bin/env python3
"""Refresh data.json and collab.json from OpenAlex.

Needs a free OpenAlex API key in the environment variable OPENALEX_API_KEY.
Settings live in config.json. Google Scholar numbers come from metrics.json
(Scholar has no API, so edit that file by hand about once a month).
"""
import json, os, re, sys, time, datetime, urllib.parse, urllib.request

BASE = "https://api.openalex.org"
KEY = os.environ.get("OPENALEX_API_KEY", "")
ME = "M Yamabhai"


def get(path, **params):
    if KEY:
        params["api_key"] = KEY
    url = BASE + path + ("?" + urllib.parse.urlencode(params, safe=":|,*") if params else "")
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "mylab-profile"}), timeout=60) as r:
                return json.load(r)
        except Exception as e:  # retry on rate limits / network blips
            if attempt == 3:
                raise
            time.sleep(2 * (attempt + 1))


def short(name):
    parts = name.replace(".", " ").split()
    if len(parts) < 2:
        return name
    return "".join(p[0] for p in parts[:-1] if p[0].isalpha()) + " " + parts[-1]


def norm(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())


def find_author(cfg):
    if cfg.get("openalex_author_id"):
        return get("/authors/" + cfg["openalex_author_id"])
    if cfg.get("orcid"):
        return get("/authors/https://orcid.org/" + cfg["orcid"])
    res = get("/authors", search=cfg.get("name_search", ""), **{"per-page": 10})["results"]
    print("No ID in config.json. Candidates (put the right id in openalex_author_id):")
    for a in res:
        inst = (a.get("last_known_institutions") or [{}])[0].get("display_name", "")
        print(" ", a["id"].split("/")[-1], a["display_name"], a["works_count"], "works,", inst)
    hint = cfg.get("institution_hint", "").lower()
    for a in res:
        inst = " ".join(i.get("display_name", "") for i in (a.get("last_known_institutions") or [])).lower()
        if hint and hint in inst:
            print("Using best match:", a["display_name"])
            return a
    sys.exit("Set openalex_author_id or orcid in config.json and run again.")


def all_works(aid):
    out, cursor = [], "*"
    while cursor:
        d = get("/works", filter="authorships.author.id:" + aid, **{"per-page": 200, "cursor": cursor,
                "select": "id,title,publication_year,primary_location,authorships,cited_by_count,doi"})
        out += d["results"]
        cursor = d["meta"].get("next_cursor")
        if not d["results"]:
            break
    return out


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    rd = lambda f, dflt=None: json.load(open(os.path.join(here, f))) if os.path.exists(os.path.join(here, f)) else dflt
    cfg, scholar, metrics = rd("config.json", {}), rd("scholar_pubs.json", []), rd("metrics.json", {})
    author = find_author(cfg)
    aid = author["id"].split("/")[-1]
    works = all_works(aid)
    exclude = {norm(t) for t in cfg.get("exclude_titles", [])}

    pubs, by_title = [], {}
    for p in scholar:                      # Scholar list first: it has the Scholar citation counts
        by_title[norm(p["t"])] = p
        pubs.append(dict(p))
    index = {norm(p["t"]): p for p in pubs}

    collab_c, collab_i, inst_ids = {}, {}, {}
    for w in works:
        t = w.get("title") or ""
        if not t or norm(t) in exclude:
            continue
        auths = []
        for a in w.get("authorships", []):
            me = (a.get("author", {}).get("id") or "").endswith(aid)
            auths.append(ME if me else short(a["author"]["display_name"]))
            if not me:
                for c in set(a.get("countries") or []):
                    collab_c[c] = collab_c.get(c, 0) + 1
                for i in a.get("institutions") or []:
                    if i.get("id"):
                        k = i["id"].split("/")[-1]
                        inst_ids[k] = (i.get("display_name", ""), i.get("country_code"))
                        collab_i[k] = collab_i.get(k, 0) + 1
        src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name", "")
        rec = index.get(norm(t))
        if rec:                            # known paper: keep Scholar count, take full author list
            rec["a"] = auths or rec.get("a")
            if not rec.get("y"):
                rec["y"] = w.get("publication_year")
        else:                              # new paper not in the Scholar export
            rec = {"t": t, "y": w.get("publication_year"), "j": src, "a": auths,
                   "c": w.get("cited_by_count", 0)}
            index[norm(t)] = rec
            pubs.append(rec)

    # institution coordinates (50 ids per call)
    insts, ids = [], list(collab_i)
    for n in range(0, len(ids), 50):
        chunk = ids[n:n + 50]
        d = get("/institutions", filter="openalex:" + "|".join(chunk), **{"per-page": 50, "select": "id,display_name,country_code,geo"})
        for r in d["results"]:
            k = r["id"].split("/")[-1]
            insts.append({"name": r["display_name"], "country": r.get("country_code"), "lat": (r.get("geo") or {}).get("latitude"),
                          "lng": (r.get("geo") or {}).get("longitude"), "count": collab_i.get(k, 0)})
    insts.sort(key=lambda x: -x["count"])
    today = datetime.date.today().isoformat()
    stats = author.get("summary_stats") or {}
    m = {k: metrics.get(k) for k in ("citations", "h", "i10", "c21", "h21", "i21")}
    m["updated"] = today + " (Scholar numbers as of " + str(metrics.get("asOf", "?")) + ")"
    m["oa"] = {"citations": author.get("cited_by_count"), "h": stats.get("h_index"), "works": author.get("works_count")}
    json.dump({"updated": today, "metrics": m, "publications": pubs}, open(os.path.join(here, "data.json"), "w"), ensure_ascii=False, indent=1)
    json.dump({"updated": today, "countries": sorted([{"code": c, "count": n} for c, n in collab_c.items()], key=lambda x: -x["count"]),
               "institutions": insts}, open(os.path.join(here, "collab.json"), "w"), ensure_ascii=False, indent=1)
    print("Wrote", len(pubs), "outputs,", len(collab_c), "countries,", len(insts), "institutions.")


if __name__ == "__main__":
    main()
