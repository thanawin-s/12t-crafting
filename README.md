# 12 Tails Crafting

A recipe browser for 12 Tails Online. It covers 440 items from the crafting tables on the Thai 12 Tails Online Wiki.

Open the site: https://YOUR_USERNAME.github.io/YOUR_REPO/

## Using the site

- Choose Equipment or Materials, then a character tab. The tier buttons (I, A II … IX) jump to that tier.
- Click an item to open its page. It shows the recipe, the total materials you need with crafted materials broken down into what they're made from, and a crafting tree.
- Click any material to see where it's made and which recipes use it. A dotted underline means you can craft it.
- The search box looks through every item, material and recipe book.
- Totals assume each craft makes one item.

## Rebuilding the data

The site is static: `index.html`, `crafting.js` and the icons in `images/`. Python 3 is all you need to rebuild the data.

1. Save the wiki page (https://12tailsonline.fandom.com/th/wiki/Razan) from your browser as `page.html` in this folder.
2. Run `python3 extract.py`. It reads the crafting tables and writes `crafting.json`, `crafting.js` and `images.json`, then prints a warning for anything odd in the wiki tables.
3. Run `python3 download_images.py`. It downloads any icons not already in `images/`.

`extract.py` also fixes some mistakes in the wiki. `NAME_FIXES` corrects misspelled names, and `NAME_FROM_PICTURE` lists materials whose wiki name doesn't match their picture, where the picture is used.

## Credits

Recipe data and item names come from the [12 Tails Online Wiki](https://12tailsonline.fandom.com/th/wiki/Razan) on Fandom, licensed under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). The data in this repository is shared under the same license.

Item images belong to the game's owners. This is a fan project with no connection to the game's publisher or to Fandom.
