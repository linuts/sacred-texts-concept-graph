# Sacred Texts Concept Graph

An interactive 3D concept graph and cross-tradition analysis of the world's sacred literature. It maps **42 religious traditions** across **7 families** and **227 books**, built from **189,052 passages**, and links books and passages by what they actually say: shared themes, shared figures and ideas under different names, and semantic similarity.

**Live interactive explorer:** [Sacred Texts Concept Graph](https://cursor.com/canvas/store-4295c616-d2d2-4ee2-85e1-41c8bd832448/f90357e9-1411-428b-bf4c-410cf8b0319d)

## What's in the model

| | |
|---|---|
| Traditions | 42, grouped into 7 families: Abrahamic, Dharmic, East Asian, Iranian, Ancient & Indigenous, Esoteric, Gnostic & Mystery, and Strange & Fringe |
| Books | 227 |
| Passages | 189,052 |
| Weighted themes (concepts) | 89, grouped into 24 broader themes |
| Cross-tradition aliases | 68 alias groups covering 2,234 names and phrases (for example Jesus / Isa / Yeshua, or moksha / liberation) |
| Semantic vectors | 200 dimensions (TF-IDF + truncated SVD / latent semantic analysis) |
| Parallel & diverging passages | 10,362 organically discovered passage pairs (9,997 parallel accounts with differing details, 345 contrasting stances, 20 shared motifs) |
| Graph | 450 nodes and 13,239 edges |

Links are **statistical**. They are computed from language, themes, and shared concepts, so some connections are subtle echoes that are not obvious at first glance. They are not theological commentary and not claims of direct historical borrowing.

### How it works, briefly

1. **Collect and parse.** Public-domain and openly licensed English translations are downloaded and split into passages (verse, paragraph, or utterance), each tagged with tradition, family, collection, book, chapter, and verse.
2. **Normalize.** Archaic English is normalized and lightly stemmed, and formulaic boilerplate (repeated greetings, chains of transmission, and similar stock phrasing) is detected from corpus statistics and down-weighted.
3. **Tag concepts and aliases.** 89 weighted concept patterns tag each passage. The alias table maps different names for the same figure, divine role, realm, idea, or practice onto one canonical token, so traditions that use different names still meet.
4. **Semantic geometry.** Passages are vectorized with TF-IDF and projected into 200 dimensions. Each passage vector is blended with its neighbours in the same book for context.
5. **Book bridges.** Books are compared by distinctive concept profiles, book-level TF-IDF, and the semantic vectors, producing scored book-to-book bridges.
6. **Organic parallel and diverging detection.** Without any hand-picked story or event lists, candidate passage pairs come from nearest neighbours in the context-aware semantic space. Generic detectors then label them as parallel accounts with differing details, contrasting stances, or shared motifs. This is the 100% organic detection behind the golden links in the explorer.
7. **Layout and export.** A 3D similarity layout (classical MDS with stress refinement) places books so that distance reflects dissimilarity, and the graph is exported to SQLite, GraphML, and JSON.
8. **Explore.** The interactive 3D explorer lets you filter traditions, pick themes, search, adjust connection strength against the score distribution, arrange books by similarity, tradition, family, top theme, or connectivity, and read the passages behind each bridge.

## Repository layout

~~~
.
├── README.md
├── LICENSE                     MIT License
├── requirements.txt            Python dependencies (numpy, scipy, scikit-learn)
├── pipeline/                   Pipeline scripts (paths resolve relative to the repository root)
│   ├── fetch.py, fetch3.py, fetch4.py, fetch5.py, fetch_urantia.py   download source texts into raw/
│   ├── parse1.py … parse5.py   parse raw sources into passage lists in work/
│   ├── prep.py                 clean, tag concepts, match aliases, score quality
│   ├── concepts.py             the 89 weighted concept patterns
│   ├── aliaslib.py             alias matcher
│   ├── booklib.py              book-level helpers
│   ├── semantic.py             TF-IDF + 200-dim SVD vectors
│   ├── organic_prep.py         boilerplate and corpus statistics
│   ├── organic.py              generic parallel / diverging pair detectors
│   ├── build.py                book bridges, passage pairs, SQLite DB, passages.csv
│   ├── discover.py             corpus-wide organic pair discovery
│   ├── layout.py               3D layout and GraphML / JSON export
│   ├── context.py              packs the data used by the explorer page
│   ├── validate.py             offline validation suite
│   └── verify.py               checks DB and CSV counts
├── data/
│   ├── aliases.json            68 alias groups, 2,234 names and phrases (hand-editable)
│   ├── sacred_graph.graphml    full graph (450 nodes, 13,239 edges) for Gephi, Cytoscape, NetworkX, …
│   └── sacred_graph.json       the same graph as JSON
└── ui/
    └── SacredTextsConceptGraph.canvas.tsx   source of the interactive 3D explorer page
~~~

## Full datasets (Release v1.0.0)

Two large generated files are not stored in git. They are attached to the [v1.0.0 release](https://github.com/linuts/sacred-texts-concept-graph/releases/tag/v1.0.0):

- [sacred_graph.db](https://github.com/linuts/sacred-texts-concept-graph/releases/download/v1.0.0/sacred_graph.db) (208 MB): full SQLite database with FTS5 full-text search over all passages, plus books, concepts, aliases, similarities, bridge passage pairs, organic pairs, nodes, and edges.
- [passages.csv](https://github.com/linuts/sacred-texts-concept-graph/releases/download/v1.0.0/passages.csv) (85 MB): all 189,052 passages with tradition, family, collection, book, chapter, verse, text, source, and quality score.

~~~bash
gh release download v1.0.0 --repo linuts/sacred-texts-concept-graph
# or
curl -LO https://github.com/linuts/sacred-texts-concept-graph/releases/download/v1.0.0/sacred_graph.db
curl -LO https://github.com/linuts/sacred-texts-concept-graph/releases/download/v1.0.0/passages.csv
~~~

## Rebuild from scratch

~~~bash
git clone https://github.com/linuts/sacred-texts-concept-graph.git
cd sacred-texts-concept-graph
python3 -m venv venv && . venv/bin/activate
pip install -r requirements.txt
mkdir -p raw work
~~~

Then run the stages in order from the repository root:

~~~bash
# 1. Download sources into raw/
python pipeline/fetch.py
python pipeline/fetch3.py
python pipeline/fetch4.py
python pipeline/fetch5.py
python pipeline/fetch_urantia.py

# 2. Parse into passage lists in work/
python pipeline/parse1.py
python pipeline/parse2.py
python pipeline/parse3.py
python pipeline/parse4.py
python pipeline/parse5.py

# 3. Prepare, vectorize, and compute organic corpus statistics
python pipeline/prep.py
python pipeline/semantic.py
python pipeline/organic_prep.py

# 4. Build the database, discover organic pairs, lay out, and pack page data
python pipeline/build.py
python pipeline/discover.py
python pipeline/layout.py
python pipeline/context.py

# 5. Check the results
python pipeline/validate.py
python pipeline/verify.py
~~~

Outputs: passages.csv and sacred_graph.db in the repository root, data/sacred_graph.graphml and data/sacred_graph.json, and work/page_data.json for the explorer. Source sites change over time, so a fresh download may differ slightly from the published dataset.

## Sources

Passages come from public-domain and openly licensed English translations, including the King James Bible (1769), the Pickthall Qur'an, Sahih al-Bukhari and Sahih Muslim, the Mishnah (Sefaria), the Bhagavad Gita, texts from the Internet Sacred Text Archive (sacred-texts.com), Project Gutenberg, and the Urantia Book. Each passage records its source in passages.csv and in the database.

## License

The code and pipeline in this repository are released under the [MIT License](LICENSE), Copyright (c) 2026 Alexander B. Libby. The included religious texts are public-domain translations (the Mishnah text from Sefaria is distributed under CC BY); their underlying rights remain with their respective sources.
