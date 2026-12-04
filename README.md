# PIXEL ART

**English** · [Português](README.pt-BR.md)

**Turn any image into a grid pattern and build it one color at a time.**

For fuse beads (Hama, Perler, Artkal), cross-stitch, crochet and knitting colorwork, diamond painting, brick mosaics and pixel art. It works on computers and phones, installs as an app, works offline, and speaks English and Portuguese.

👉 **Open the app:** https://dantasv554-sys.github.io/pixel-art/

📥 **No internet, nothing to install:** download `PIXEL_ART.html` from the [latest release](https://github.com/dantasv554-sys/pixel-art/releases/latest) and open it with a double click.

![From an image to the chart, then built color by color, ending with the congratulations card](screenshots/demo.gif)

---

## What it does

**1. Choose** · Open an image, take a photo or try one of the examples. It can be:
- a pixel drawing (sprite);
- a screenshot of a grid chart, even a small or blurry one;
- a photo of a chart taken at an angle (the app straightens it from its 4 corners and fixes the lighting);
- any regular picture, which the app turns into squares.

**2. Adjust** · Pick the size, the number of colors and how vivid they are. Compare with the original image, check the squares the app was unsure about and fix them with the pencil. Every option has a **?** that explains what it is for and how to use it.

**3. Build** · One color at a time, in the order that makes sense to you:
- **step by step, run by run**: shows one continuous run at a time, numbered, with the total on the label;
- **automatic** order, **by amount**, **by shade** (gradient) or **by position** (inside out);
- **common** color names ("Aqua") or **technical** ones (`#3C7D4B`);
- a ruler and click counting, mirror view (for building from the back) and keep-the-screen-on for phones;
- a celebration card at the end, with ironing tips for fuse beads.

**And also:**
- 🧵 **Speaks your material's language**: the first time, the app asks what you are making and adapts its words and sizes (mini or midi beads, cross-stitch fabric count, diamonds, 1×1 bricks).
- 💾 **My projects**: progress is saved on the device automatically; close it and pick up where you left off.
- 📦 **Project file**: saves the whole project (image, colors, names, step) to a `.pixelart.json` file, as a backup or to continue on another device.
- 🖼️ **Save as image**: a printable chart with grid, numbers and legend, or a small image with 1 pixel per square.
- 📝 **Chart as text**: row by row ("Row 3: 2 empty, 5 Red, 1 Black"), for building by reading, printing without wasting ink, or using a screen reader.
- ⌨️ **Keyboard and screen readers**: everything works with the keyboard, including moving across the chart square by square (the arrow keys say the row, column and color).
- ↩️ **Back button**: the browser's Back (and the phone's back gesture) goes from Build to Adjust and from Adjust to Choose; with a dialog open, it closes the dialog.
- 🌐 **English and Portuguese**: the app follows your browser's language, and the button at the top switches it instantly without losing your place.
- 📴 **Offline**: after the first visit, it opens and works without internet.
- 🔒 **Private**: everything runs on your device. No image is ever uploaded.

| Choose | Build | Phone |
|---|---|---|
| ![Choose screen](screenshots/en-1-choose.png) | ![Build screen: step by step, run by run](screenshots/en-3-build.png) | ![On a phone](screenshots/en-4-phone.png) |

## Install it on your phone or computer

Open the app's address in your browser:
- **Android (Chrome)**: tap **⬇ Install** at the top of the app, or menu ⋮ → *Install app* / *Add to Home screen*.
- **iPhone (Safari)**: Share button → *Add to Home Screen*.
- **Computer (Chrome/Edge)**: the install icon in the address bar, or the **⬇ Install** button.

## Browsers

| Browser | Works from |
|---|---|
| Chrome / Edge (desktop and Android) | version 111 |
| Firefox | version 113 |
| Safari (Mac, iPhone and iPad) | version 16.2 (iOS 16.2) |

Older versions may open the app, but some parts (colors, dialogs, reading large images) may not work properly.

---

## Publish your own copy on GitHub Pages (free)

The recommended way: GitHub runs the tests on every push and **only publishes if they all pass**.

1. Create a public GitHub repository (for example, `pixel-art`).
2. In **Add file → Upload files**, drag **everything in this folder**, including the `tests` and `.github` folders (`index.html` must be at the root of the repository, not inside another folder), and commit.
   - The `.github` folder starts with a dot and is sometimes hidden on your computer. If it doesn't upload: **Add file → Create new file**, type the name `.github/workflows/testar-e-publicar.yml`, paste that file's content and commit.
3. Go to **Settings → Pages**. Under *Build and deployment → Source*, choose **GitHub Actions**.
4. Open the **Actions** tab. Every push shows a "Testar e publicar" (test and publish) run:
   - ✅ green: the tests passed and the app was published;
   - ❌ red: a test failed and the app was **not** updated (the address keeps the previous version). Click it to see which test failed and why.
