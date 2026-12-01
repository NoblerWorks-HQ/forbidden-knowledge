# Content gaps - 2026-11-30

Audit of the live site source (`site/index.html` after commit 02b7102, `site/data/library.json`, `scripts/build_site.py`).
Structural claims were checked against the code; topic gaps are editorial suggestions, and every new card still needs
the usual source check before it ships (CLAUDE.md: cards are factual claims).

## Structure and consistency (checked in code)

1. **Duplicate topics across hubs.** The 2026-11-30 hubs repeat cards already in `LOST_*`: Voynich (2610 / 4231),
   Piri Reis (2586 / 4236), Antikythera (2574 / 4238), Gunung Padang (2557 / 4219), Derinkuyu (2560 / 4220), plus
   Library of Alexandria, Baghdad Battery, Vimanas, Mohenjo-daro. Either give each copy a distinct angle and an `also:`
   link, or keep one card and link to it.
2. **Gunung Padang figures disagree.** `LOST_CIV` says "27,000-year-old pyramid" with verdict "Paper retracted";
   `AGE_CMP` uses 27000; `AFRICA_CARDS` says "25,000-year-old" and "Retracted (2024)". Pick one figure (the 2023 paper
   dated the oldest layer to c. 25,000-14,000 BC, i.e. ~27,000 years ago) and use it everywhere.
3. **Misfiled cards in Africa & Pacific.** Derinkuyu (Turkey) and Malta's temples are in `AFRICA_CARDS` (4211-4223);
   Gunung Padang (Indonesia) is arguably Pacific. Move them, or rename the hub.
4. **`also:` links only in the newest hubs.** 37 occurrences in the whole file, all in `EAST_CARDS`, `AFRICA_CARDS`
   and `BANNED_CARDS`; the other ~365 cards have none.
5. **Myth cards are not in site search or Surprise Me.** `myths` is missing from `SEARCHABLE` (1382), probably on
   purpose: `initMyths` (2050) also computes Bible-wide stats and needs `D`. Fix = index `MYTHS` cards on their own,
   not add `myths` to the warm-up list.
6. **Section pages are not indexable.** `build_site.py:116` writes `noindex` on every `/<section>/` page (they are JS
   redirect stubs to `/#section`). Only the 1,189 `/read/` chapters are indexable. Making the ~400 cards findable
   means pre-rendering card HTML into those pages (and updating the hard 1,191-URL sitemap check at line 191).
7. **Uneven visuals/tools.** No images on philosophy, Masons, Rosicrucians, Hogan cards; few on Africa (1/11),
   East (2/12), UFO (2/20). No interactive tool on africa, banned, americas, aliens, ufo (ideas: quipu number
   reader for americas, undeciphered-script matcher for banned).
8. **37 new cards not fact-checked.** `docs/FACT-CHECK-2026-11.md` (11-10) predates the East, Africa and Banned hubs.

## Topic gaps (editorial; verify before adding)

- **Andes / South America**: Inca masonry and Sacsayhuamán, Caral, quipu, El Dorado (Muisca raft vs. golden city),
  Amazon LiDAR cities and terra preta.
- **Bronze Age Aegean**: Minoan Crete and Thera (Atlantis source theory), Troy, Bronze Age Collapse / Sea Peoples,
  Herculaneum scrolls (Vesuvius Challenge) for banned.
- **Asia**: Dunhuang Library Cave (beside Qumran and Nag Hammadi), Angkor LiDAR, Shambhala / Shangri-La.
- **Africa / Oceania**: Aboriginal deep time and Songlines, Lalibela, Benin Bronzes, Polynesian wayfinding.
- **19th-century occult revival** (missing link between the Illuminati and modern lore): Theosophy / Blavatsky,
  Golden Dawn, Crowley, Spiritualism and the Fox sisters.
- **High-search fringe**: Tartaria / mud flood, Hollow Earth, flat-earth myth about medieval scholars, Bermuda
  Triangle, MKUltra (a "Real, declassified" contrast), Oak Island as its own card.
- **Library texts** (13 now, mostly Near Eastern): Popol Vuh, Corpus Hermeticum, Enuma Elish, Prose Edda,
  I Ching or Analects. Check each translation is public domain.
- **Timeline stops**: Thera (~1600 BC), Bronze Age Collapse (~1200 BC), Dunhuang cave sealed (~AD 1000), Angkor
  (~1150), Great Zimbabwe / Timbuktu (1300s), Index of Banned Books (1559), Roswell (1947).
