# Noor Kids

A free Islamic learning app for children aged 3–12: daily duas, morning, evening and after-salah adhkar, Al-Fatihah and the whole of Juz Amma (78–114), Alif Ba, the 99 Names of Allah (English and Malayalam), little lessons on Islamic manners, quiz games, stars and badges. It works offline once opened.

## What's in this folder

| File or folder | What it is |
|---|---|
| `index.html` | The whole app |
| `audio/` | 62 trimmed recordings used by the app (whole app is under 10 MB) |
| `sw.js` | Saves the app and audio on the phone so it works offline |
| `manifest.webmanifest`, `icons/` | Name, icon and the WhatsApp link preview picture |
| `TEST_REPORT.md` | Results of the automated tests (160 checks, plus upgrade and device checks) |
| `tests/test_noor.py` | The automated test suite |
| `tests/quran-uthmani.txt` | The Tanzil Quran text the tests compare every ayah against |

## Put it on GitHub Pages

1. On github.com, create a new repository, for example `noor-kids`, and make it **Public**.
2. Click **Add file → Upload files**. Drag in everything from this folder, including the `audio`, `icons` and `tests` folders. Click **Commit changes**.
3. Open **Settings → Pages**. Under *Branch*, choose `main` and `/ (root)`, then **Save**.
4. After 1–2 minutes your link appears there, like `https://YOUR-NAME.github.io/noor-kids/`.
5. Open the link on a phone once with internet, then add it to the home screen:
   - **iPhone (Safari):** Share button → Add to Home Screen.
   - **Android (Chrome):** ⋮ menu → Install app / Add to Home screen.

   After that it opens and plays audio with no internet.

## Updating later

1. Upload the changed files, for example a new `index.html` or new files in `audio/`.
2. Open `sw.js`, change `noor-kids-v1` to `noor-kids-v2` (then v3 and so on), and add any new audio file names to the list. Commit.
3. Phones pick up the new version the next time the app is opened with internet.

## Credits

- **Dua audio:** Hisn al-Muslim recordings from hisnmuslim.com, and other Hisn al-Muslim audio recordings.
- **Hisn al-Muslim** by Shaykh Sa‘id bin ‘Ali bin Wahf al-Qahtani.
- **Quran text:** Tanzil Project, Uthmani text version 1.1, used without changes (https://tanzil.net). Licence: Creative Commons Attribution 3.0.
- **Quran recitation:** Sa‘ad Al-Ghamdi (Al-Fatihah, Juz Amma and the three Quls) and Mishary Rashid Alafasy (2:201, 2:255, 17:24, 20:114, via VerseByVerseQuran.com).
- **Text sources:** each dua, lesson and hadith shows its source (Quran, Bukhari, Muslim, Abu Dawud, Tirmidhi, Nasa’i).

## Before sharing publicly

- Ask the owners of the recordings for written permission to use their audio in the app.
- Have a qualified teacher check the Arabic text, harakat, hadith references and the Malayalam meanings of the 99 Names.

## Running the tests (for developers)

```
pip install playwright && playwright install chromium
python3 -m http.server 8765        # run in this folder
python3 tests/test_noor.py http://localhost:8765/ TEST_REPORT.md
```
