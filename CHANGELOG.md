# Changelog

All notable changes to Quartermaster, newest first.

## 1.19.0
- **Removed the automatic price lookup** (the parse.bot / AmmoSeek integration), including the Update prices window, the API key, searches-per-minute and tax settings, caliber matching and keywords, and the search log. Prices are now entered by hand. Case material, Blank and the price-updated date stay on products. Leftover price-lookup settings are deleted on startup and are not restored from old backups.
- **Purchase prompts.** After a check in is finished, any product whose check in is larger than the last 30 days of check outs is treated as a likely purchase. The kiosk asks for the cost per box (keypad in dollars and cents), or *Same price* to confirm the current one, or *Skip*.
- **Prices to confirm.** Flagged products wait on the Needs details page, with a count on its badge and on the dashboard card. Type the price, tap *Still right*, or *Dismiss*. Setting a price on the product clears the flag.
- Backups include the new flag; older backups restore without it.

## 1.18.3
- Documentation: the README's price-update section now covers shipping and tax, the Tax % setting, using every listing returned, the service limits, and has screenshots of the settings, product list and review screens. The update window's description and the review screen's note mention shipping and tax.

## 1.18.2
- The price review screen now lists, under each product, everything the search matched on: brand, name, grain, bullet type, case material, blank, the AmmoSeek caliber, and the caliber's must-include / must-exclude words.

## 1.18.1
- While prices are being checked, the window now states your actual searches-per-minute setting instead of "a few".
- A search that does not complete (failed, or refused with a rate limit) no longer counts as a search used, and no longer delays the next search.

## 1.18.0
- Price estimates now use the cost per round you would actually pay. Listings whose shipping is not free get $0.025 per round added (a "conditionally free" rating counts as not free), and then the tax rate is added on top of every listing's per-round cost.
- New *Tax %* field in Settings, next to the searches-per-minute box (0 to 30, default 0). It is saved with your other settings and included in backups.
- The half-to-double check against the current price compares the cost including shipping and tax, and the search log shows each listing's cost with shipping and tax.

## 1.17.0
- The service's allowance is now tracked from its response headers. Update prices shows how many requests it says are left today (in red if the run needs more than that), and the review screen repeats it. A run stops before sending a request when none are left today.
- A rate-limit wait of more than 5 minutes (or any daily cap) now stops the check with a clear message: which limit was reached, how long it will last, and roughly what time (UTC) to try again by hand. Waits of 5 minutes or less are still waited out and retried.

## 1.16.6
- Rate-limit replies are now read the way parse.bot documents them: the `limit_type` in the error body tells a daily cap (stop at once and report when it resets) from a burst limit (wait the `Retry-After` seconds, then retry). `retry_after` from the body is used when the header is missing.

## 1.16.5
- Fix: the service's `Retry-After` was missed because the header came in lower case, so the long daily-limit wait was ignored and retries were tried anyway (each retry also counts against the daily request cap). It is now read in any case.
- When the service says to wait longer than two minutes (for example the daily request cap), the price check stops at once and reports when the limit resets, instead of retrying.

## 1.16.4
- When the price service answers with an error (including a rate limit), the search log now records its full reply: the HTTP status, the response headers (such as Retry-After) and the first 500 characters of the body.

## 1.16.3
- The search log now shows each request as it is sent, and any rate-limit waits as they happen. Before, a search's lines appeared only after it finished, so a long wait looked like a freeze.
- Cancel now works during a rate-limit wait or the pause between searches instead of waiting for it to end.

## 1.16.2
- Fix: a caliber's *Must include* words replaced the product's brand in the search, so a caliber with keywords (for example 12ga Birdshot with "shot") searched every maker. The brand is now always sent, and the keywords are added to it.
- Searches still ask for 40 listings; if the service sends more, all of them are used.

## 1.16.1
- Rate limits are handled more patiently. When the price service says to slow down, a price update now waits 20, then 40, then 60 seconds (or as long as the service asks, up to two minutes) and retries before stopping. The wait is written to the search log.
- The pacing between searches now restarts after a search finishes, so a retry no longer leaves the next search firing right away.

