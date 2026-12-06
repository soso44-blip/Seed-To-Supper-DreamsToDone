# Seed to Supper, GitHub Pages bundles

Two independent folders. Each one is complete on its own, so you can publish one, the other, or both.

| Folder | What it is | Who opens it |
|---|---|---|
| `app-d5d141d8/` | **The real product.** The same file your buyers pay for, hosted so it installs to a home screen. The folder name is deliberately hard to guess, because this one is not free. | Buyers only. Put the link in the delivery guide, never in the public listing. |
| `demo/` | Optional. The same product filled with an example season, plus a small bar linking to your shop. | Anyone, from the free demo link in your Etsy listing. |

Both work offline after the first visit, install to a home screen, and keep all data on the visitor's own device.

## Publish it

1. Make a new public repository, for example `DreamsToDone-Seed-to-Supper`.
2. Upload the contents of this folder, so the repository has `app-d5d141d8/`, `demo/` and the `.nojekyll` file at its top level.
3. In the repository, open **Settings**, then **Pages**. Under **Source** choose **Deploy from a branch**, pick `main` and the `/ (root)` folder, then save.
4. Wait a minute or two. Your links are then:
   - the product your buyers use: `https://YOURNAME.github.io/DreamsToDone-Seed-to-Supper/app-d5d141d8/`
   - the free demo: `https://YOURNAME.github.io/DreamsToDone-Seed-to-Supper/demo/`

Replace `YOURNAME` with your GitHub username. Every path inside the files is relative, so the project subfolder in that URL is handled correctly.

## What goes where

- The **download** a buyer gets on Etsy stays the single HTML file. That is the product.
- The **hosted link above** goes in the guide you deliver with it, under something like "to use it like an app on your phone". It is the only way an iPhone can add it to the home screen, because a file saved on the phone cannot do that.
- Keep that link out of the listing, out of Pinterest and off social media. It is not protected, it is just not advertised.

## Put the demo in your listing

Add one line near the top of the Etsy description, and the same line on the first or second listing image:

> Try the free demo before you buy: YOUR DEMO LINK

That line is the whole point of the demo build. A buyer cannot preview an interactive app on Etsy, and that hesitation is what the demo removes.

## When you change the product

1. Rebuild the two HTML files.
2. Run `python3 build_pwa.py` again. It rewrites both folders and **bumps the service worker cache name automatically**, using the build date and time.
3. Upload the changed files to the repository.

The cache name must change on every deploy. If it does not, returning visitors keep the old version forever. The build script handles this, so always rebuild rather than editing the files in the repository by hand.

## What is in each folder

| File | Why it is there |
|---|---|
| `index.html` | The whole product, one file |
| `manifest.webmanifest` | Name, icons and colours used when it is added to a home screen |
| `sw.js` | The service worker that makes it work with no signal |
| `icons/` | 192, 512, maskable 512, Apple touch and favicon |
| `.nojekyll` | Stops GitHub Pages from reprocessing the files |

## About publishing the paid product

Being honest about this, because it is your decision and not mine:

- A GitHub Pages site is public. Anyone who has the address can use the product without paying, and the repository itself is public too, so the code can be read by anyone who finds it. There is no way to lock a browser tool that runs entirely on the visitor's own device.
- The unguessable folder name means nobody stumbles on it. Nothing more than that.
- You already accept this with your other hosted products, and your own note on it is right: the moat is reviews, updates and trust, not the code.
- If you would rather not host the paid product at all, delete that folder and publish only `demo/`. Buyers still get the full product as the file they download. They just lose the clean add to home screen route on iPhone.
- If you want it properly private, GitHub Pages can serve from a private repository on a paid plan.

## Good to know

- The service worker tries the network first for the page itself, so a new deploy is picked up on the next visit, and falls back to the saved copy when there is no signal.
- The demo bar only exists in `demo/`. The `app-d5d141d8/` folder has no mention of a demo.
- Data is saved per address. Someone who uses the demo and then buys will start fresh in `app-d5d141d8/`, which is what you want. If they ask, the backup file from Settings moves their garden across.
- The hosted version and the file you sell are the same product. Buyers who prefer a file they keep can still use the download.
