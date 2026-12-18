# Sample source notes

These notes are original educational summaries, not copied passages. Their
facts were checked against the U.S. National Archives transcript and history of
the public-domain Declaration of Independence, and NASA's Apollo 11 mission
overview. NASA's media guidance describes NASA content as
generally available for educational use, while warning that third-party
material may have separate rights. No images or third-party assets are included.

## Sources

- `declaration_independence.txt` summarizes:
  - National Archives, [The Declaration of Independence: A History](https://www.archives.gov/founding-docs/declaration-history)
  - National Archives, [Declaration of Independence: A Transcription](https://www.archives.gov/founding-docs/declaration-transcript)
- `apollo_11.txt` summarizes:
  - Sarah A. Loff, NASA, [Apollo 11 Mission Overview](https://www.nasa.gov/missions/apollo/apollo-11/apollo-11-mission-overview/), published April 17, 2015.
- `ancient_period.txt` provides:
  - Curated overview of the **Ancient Period** (`3000 BCE – 500 CE`): Ancient Egypt, Indus Valley Civilization, Ancient Greece, Roman Empire, and Maurya and Gupta Empires.
- `industrial_period.txt` provides:
  - Curated overview of the **Industrial Period** (`1760 CE – 1900 CE`): Industrial Revolution, steam engines, factories, and development of railways.
- `modern_historical_period.txt` provides:
  - Curated overview of the **Modern Historical Period** (`1900 CE – 2000 CE`): World Wars, Indian Independence (1947), space exploration, and the computer revolution.
- `future_period.txt` provides:
  - Curated overview of the **Future Period** (`2000 CE onwards / Speculative`): artificial intelligence, advanced robotics, future smart cities, space colonization, and imagined future civilizations.
- `india_2050.txt` provides:
  - Speculative overview of **India 2050**: AI-powered smart cities, autonomous transportation, advanced healthcare, renewable energy, and digital education.
- `india_2100.txt` provides:
  - Speculative overview of **India 2100**: advanced robotics, smart agriculture, space exploration, automated industries, and advanced education systems.
- `india_2200.txt` provides:
  - Speculative overview of **India 2200**: futuristic cities, advanced AI assistants, space settlements, new energy technologies, and human and machine collaboration.
- `tirumala_venkateswara_temple.txt` provides:
  - Curated overview of **Tirumala Venkateswara Temple**: ancient origins and medieval development, major Vijayanagara patronage, and famous pilgrimage destination.
- `ayodhya_kingdom.txt`, `mithila_kingdom.txt`, `chitrakoot_forest.txt`, `panchavati.txt`, `kishkindha_kingdom.txt`, `rameswaram_ram_setu.txt`, `lanka_kingdom.txt`, and `rama_pattabhishekam.txt` provide:
  - Curated Ramayana epic tradition overviews for **Ayodhya Kingdom**, **Mithila Kingdom**, **Chitrakoot Forest**, **Panchavati**, **Kishkindha Kingdom**, **Rameswaram and Ram Setu**, **Lanka Kingdom**, and **Rama Pattabhishekam**.
- `indian_freedom_struggle.txt` and `independence_1947.txt` provide:
  - Curated overviews of **Indian Freedom Struggle** (`1857–1947 CE`) and **Independence in 1947** (`1947–2000 CE`).
- NASA usage guidance: [Images and Media Usage Guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/)

All sources were checked on 2026-12-16. The source URLs are attribution only;
the loader reads checked-in files and never fetches URLs.

## File format and loading

Each `.txt` file starts with a `---`-delimited metadata block containing a
stable `id`, `title`, `citation`, optional `source_url`, and ISO `verified_at`
date. The remaining UTF-8 text uses a 600-word chunk target and 80-word
overlap where needed; shorter notes remain a single chunk. Run
`backend.load_corpus()` to load or refresh the catalogue and chunks:

```bash
python -c "import backend; print(backend.load_corpus())"
```

Repeated loads update each source and replace its chunks without creating
duplicates. The loader contains twenty documents and twenty-one ordered chunks.
Every chunk remains linked to its document, title, citation, and stable source
ID for grounded chat responses.

## Loading and retrieval behavior

- The loader uses only public or appropriately licensed educational material.
- The loader does not download, browse, or fetch the attribution URLs.
- Retrieval uses deterministic keyword scoring, with at most three positive-
  scoring chunks passed to the model.
- An unrelated question with no relevant chunk is refused without provider
  retrieval or model-memory fallback.
- Timeline context comes only from matching local dated notes and the single
  approved `get_timeline_context` function.
