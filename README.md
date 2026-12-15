# Snow Menorahs of Finland

A one-page gallery of Hanukkah menorahs built from snow and ice in Finland, grouped by year.

## Structure

- `index.html` — the page (no build step).
- `resources/<year>/` — web-size photos and videos, one folder per year, named by capture time.
- `resources/<year>/thumbs/` — grid thumbnails and video posters.
- `resources/manifest.js` — generated list of photos. Do not edit by hand.
- `scripts/build_manifest.py` — rebuilds the manifest.

## Add photos

```sh
# sort new photos into year folders by their EXIF capture date, then rebuild
python3 scripts/build_manifest.py --sort ~/Downloads/*.jpg

# or copy photos into resources/<year>/ yourself, then
python3 scripts/build_manifest.py
```

## Add a video

```sh
ffmpeg -i IN.MOV -an -c:v libx264 -crf 23 -pix_fmt yuv420p -movflags +faststart resources/<year>/<YYYY-MM-DD_HHMMSS>.mp4
ffmpeg -ss 2 -i IN.MOV -frames:v 1 -vf scale=800:-2 resources/<year>/thumbs/<YYYY-MM-DD_HHMMSS>.jpg
python3 scripts/build_manifest.py
```

## View

Open `index.html` in a browser, or run `python3 -m http.server` and go to http://localhost:8000.
