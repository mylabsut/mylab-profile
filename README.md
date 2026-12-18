# MYLab@SUT profile page: auto-updating setup

What is in this folder

| File | What it does |
|---|---|
| `index.html` | The profile page. It reads `data.json` and `collab.json` by itself. |
| `data.json` | Publications, counts and metrics. Rewritten by the update script. |
| `collab.json` | Collaboration map data (countries and institutions). Rewritten by the script. Empty until the first run. |
| `metrics.json` | Google Scholar numbers. **You edit this by hand** (Scholar has no API). |
| `config.json` | Which OpenAlex author to follow (ORCID or OpenAlex ID). |
| `scholar_pubs.json` | Your Scholar export. The script keeps these entries and their Scholar citation counts. |
| `update_data.py` | Fetches OpenAlex and rewrites the two data files. |
| `.github/workflows/update.yml` | Runs the script every Monday (and on demand). |

## Part A. Put it online (GitHub Pages, free), about 15 minutes
1. Create a free account at github.com and a new **public** repository, e.g. `mylab-profile`.
2. Click **Add file → Upload files** and drag in everything from this folder, including the hidden `.github` folder. If the web upload skips `.github`, create it with **Add file → Create new file** and type `.github/workflows/update.yml`, then paste the file's content.
3. Go to **Settings → Pages**. Under **Build and deployment**, choose **Deploy from a branch**, branch `main`, folder `/ (root)`, then Save.
4. After a minute the page is live at `https://YOUR-NAME.github.io/mylab-profile/`.

## Part B. Turn on the automatic update
1. Make a free account at openalex.org, then copy your key from **Settings → API key**.
2. In the GitHub repo: **Settings → Secrets and variables → Actions → New repository secret**. Name: `OPENALEX_API_KEY`. Value: the key.
3. Edit `config.json` on GitHub (pencil icon). Put her ORCID in `orcid` if she has one, for example `"0000-0000-0000-0000"`. Or run the workflow once with it empty: the log lists candidate authors, and you copy the right `A…` id into `openalex_author_id`.
4. Go to the **Actions** tab, open **Update profile data**, click **Run workflow**. When it finishes, `data.json` and `collab.json` are updated and the Map tab fills in.
5. From then on it refreshes every Monday. Change the day in the `cron` line of `update.yml` if you like.

Check the first result. OpenAlex sometimes attaches another person's paper to an author. If you see a wrong paper, add its exact title to `exclude_titles` in `config.json`.

## Part C. Monthly Scholar numbers (manual, 1 minute)
Open her Google Scholar profile, then edit `metrics.json` on GitHub: `citations`, `h`, `i10` (the "All" column), `c21`, `h21`, `i21` (the "Since 2021" column) and `asOf`. The page updates on the next run, or immediately after you also click **Run workflow**.

## Part D. Show it in Google Sites
1. Open the page in Google Sites and click **Edit**.
2. **Insert → Embed → By URL**, paste your GitHub Pages address, **Next**, then **Insert**.
3. Resize the block to full width and about 1000 px high, then **Publish**.

If the By-URL block stays blank, use the older route: open `index.html` in a text editor, copy everything, and use **Insert → Embed → Embed code**. In that route the page cannot read `data.json`, so the numbers stay as they were when you pasted. Prefer By URL if you want automatic updates.

## Later: your own address
- Ask SUT IT whether they can point a subdomain (for example `profile.mylab.sut.ac.th`) at the GitHub Pages site. Then add it under **Settings → Pages → Custom domain**.
- Or buy a `.com`/`.org` name and do the same.

## Notes
- The Map tab loads the Leaflet library and OpenStreetMap tiles from the internet. If tiles are blocked, the country bars still show.
- Do not paste the API key into any file. Keep it only in the GitHub secret.