## 1.16.0
- Update prices has a new choice, *Products not updated in 90+ days*, which covers products whose price was last set more than 90 days ago or never. Like *All products* and *All products in a caliber*, it can be limited to products with stock on hand.
- Those three choices now list the products that will be checked, with their current price per round and when it was last updated. Untick any you want left out, or use *Select all* / *Select none*. The number of searches updates as you tick, and products that can't be priced (surplus or unbranded ammo, or a caliber not matched to AmmoSeek yet) are listed greyed out with the reason.

## 1.15.9
- Security: error text from exceptions is no longer sent to the browser. CSV import reports a fixed message for a bad case material, and a price check that fails unexpectedly now shows a generic message and writes the details to the server log. This addresses the two CodeQL "Information exposure through an exception" alerts in the CSV import.

## 1.15.8
- The price date in the Products list is now shown as m/d/yy h:mm in 24-hour time and stays on one line. Comments added over recent versions were trimmed to what the code does.

## 1.15.7
- Update prices: blank products with no real brand (such as Surplus blanks) can now be priced. With no brand to match, they are priced from all new blank listings of the caliber and shown as medium confidence at best. Other mixed, surplus or unbranded products are still skipped, and the dialog now lists which products were skipped instead of just showing 0 searches.

## 1.15.6
- Update prices: typing a caliber or product to search for no longer loses focus after each character.

## 1.15.5
- Price checks now ignore bad listings: a listing that counts one round when the product is sold by the box is skipped, and so is any price under half or over double the product's current price per round. A product with no price yet falls back to dropping prices outside half to double the median when there are five or more listings.
- Shipping ratings like "cf 76" (conditionally free, score 7.6) are now read by their score instead of being rejected.

## 1.15.4
- The *Case material* dropdown now lists just Brass, Steel, Aluminum, Composite and Alloy, with a blank choice for none, and the extra hint text on it and on *Blank* is gone.

## 1.15.3
- *Case material* is now a dropdown with the choices AmmoSeek uses: (any), Brass, Steel, Aluminum, Composite and Alloy. Price searches send any chosen material to the service. The CSV `case_material` column accepts those names (any capitalization) or blank.

## 1.15.2
- **Case material and Blank.** Each product now has a *Case material* (optional) and a *Blank (no projectile)* checkbox (off by default). Both are in the product form, the products CSV (`case_material`, `blank` columns; older files without them still import) and backups (older backups still restore). Blank products show "blank" in their spec.
- **Better price searches.** Searches now ask the service itself for new condition only, purchase limits hidden, shipping rating above 4, blanks shown only for blank products, and the product's case material. If the service rejects the case-material option, the search is repeated without it. Every listing is still checked again here: shipping 5.0 or better (or free), no purchase limit, case material, blank or not, brand and grain.
- **Must include / Must exclude.** *Settings → Match calibers to AmmoSeek* has two optional keyword boxes per caliber. The words go into the search and each listing's description must contain every "must include" word and none of the "must exclude" words.
- **Search log.** A price check now keeps a log in memory: each search sent to the service, every listing it returned, why each listing was used or skipped, which match level was chosen and how the average was reached. *View the search log* on the price-check screens opens it. It is lost when the server restarts, and the API key is never in it.

## 1.15.1
- Price updates now request the first 40 listings (the most the service returns, cheapest first) and never fetch more pages. Only listings with a shipping rating of 5.0 or better (or free) and no purchase limit are used, and the price is the average per round of those matching listings instead of the median. Outlier trimming was removed.

## 1.15.0
- **Update prices.** The Products page has an *Update prices* button, and each product has a *Price* button. Choose one product, all products in a caliber, or all products (by default only those with stock on hand). Quartermaster looks up current in-stock listings on AmmoSeek through the parse.bot service, takes the median price per round of the listings that match each product by brand, grain, bullet type and name, and shows you the old and new prices, how many listings were found and how sure the match is. Nothing is saved until you tick prices and choose *Save*. Prices are only looked up when you ask; nothing runs on a schedule.
- A product's cost is now its current price per round (the box price is that times the rounds per box), and the Products list shows when it was last set. Mixed, surplus and unbranded ammo is skipped.
- **Setup:** Settings has a new *Ammo prices* section for your parse.bot API key and the searches per minute your plan allows, plus *Match calibers to AmmoSeek*, which pairs each of your calibers with AmmoSeek's caliber list. The key is left out of backups and kept when you restore one. Older backups still restore.

