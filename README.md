# Public links

Edit `links.json` to change card order, labels, destinations or icons.
Adjust the tokens in `theme.css` to change the appearance.

```sh
python -m pip install -r requirements.txt
python build.py
python -m http.server --directory dist 8000
```

Publish from the root of the public `j2h4u/j2h4u.github.io` repository.
Select **GitHub Actions** as the source in **Settings → Pages**, then run
**Build and deploy links**. Pushes to the default branch rebuild and publish.
The slide asset is generated at
[j2h4u.github.io/slide-qr.svg](https://j2h4u.github.io/slide-qr.svg).
