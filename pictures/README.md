# Word Trail pictures

One folder per chapter, numbered 01 to 18. Chapters 1 to 3 unlock at the first landmark, 4 to 6 at the second, and so on.

## File names

Inside each chapter folder:

- `cover.png` (or .jpg): the picture used on the booklet cover and on the printed story page. One per chapter.
- `spot-1`, `spot-2`, `spot-3` (.png or .jpg): small pictures for the three text pages of each chapter in the booklet. The app trims them to white and uses them.
- Anything else in the folder (for example `meg-lost.png`) is kept for reference and is ignored.

## Where to put new files

Drop anything you are not sure about into `_drop-new-files-here`. Say which chapter it is for and I will file it and rename it.

`_archive` holds pictures that are not in use, such as the darker ink-style set.

## Style

Soft watercolor with a fine pencil line, pale luminous fog, warm earth tones, realistic children. Benny: dark messy hair, mustard sweater, olive-brown pants. Scout: shaggy brown terrier, thin red collar. Meg: brown hair, red knit cap with pom-pom, red wool coat, gray tights, dark rubber boots, small brown paper bag of chips.

## Putting the pictures into the app

Run `python3 tools/build_pictures.py` from this folder's parent. It resizes each `cover` file to 1000 pixels wide and writes it into `index.html`. It only changes chapters that have a cover file.