## 1.14.1
- The dashboard's *Products* box is replaced by *Magazines out*, the number of magazines currently checked out. Click it to see them on the Magazines page.

## 1.14.0
- **Caliber groups.** Calibers that are the same cartridge with different loads (9mm Luger subsonic and supersonic, for example) can now be joined in a group. The Calibers page has a *Group* box on each caliber and a *Manage groups* button to add, rename and delete groups. Ammo, labels, inventory and low-stock levels still treat each caliber separately.
- Magazines can be set to a group (*9mm Luger*) instead of one load. The Magazines page shows the group name, and the label CSV uses it. A magazine keeps the specific caliber it was entered with underneath, so taking a caliber out of its group shows it again.
- Older backups still restore, with no groups.

## 1.13.0
- **Material / color.** Magazines have a new *Material / color* field (Steel, Clear polymer, Black polymer and so on), separate from *Model*, so *Model* can hold only the model name. It suggests names already used and takes the spelling already in use, appears as a column on the Magazines page, and can be searched. Older backups still restore, with the field empty.
- **Firearm is now Platform.** The magazine field formerly called *Firearm* is now *Platform*, since a magazine can fit more than one firearm. This renames the filter, the list column, the form field and the *Firearm* column in the label CSV, which is now *Platform*. Label text is unchanged.

## 1.12.2
- **Clone a magazine.** Each row on the Magazines page has a *Clone* button that opens the new magazine form filled in with that magazine's details, ready to change and save as a new magazine with its own serial.

## 1.12.1
- The kiosk's *Ammo In* and *Ammo Out* buttons and screens are now *Check In* and *Check Out*, since they handle magazines too.

## 1.12.0
- **Check magazines out and in on the kiosk.** Scan a magazine's label on the Ammo Out or Ammo In screen, just like a box. Boxes and magazines can be mixed in one batch, and *Finish* applies both. Scanning a magazine that is already out (on Ammo Out) or already in (on Ammo In), or twice in the same batch, shows a warning and isn't counted. Scanning a magazine from the kiosk inventory screen shows its current status.
- **Status column.** The admin Magazines page shows whether each magazine is In or Out, and since when. Each magazine has a *History* button, and *All history* lists every check out and in.
- Clearing the history log keeps which magazines are out. Backups include the magazine history. Deleting a magazine also deletes its history.

## 1.11.1
- **Magazines reworked.** Each magazine is now its own record with its own short serial (M001, M002, …, growing a digit after M999) instead of a kind with a quantity. *+ New magazine* can add several at once. You can edit and delete any magazine, filter the list by firearm, and tick the ones to print labels for.
- The firearm and manufacturer boxes suggest names already used, and the same name typed with different capitals or spacing takes the spelling already in use.
- Magazine labels use one text style for both lines.
- Codes of an M and three or more digits are reserved for magazines: scanning one on the kiosk is refused, and it can't be added to a product or imported as ammo.

## 1.11.0
- **Magazines.** A new Magazines page in the admin site records each kind of magazine (firearm it fits, caliber, capacity, manufacturer, model, notes) with a quantity. Every magazine gets its own generated serial number, and *Serials & labels* adds or removes them and downloads small P-touch Editor labels (QR code of the serial, the firearm and the serial) or a CSV.
- Backups include magazines. A backup made before this version still restores, with no magazines.

## 1.10.2
- Products counted by the round (1 round per box) now show their cost as per round: the product form's cost box reads *Cost per round* and the Products list shows $0.45/round instead of /box.

## 1.10.1
- The CSV option on the Labels page is now just *CSV file*, since it works with any label printing program.

## 1.10.0
- **New Labels page.** Add the products to label, choose a product label or a pack label for each (with the total in the pack), set the copies, then choose how to print: a printer sheet (Code 128 or QR, any number of columns), a P-touch file, or a CSV. Codes are created, or reused, only when you print or download.
- P-touch files can be one file with a page for every label and copy, so the printer cuts between labels, or a zip with one file per different label. The CSV has a row for every copy.
- You can add blank labels (each copy gets its own new code) or an existing code to the list.
- The *Pack labels* list is gone, since packs are chosen directly in the list.

