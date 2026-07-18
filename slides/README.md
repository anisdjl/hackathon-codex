# OneShot — Demo Deck

This is a single self-contained HTML slide deck (5 slides, arrow-key/click navigation).

## Deploy to GitHub Pages (2 minutes)

**Option A — via github.com (no terminal needed)**
1. Go to https://github.com/new and create a new repository (e.g. `oneshot-deck`). Public repo, no need to add a README/gitignore.
2. On the new repo page, click **"uploading an existing file"**.
3. Drag in `index.html` from this folder, then commit.
4. Go to **Settings → Pages** (left sidebar).
5. Under **Build and deployment → Source**, choose **Deploy from a branch**.
6. Branch: `main`, folder: `/ (root)` → **Save**.
7. Wait ~1 minute, then your deck is live at:
   `https://<your-username>.github.io/oneshot-deck/`

**Option B — via terminal**
```bash
cd path/to/this/folder
git init
git add index.html
git commit -m "Add demo deck"
git branch -M main
git remote add origin https://github.com/<your-username>/oneshot-deck.git
git push -u origin main
```
Then enable Pages the same way as steps 4–6 above.

## Notes
- The tweet screenshot is embedded as base64 directly in `index.html`, so there's nothing else to upload — just this one file.
- Navigate with the on-screen arrows/dots, or the keyboard (← → / space), or swipe on mobile.
