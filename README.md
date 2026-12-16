# Snow Menorahs of Finland

A one-page gallery of Hanukkah menorahs built from snow and ice in Finland, grouped by year.

## Structure

- `index.html` — the page (no build step).
- `resources/<year>/` — web-size photos and videos, one folder per year, named by capture time.
- `resources/<year>/thumbs/` — grid thumbnails and video posters.
- `resources/manifest.js` — generated list of photos. Do not edit by hand.
- `scripts/build_manifest.py` — rebuilds the manifest.
- `resources/rautavaara/` — photos of the village and nature, shown dim behind the page. They come from Wikimedia Commons; authors and licenses are listed in `BACKDROPS` in `index.html` and in the page footer.
- `scripts/make_map.py` — draws the Finland → Israel map into `index.html` (between `<!-- MAP:START -->` and `<!-- MAP:END -->`) from Natural Earth 1:50m country outlines.

## Languages

The page has English and Hebrew (right to left). The switch is in the top bar; `?lang=he` or `?lang=en` in the URL also works. All text lives in the `I18N` object in `index.html`.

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