## 1.9.1
- The P-touch download buttons moved off the *Pack labels* heading to their own row above the print sheet, since they cover product labels too.
- P-touch Editor files: the QR code's character set is now Western (1252) instead of Japanese, the QR code uses the Medium Small cell size at 0.42" and sits on the tape without overhanging it, the label length is set to Auto, and the third line on pack labels now shows just the amount (for example "100 rounds").

## 1.9.0
- **P-touch Editor export.** The Labels page can download a ready-to-print Brother P-touch Editor file (.lbx) for each pack and product label, or all of them in one zip. Each has the QR code with the caliber and product beside it, plus the total on pack labels, laid out for 12 mm tape on a PT-E500. It can also download a CSV of every label to connect to your own P-touch Editor layout.

## 1.8.2
- The *Pack labels* list on the Labels page now shows the caliber, manufacturer, product, bullet weight, bullet type and rounds per box for each label, and is sorted by caliber and product.

## 1.8.1
- Pack labels now read "Total of 12 boxes" or "Total of 100 rounds", and the box on the Labels page is called *Total of*.
- Fixed the *Usage* chart breaking when a month that has not started yet was chosen. It now says so.
- Recent checkouts on the kiosk show the date for anything older than yesterday, so the same weekday a week apart can be told apart.
- A code that is already a pack label can no longer be added to a product as an ordinary barcode.

## 1.8.0
- **Pack labels.** On the admin *Labels* page, a new *Pack of* box makes a label for a fixed amount of one product, such as a case of boxes, a belt or a container of rounds. Scanning it on the kiosk adds that whole amount to the Ammo In or Out list, and the quantity can still be changed. Pack labels are listed on the Labels page, where you can print more copies or delete them. Backups made by older versions can still be restored.

## 1.7.3
- The *Usage* chart's vertical axis now always has gridlines on round numbers, and a new *Start axis at zero* box shows the true scale instead of zooming in on the range of your counts.

## 1.7.2
- The *Usage* chart is by caliber only. Choosing a caliber shows just that line, and no longer splits it into products.

## 1.7.1
- **Usage is now an on-hand chart.** The *Usage* page in the admin site is a line chart of rounds on hand, one line per caliber: every day for the month you pick, or month-end values for a whole year. It replaces the used / cost / checked-in tables from 1.7.0.

## 1.7.0
- **Usage report.** A new *Usage* page in the admin site shows ammo checked out by month or by year, one row per caliber (type a caliber to see its products). Switch between rounds used, estimated cost at current prices, rounds checked in and the count on hand at the end of each month. It also shows the average per month, to help plan reorders. Rebuild the container after updating: it now includes time zone data.

## 1.6.0
- **Recent checkouts.** The Ammo In screen has a new *Recent* button that lists what was checked out in the last 7 days. Tapping one adds it to the Ammo In list as if you had just scanned it, with the full quantity that was checked out, so you can put unused ammo back quickly or change the number to return only some of it.

## 1.5.0
- **Add ammo without scanning.** The Ammo In and Ammo Out screens have a new *Browse* button. Pick a caliber, a bullet weight and then a product to add it to the list, for ammo that has no barcode such as loose or bulk rounds. Ammo In lists every product; Ammo Out lists what is in stock. A product with no code is given a label code the first time it is added.

## 1.4.5
- Fixed *Pull and redeploy* in Portainer (and `docker compose pull`) failing with "pull access denied for quartermaster". Quartermaster is built on your server rather than downloaded, so the compose file now tells Docker to skip the download and build it instead.

## 1.4.4
- The README now has screenshots of the kiosk and the admin site.

## 1.4.3
- **Security update.** Pillow (the image library) is now version 13, which fixes all 17 open Dependabot alerts. Photos are also only opened if they are JPEG, PNG, WebP, GIF or BMP, so a TIFF, PDF or similar file can no longer reach the image decoders, whether it is uploaded or comes from an online listing. **Rebuild the container to get the new library:** `docker compose up -d --build`.