5. A few minutes later the app is live at `https://YOUR-USER.github.io/REPOSITORY-NAME/`. Update the link at the top of both READMEs.

### Updating later

1. Replace the files that changed (usually `index.html`, sometimes the `tests` folder).
2. GitHub tests and publishes by itself if everything is fine. Only the app's files go live (page, offline helper, manifest, icons and the preview image): tests, automation and the READMEs stay in the repository. While publishing, it also "stamps" the app (see `.github/carimbar.py`):
   - the page's **security policy**, with the fingerprints of the published code and styles: the browser only accepts those two, so nothing injected by a malicious file (neither code nor styles) can run;
   - the **link preview** with your site's address and the `screenshots/previa.png` image (it's what shows up when you paste the link on Reddit or WhatsApp);
   - the **offline helper's version**, so people who installed the app get the update.

   Since this happens at publishing time, you can edit `index.html` freely: the stamp is redone on every push.

The automation's building blocks are pinned to exact versions, and **Dependabot** opens an update request when a new version of them, or of the Playwright used by the tests, comes out: check that the tests passed and accept it.

The **Actions** tab also shows the same tests running on **Firefox** and **Safari (WebKit)**. For now they only warn: if one of them fails, the app is published anyway, but it's worth opening it to see what happened in that browser. When they pass, the run shows a reminder. After they pass comfortably on a few pushes, make them mandatory: **Settings → Secrets and variables → Actions → Variables → New repository variable**, name `OUTROS_NAVEGADORES_OBRIGATORIOS`, value `sim`. From then on, a failure there also blocks publishing (and the reminder goes away).

### The simple way (without the test gate)

In **Settings → Pages**, choose *Deploy from a branch*, branch **main**, folder **/ (root)**. Everything you push is published, without testing first.
In this mode nobody stamps the app: it works normally, but without the security policy and without the image in the link preview. The app page still updates by itself (it always fetches the newest one when online), and changed icons and manifest arrive within a day.

### Which copy has the security policy

The security policy (only the app's own code and styles run) is added by the stamp, so it depends on which copy of the app you open:

| Copy | Has the policy? |
|---|---|
| The site published by Actions | Yes, stamped on every publish. |
| The double-click `PIXEL_ART.html` (on the *Releases* page) | Yes, stamped when it was built. |
| This repository's `index.html`, opened directly | No, on purpose: it's the file you edit (the fingerprint has to be computed on what goes live). |

In all three, text that comes from outside (project name, color name, imported file) goes through the same escaping before becoming HTML; the policy is a second layer. In the stamped copies the policy also turns on *Trusted Types*: the browser itself refuses any HTML written as plain text, except through the app's single policy, which only the escaping helper uses. To build a stamped double-click copy from the repository: `python .github/carimbar.py . --site my-copy` and open `my-copy/index.html`.

### Why the double-click file is not the same as `index.html`

Both come from the same source, but the double-click `PIXEL_ART.html` leaves out, on purpose, what only works on a website: the *Install* button, the offline helper (`sw.js`) and the links to the manifest and icons. Opened from a file, those parts would do nothing or show errors. Everything else (reading images, building, saving projects, both languages) is identical.

### To do

- **Make Firefox and Safari mandatory**: once they pass comfortably on a few pushes, create the variable described above.
- **Chart with a real screen reader**: the chart can be navigated with the keyboard (`role="application"` and an announcement for each square). An alternative would be a virtual grid (`role="grid"` with `aria-activedescendant` and the position in `aria-rowindex`/`aria-colindex`), but screen reader support for that is uneven. It's only worth switching after testing both approaches with NVDA (Windows) and VoiceOver (iPhone and Mac).

---

## Files

| File | What it's for |
|---|---|
| `index.html` | The whole app (screen, styles and code in a single file). The texts are written in Portuguese in the code; the English translation lives in the `EN` dictionary at the start of the script. |
| `manifest.json` | The app's "identity": name, colors and icons, so it can be installed. |
| `sw.js` | The offline helper: keeps the app on the device so it opens without internet. It only touches what belongs to it (the `github.io` address is shared with your other sites) and only stores the page when it arrives intact. |
| `icons/` | App icons in several sizes. |
| `screenshots/` | Images for both READMEs (`en-` = in English, `demo.gif` = demo) and `previa.png`, the link preview image. |
| `.nojekyll` | Tells GitHub Pages to serve the files as they are. |
| `tests/` | Tests: reading test images and the app's flows (project files, finishing, limits, English...). See `tests/README.md` (in Portuguese). |
| `.github/` | GitHub automation: runs the tests on every push and only publishes if they pass. `carimbar.py` builds the site with only the app's files and adds the security policy, link preview and offline helper version. `dependabot.yml` reports new versions. |

The code comments, file names and test names are in Portuguese, the author's language.
