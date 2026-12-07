# TODO

Working task list for **forbidden-knowledge**. Read this at the start of a work session and keep it current as work completes - check items off with a date, add follow-ups as they surface. Stale TODOs are worse than none.

---

## Search (2026-12-06)
- [ ] 2027-01-13 Judge with the line below: are the 24 static hub pages (749 cards, shipped 2026-12-06; were noindex JS redirects) indexed? URL Inspection on /vedic/, /egypt/, /history/; 0 of 24 = Google rejects the site, not the format.
- [ ] 2027-01-13 Judge: Google dropped the site. Search Console impressions went from 1,297 (11-01..12) to 0 (11-22..12-04), and URL Inspection says the homepage is "Crawled - currently not indexed" (crawled 11-18). Same judge date as the z2h prune. Still 0? Prune thin pages the way z2h did.

## Prototype (2026-11-01)
- [x] 2026-12-06 Five hubs (Occult Revival 15, Tibet/Japan/Angkor 13, Persia & Islam 11, Andes 10, Spirits & Sacred Plants 11) + Lost Worlds "Out-of-place artifacts" (9) + 6 timeline steps; 69 claims fact-checked against fetched sources (40 fixed), 5 PD images.
- [x] 2026-12-06 Prophets & Oracles hub (14 cards: Delphi, Sibylline Books, Nostradamus x5, Malachy, Shipton, Baba Vanga, Cayce, Dixon) + Conspiracies "Government secrets: real and not" (13: MKUltra, Northwoods, Tuskegee, Area 51, moon hoax, Tartaria, Tunguska...) + 4 timeline steps; 27 claims fact-checked (11 fixed), 4 PD images.
- [x] 2026-12-06 Vedas & Epics hub (Ancient menu): 13 text cards + 8 modern-claim cards (Brahmashira, Oppenheimer's Gita line, Kakudmi, the 4.32-billion-year kalpa, the 1960 'ten thousand suns' collage...), date strip, 3 PD images, OG image, 6 timeline steps (Rigveda, Ramayana, Mahabharata, Aryabhata, zero, Trinity + Gita); 20 claims checked against Ganguli/Bhagavata (11 fixed before publish).
- [x] 2026-12-01 Animated night-sky background on every page (stars + constellations, floating esoteric glyphs, accent nebulae, shooting stars; follows accent/theme, reduced-motion static, 30 fps, self-degrades), like gitGood/Semantix
- [x] 2026-11-02 Who Copied Whom chart (Faiths & Texts): 8 texts, 18 nodes, 16 links (solid = documented, dashed = parallel/claimed) with click-through detail; app strip now uses each product's social image (site/img/app-*.jpg). Left: republish the claude.ai artifact (140 images)
- [x] 2026-11-10 fact-check: 437 cards checked, 92 fixes + 28 calls applied (docs/FACT-CHECK-2026-11.md), live on forbidden.noblerworks.com 2026-11-10
- [x] 2026-11-30 Fact-check the 37 cards in the East, Africa and Banned hubs ✅ 2026-12-02 10 fixes, 0 decisions (docs/FACT-CHECK-2026-11.md "Follow-up, 2026-12-02"); other gaps stay in BACKLOG.md "Content gaps audit"
- [ ] Pat, when free: look again at the 7 ★ close calls in docs/FACT-CHECK-2026-11.md (Budge, Enheduanna, White Sands, Roswell, Bogomils, Paracelsus link, Syriac lore)
- [x] 2026-11-30 Next chart idea (agreed): claimed age vs dated age bars for Giza, Sphinx, Göbekli Tepe, Puma Punku, Baalbek, Gunung Padang, Nazca, Malta + unified 24-site World Mysteries Map in Lost Worlds
- [x] 2026-11-30 Major content, org & fun pass: 3 new hubs (India & China, Africa & Pacific, Banned Books & Undeciphered Artifacts; 37 new cards + 3 timeline steps), nav regrouped (Unexplained menu, Play in primary bar, Surprise button), Home redesigned (Explorer's Passport, Play Today strip, Rabbit Hole trails, filterable section tabs, all 8 missing tile covers added, 13 books / 23,000-yr fixes, /read/ link), Play arcade hub (Forbidden Knowledge Daily 5, Real or Myth Pro + 10-card sprint, Older or Younger, Guess the Text, Artifact or Hoax), plus Egypt Cartouche, Phoenician Name Writer, and Dante Circle Sorter; 39 OG images rebuilt.
- [x] 2026-11-02 UFOs & UAP tab (20 cases from ufoexplorer.xyz data, each linking its case file) + "More from Nobler Works" app strip on home + footer line. Left: republish the claude.ai artifact (now 132 images)
- [x] 2026-11-02 Olmec + Maya tabs (Ancient menu; 11 + 13 cards, Long Count converter moved to Maya, 5 timeline steps, 6 CC0/PD images, OG images). Left: republish the claude.ai artifact (index.html + data + img, now 130 images)
- [x] 2026-11-02 nav regrouped + Mysteries retired, deployed to gh-pages. Left: republish the claude.ai artifact (`site/index.html` + data + img)
- [x] 2026-11-02 on the noblerworks.com /projects Open Source list (deployed); deploy-pages.sh now runs the IndexNow + Search Console notifier
- [x] 2026-11-03 IndexNow first submission got 403 SiteVerificationNotCompleted (new key, normal): re-run `node scripts/seo/notify-search-engines.mjs --all`; Search Console sitemap already re-submitted 2026-11-02 ✅ 2026-11-08: re-run: 1191 URLs accepted (HTTP 200), sitemap re-submitted.
- [x] 2026-11-01 v2 published: Ladder, Myths, Theories, Map, Beyond the Canon tabs
- [x] 2026-11-01 v3 published: History tab (papal timeline, legends) + Enoch/Thomas/Mary readers and Enoch-Bible parallels
- [x] 2026-11-01 v4 published: People, Translations, Numbers tabs; fulfilment quotes; mood by book; Thomas/Mary now match against the WEB
- [x] 2026-11-01 history scrubbed (pat@ removed, force-pushed); repo public; LIVE https://versegraph.noblerworks.com (gh-pages, Route 53 CNAME, HTTPS enforced)
- [x] 2026-11-10 forbidden.noblerworks.com/sitemap.xml is in Search Console (`sc-domain:noblerworks.com` sitemaps API: submitted 2026-11-08 16:02Z, 1,191 URLs, not pending).
- [x] 2026-11-01 v5/v6: Mysteries tab, scroll Timeline, daily quiz, book heatmap, verse links, hell words, 666/616, Kings vs Chronicles, Dead Sea Scrolls (site + artifact)
- [x] 2026-11-01 v8: Religions, Philosophy, Lost Worlds, Conspiracies tabs; Tim Hogan claims; timeline to 9500 BC with world steps; whole-world coastline
- [x] 2026-11-01 Secret Traditions tab (alchemy, metalworking, Hermetica, Gnostics, Templars, Rosicrucians, Masons, Illuminati: lineage chart, 56 cards, metals grid, 18 PD images) + 7 timeline steps
- [x] 2026-11-02 Ancient Egypt + Phoenicians tabs; Book of the Dead (Budge 1901, Wikisource raw pages) as the Library's 12th book with 7 Bible parallels; 3 timeline steps
- [x] 2026-11-02 Six more tabs (Mesopotamia, Mystery Cults, Kabbalah, Americas, Celts & Norse, Ancient Aliens) under a new Ancient menu; 4 timeline steps; 9 PD images
- [x] 2026-11-02 White Sands footprints (timeline step, Americas card, USGS photo), sites older than Göbekli Tepe (Lost Worlds), Roswell recast as contested; timeline now starts 21,000 BC
- [x] 2026-11-02 67 more PD/CC0 images: every tab now illustrated, 46 of 56 timeline steps
- [x] 2026-11-02 Dante tab (afterlife map, 13 cards, Doré/Botticelli/Blake gallery, timeline step) + Divine Comedy (Longfellow) as the Library's 13th text, 7 Bible parallels
- [x] 2026-11-02 Social previews: 32 OG images (site/og), og:/twitter: tags on every page, /<section>/ share links; card "copy link" hands those out
- [x] 2026-11-02 Meta Sharing Debugger shows the /dante/ card correctly (fb:app_id warning is ignorable)
- [x] 2026-11-02 Pat: same check in LinkedIn Post Inspector (linkedin.com/post-inspector) and an X draft ✅ 2026-11-14 dropped: `/dante/` serves og:title, og:image and twitter:card=summary_large_image; og/dante.jpg 200 image/jpeg; LinkedIn and X read the same tags
- [x] 2026-11-02 Popes as a scroll timeline with era context + Wikipedia summaries; verdict filter moved above its cards (sticky)
- [x] 2026-11-01 UX pass: home page (tiles, Real-or-myth game, live stats), sticky nav with More/Scripture menus, site-wide search (/ or Ctrl+K, verses too), verdict filters + jump chips, shareable card links, prev/next, back-to-top
- [x] 2026-11-02 Moved to forbidden.noblerworks.com (repo name unchanged)
- [x] 2026-11-02 Old versegraph.noblerworks.com CNAME deleted (no redirect; site was unannounced)
- [ ] Ideas: Verse Ladder as its own shareable page, word/topic drift by book, OT-quoted-in-NT view

## Public API ideas (2026-11-01) - from github.com/public-apis/public-apis; check license + commercial terms before use
- [ ] Sefaria API (open Jewish texts, free) for the religions section.