## 1.4.2
- Code comments tidied up. No change in behavior.

## 1.4.1
- The kiosk's Screen off button now locks the kiosk as well: waking the screen shows the PIN screen.

## 1.4.0
- **Screen off button.** The kiosk home screen has a 🌙 button that switches the screen off at once. A touch wakes it, and that first touch is swallowed so it never presses anything. It works with or without an idle timeout.
- The Pi helper (installed by `pi/install.sh`) now goes in for every setup, not just Pi camera modules, because it is what switches the display off for the button. It only touches the camera when you chose a Pi camera module. **Run `sudo bash install.sh` again on the Pi to get the button's screen-off part**; until then the button only blacks out the page.
- The helper's `/health` now also says `"screen": true` when screen control is working. Its new `/sleep` request is only accepted from the kiosk page.

## 1.3.1
- **Deleting a code that was only a test scan.** Codes with no product now have a *Delete* button on *Needs details* and on the Inventory list, even when they have history. The confirmation says how many history entries and boxes go with it, and a half-built kiosk batch that scanned the code is cleaned up too. A code that belongs to a product still can't be erased this way; unassign it first. Before this, *Remove* only showed for codes with no history at all, so a scanned test code could not be removed.

## 1.3.0
- **Camera upside down.** *Settings → Box photos* has a new "Turn the camera image upside down" option. It turns the kiosk's live camera view and the photo that gets saved, for any camera (Pi module or USB).
- **Autofocus check.** The Pi camera helper now says whether autofocus is on: `curl http://127.0.0.1:8581/health` shows `"autofocus": true` for a Camera Module 3, and the helper prints it when it starts. It also works out what camera is attached once at startup instead of on first use. Run `sudo bash install.sh` again to update the helper on the Pi.
- *docs/pi-kiosk.md* has a short Camera tips section.

## 1.2.5
- Inventory (All items view): the caliber filter is a type-to-search box like the one on Products. Clear it to see every caliber.

## 1.2.4
- Product form: the cost per round is worked out and shown under *Cost per box* as you type the cost or the rounds per box. It can't be edited, and it is left out for ammo counted by the round.
- Product form: *Indoor range safe* is now a tidy checkbox row with its explanation beside it, and the form's fields no longer stretch when a neighbour has a long hint.
- Products page: the caliber filter is a type-to-search box like the other caliber pickers. Clear it to see every caliber.

## 1.2.3
- Barcode lookup: the message shown when a lookup fails now comes from a fixed list instead of from the error itself, so nothing from an error can ever reach the screen. The wording is the same, except the lookup service's error code is no longer shown. This heads off a code scanning alert like the two cleared in 1.2.2.

## 1.2.2
- Product CSV import: problems with a row are now reported without going through exception handling, which clears two GitHub code scanning alerts ("Information exposure through an exception"). The messages shown for bad rows are unchanged, and no stack trace was ever sent.

## 1.2.1
- Pi camera: cameras with autofocus (Camera Module 3 and similar) now focus continuously on the box-photo screen, from close range out to far away. Fixed-focus cameras (Module 1 and 2) and USB webcams behave as before. To pick it up, run `sudo bash install.sh` again on the Pi. `QM_CAMERA_AUTOFOCUS=off` turns it off, or `continuous` forces it on.

## 1.2.0
- **Indoor range safe.** Every product has a new "Indoor range safe" checkbox, checked by default. Uncheck it for ammo indoor ranges do not allow. When an Ammo Out batch contains such ammo, the kiosk shows a warning naming it before the batch is recorded, with *Go back* and *Take it anyway*. Outdoor-only products show "Outdoor only" next to their details in the admin site and kiosk, and the products CSV has a new `indoor_safe` column (yes or no; a file without the column leaves the setting alone).
- **Kiosk sounds.** *Settings → Kiosk sounds* turns the kiosk's beeps on or off and sets their volume, with a Test sound button. The kiosk picks the change up when it returns to the home screen.
- Existing data upgrades itself: products you already have become indoor safe, and backups made by earlier versions still restore (their products come back indoor safe).

## 1.1.0
- Admin tables sort when you click a column header: once for ascending, again for descending, a third time for the original order. Numbers, dollar amounts, weights, dates and text each sort properly, empty cells always go last, and a Total row stays at the bottom. Your choice is kept while the page refreshes itself, and History keeps it as you load more. On a phone the column names appear as "Sort by" buttons above the cards. The Calibers list is not sortable because its order is the order used elsewhere.

## 1.0.1
- Admin tables (the dashboard's By caliber and every other list) no longer show a square outline poking out around their rounded corners.
- A label printed for a product whose bullet weight is N/A no longer says "N/A".

## 1.0.0
First stable release.
- Settings → Failed sign-in attempts: choose how many wrong PINs lock a device out (3 to 50, default 5) and how long the first lockout lasts (10 seconds to 24 hours, default 60 seconds). Each further wrong PIN still doubles the lockout, up to 1 hour or the first lockout's length, whichever is longer. The `QM_LOCKOUT_*` values in `.env` are now just the starting values.
- The favicon no longer carries the embedded content-credentials (provenance) record.

## 0.26.0
Security review.
- Every page now sends security headers: a strict Content-Security-Policy (scripts only from this server, no inline script, no framing), no MIME sniffing, no referrer to other sites, and HSTS when `QM_COOKIE_SECURE` is on. The admin page's one inline script moved to `layout.js` for this.
- Changes sent from another website are refused (Origin / Sec-Fetch-Site check), on top of the SameSite=Strict cookie.
- Changing the PIN now signs out every other browser.
- CSV exports can no longer run as spreadsheet formulas: text starting with = + - @ gets a leading apostrophe, and the product import removes it again, so exports still import cleanly.
- The product import stops reading an oversized upload instead of loading it first.
- Label images are sent sandboxed, so a hostile code cannot run script even if opened directly.
- Pi installer: the server address and user name are checked before they are written into the files it creates.

## 0.25.1
- Fix: N/A bullet weight now saves. The separate checkbox is gone; the bullet weight box itself accepts 0 or N/A and shows N/A, and says so under the field. The product CSV import also accepts 0.

## 0.25.0
- Bullet weight can now be **N/A** (type 0 or N/A in the bullet weight box; it is stored as 0 and always displayed as N/A) for things with no traditional bullet weight, such as shot, slugs or flares. Browse shows them under "N/A", the product CSV import/export uses "N/A", and N/A products are not flagged in *Needs details*.
- Products with **1 round per box** are treated as counted by the round. Everywhere they appear (inventory, Browse, history, dashboard, adjust and add-stock dialogs, kiosk scan and inventory screens) the count is shown in rounds instead of boxes, and the "boxes" totals no longer include them.

## 0.24.0
- Phone layout for the admin site. On a mobile browser (or when chosen from the menu) it shows a menu button instead of the side bar, one card per table row, larger buttons and full-screen dialogs. Every page and action is still there. "Use desktop layout" / "Use mobile layout" in the menu overrides the automatic choice in that browser.
- Dashboard: the Boxes box is gone. New *Out of stock* box lists calibers you keep but have none of (a caliber with a product or an alert level and nothing on hand); click it to open Inventory.
- Dashboard: the *Needs details* box now counts unidentified codes and products missing a cost, manufacturer, bullet type or bullet weight, and opens the new *Needs details* page (it replaces the Unidentified page). That page lists the unidentified codes with Identify, and each incomplete product with what it is missing and an Edit button.
- Inventory (Browse): calibers with nothing on hand are listed with an OUT tag, next to the LOW tag.
- Settings: *Clear history…* erases the history log but keeps what is on hand (each code's count becomes a single opening-balance entry). Needs CLEAR typed to confirm.

## 0.23.0
- Every price is now shown to the cent, including cost per round (it used to show tenths of a cent, like $0.285; that is now $0.29).
- Admin dashboard, By caliber: the bars at the end of each row are gone. Each caliber now shows the value of what you have in stock (boxes times cost per box), and a Total row at the bottom adds up boxes, rounds and value. Value only counts products with a cost entered; a note says how many in stock have none.
- Admin Inventory now opens as a drill-down like the kiosk: caliber, then bullet weight, then manufacturer, then the product, with value and cost per round at every level and breadcrumbs you can click to go back up. At the product level you get the photo, codes, Adjust and Identify as before. The previous table is still there under "All items", now with a Value column.

## 0.22.4
- Identify's online lookup now recognises the standard SAAMI/CIP caliber names as well as the common ones (.32 Auto/.32 ACP, .30-30 Winchester, .460 S&W Magnum, .50 Action Express, 9x18 Makarov, 7.62x25 Tokarev, .45-70 Government, 7.5x55 Swiss), so renamed calibers keep getting guessed.

## 0.22.3
- Admin: Add stock now picks the product with the same type-ahead search as Labels (type part of the caliber, manufacturer or product, then pick). The barcode choice appears once a product with several codes is chosen. Identify code's "Existing product" choice uses the same search.

## 0.22.2
- Kiosk: the per-item box quantity can now be up to 99,999 (it was capped at 999). The keypad accepts five digits. The admin Add stock and Adjust limits were raised to match.

## 0.22.1
- Labels: the number of labels now starts at 1 and the sheet starts with 2 columns.

## 0.22.0
- Cost per round: you still enter the cost per box, and the Products and Inventory pages now show the cost per round for each product (cost per box divided by rounds per box).
- Summary views show the low-to-high cost per round of everything in stock in that group: the admin Dashboard "By caliber" table, the admin Inventory footer (respecting the caliber filter and search), and the kiosk Inventory screens at caliber, bullet-weight and product level. Products with no cost entered, and products with no stock, are left out.

## 0.21.0
- Labels: build one print sheet from many different labels. Each "Add to sheet" adds that product's labels (or new unassigned codes, or an existing code) to the sheet, and the sheet keeps filling until you clear it, even if you visit other pages and come back.
- Labels: choose 1 to 6 columns for the sheet, and remove any single label with the × on it before printing. Clear sheet starts over. The label style (bar or QR) applies to the whole sheet.

## 0.20.0
- Labels: the product box is now a type-ahead search (same as Caliber and Manufacturer). Leave it empty to make labels for codes you will identify later.
- Labels: a product keeps one label code. Choosing a product that already has a QM label reprints that same code instead of making a new one; a product with no label yet gets one new code. The number is now how many labels to print. With no product chosen, each label still gets its own new code.

## 0.19.0
- "Brand" is now called "Manufacturer" everywhere you see it: the product form, the product search box and the CSV columns. CSV files now use a `manufacturer` column in place of `brand`, both in exports and in imports.

## 0.18.0
- Admin product form: Brand now suggests brands you have used before as you type (most-used first). New brands can still be typed freely.
- A brand typed in a different case ("federal") is saved with the spelling already in use ("Federal"), including on CSV import, so the same brand never ends up spelled two ways.
- The Caliber list no longer pops open by itself when the product form opens; it opens when you click, type or press an arrow key.

## 0.17.0
- Admin product form (including Identify): Caliber is now a type-ahead box. Typing filters the list ("45" finds .45 ACP, "5.56" finds .223 Rem / 5.56 NATO); pick with the mouse, or the arrow keys and Enter.
- Cost per box is labelled as US dollars and tidied to $0.00 when you leave the box. Typing the $ or commas is optional. In CSV files costs are written as 18.50 and may be read with or without the $.
- Alert when below: the form now says that leaving it blank means no alert.

## 0.16.0
- Low-stock alerts: set an "Alert below (rounds)" level on a caliber (Calibers page) or a product (product form). Items under their level show on the admin dashboard and Inventory page, and on the kiosk (a LOW tag on Inventory, and a count on the home screen). A caliber with a level stays listed on the kiosk even when it has run out.
- Products: Export CSV and Import CSV. Import shows what will be added, updated or left alone before doing it, creates missing calibers, and refuses the whole file if any row has a problem. Importing a barcode that was scanned but never described identifies it.
- Backups made before this version cannot be restored (they lack the new alert-levels table).

## 0.15.0
- Kiosk: on the Inventory screen, scanning a box jumps straight to that item (caliber, weight, then the item highlighted) and shows how many are in stock. Boxes with none in stock or not in the system get a short message.

## 0.14.0
- Removed code kept only for older versions: the still-photo camera mode and `/snapshot.jpg`, the installer's handling of settings saved by earlier installers, and restoring backups that lack newer tables (such a backup is now rejected as incompatible). Re-run the installer on the Pi to update the camera helper.

## 0.13.0
- Kiosk: the Pi camera module now shows a live preview on the box-photo screen (USB webcams already did). The helper built into `pi/install.sh` streams frames from `rpicam-vid` only while the photo screen is open; the photo is the frame on screen. Re-run the installer on the Pi to update the helper.
- Kiosk: the Skip / Take photo / Retake / Use photo buttons are now at the top of the photo screen.

## 0.12.0
- Admin: when you identify a code, the online listing's photo is saved as the box photo if the code has none and the image looks like a real product photo (not tiny, oddly shaped or blank). A photo you took or uploaded is never replaced.

## 0.11.0
- Admin: Identify code now asks UPCitemdb (free, no key) what the barcode is and offers to pre-fill the new-product form (title, brand, caliber, rounds per box, weight, bullet type). Nothing is saved until you press Save. Answers are cached; only the barcode number is sent. Turn off with `QM_UPC_LOOKUP=false`.

## 0.10.0
- Admin: Inventory → "+ Add stock" adds boxes of a product (with a note) from the admin site, recorded as ammo in.

## 0.9.3
- Removed unused playwright from requirements-dev.txt.

## 0.9.2
- Removed DEVELOPMENT.md.

## 0.9.1
- Documentation rewritten for end users (hardware, server, Pi installer).

## 0.9.0
- Kiosk: with `?blank=N` (set by the installer to match the screen-blank period) the page goes black just before the screen blanks and swallows the first touch or scan that wakes it.
- Admin reset now returns to a fresh install: no safety copy, and the PIN, logins and lockouts are erased too, so the next visit sets a new PIN.

## 0.8.0
- Fixed stale UI after an update: static files now use content-hash ETags (modification time + size could collide), and open pages compare their build id to the server's (`/api/health`) and reload themselves when it changes.
- Kiosk: `?rotate=180`. Installer: rotation is now only the page-level `?rotate=` (0/90/180/270); the OS-level `wlr-randr` option is gone.
- Installer: screen blank timeout is a menu (never, 15 min, 1 hour, 4 hours) using swayidle + wlr-randr; replaces the on/off console-blank option.

## 0.7.1
- `pi/install.sh` is now the only file the Pi needs: the camera helper is built in (`--print-helper` shows it). Removed the separate helper, service and udev-rule files.

## 0.7.0
- Admin: Settings → Reset all data (needs the PIN and the word RESET; saves a copy first; keeps the PIN).
- `pi/install.sh`: interactive Pi kiosk installer (server, user, orientation, camera, cursor fix, screen blanking, autostart), with `--uninstall`, `--dry-run` and `--yes`.

## 0.6.0
- Kiosk and docs wording: "Check In/Out" is now "Ammo In/Out".
- Added LICENSE: PolyForm Noncommercial 1.0.0 (derivative works allowed, no commercial use).

## 0.5.4
- Cleanup: removed the cursor-theme and cursor-debug scripts; the udev rule (`pi/99-kiosk-ignore-pointers.rules`) is the one cursor fix.
  The Pi 4's HDMI CEC pseudo-pointers made cage draw a cursor; libinput now ignores them.

## 0.5.0
- Favicon (SVG, ICO and touch icon) on the kiosk, admin and landing pages.

## 0.4.0
- Version number shown on the kiosk home screen and in the admin footer.

## 0.3.0
- Kiosk: mouse pointer always hidden.
- Kiosk: portrait layout; rotate in the OS or load `/kiosk/?rotate=90|270`.

## 0.2.0
- Container listens on port 8580.
- Admin: backup download and restore.
- Box photos: taken on the kiosk for new barcodes (webcam or Pi camera helper); view, replace and remove in admin.

## 0.1.0
- Initial release: kiosk check in/out with queued review, inventory drill-down, admin site, PIN with idle lock and per-IP lockout.
