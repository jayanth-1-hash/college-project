# Location recognition audit

Date: 2026-12-16

The main cause of incorrect exact-location results is that the application promotes ambiguous retrieval results and place-existence checks into verified photo identifications. Reference-data collisions compound this problem. Replacing the language model alone would leave these failure paths intact.

Paths below are relative to `ai travel ehancer/Travel_Recommendation_System/`. Application code was not changed.

## Scope and verification limits

Reviewed the upload-to-results path, CLIP indexing and retrieval, Gemini calls, web verification, geolocation, reference-image ingestion, catalog construction, recommendation and map assembly, configuration, tests, and supporting application/data modules. Inspected the stored NPZ indexes, JSON catalog, reference JPEG hashes, and the active default SQLite database in read-only mode. Parsed all 19 Python source files successfully.

Executed isolated functions extracted from the actual source using Python AST, with stubbed external services. These establish control-flow defects without contacting external APIs. Inspected stored vectors using the bundled NumPy runtime. No Gemini requests, model downloads, or dependency installations were performed.

The full pytest suite could not run: the available Python 3.12 installation has no pytest or NumPy; the bundled Python has NumPy but lacks pytest, Flask, SQLAlchemy, ONNX Runtime, tokenizers, OpenCV, and dotenv. Consequently this is not an end-to-end accuracy measurement or a claim about the running server's environment. Provider model availability was not checked.

## Highest-priority findings

### 1. Critical: local matches bypass the confidence verifier

Evidence: `modules/ai_recognition.py:1651`, `:1658`, `:1669`, `:1762`; `modules/train_india_model.py:688`, `:699`, `:711`.

Any accepted local hit takes a fast path. If online geocoding is missing, the code copies catalog coordinates into the verification result and sets `verified=True`. Regardless of whether online verification otherwise succeeded, this path returns `VERIFIED`, `HIGH`, and a confidence floor of 0.85. It does not call `_calibrate_stage6_status` or visually recheck the photo with Gemini; its Gemini brief request is text-only.

Reproduction: a stubbed `semantic_verified` hit with similarity 0.31 and failed online verification produced `VERIFIED / HIGH / 0.85` from the actual research function with only external helpers stubbed.

Impact: text similarity, a broad GPS neighborhood, or a hint can become an apparently certain exact location.

Fix: route all match modes through one evidence gate. Keep local-index membership, visual similarity, geographic consistency, and online identity verification as separate facts. Require stronger evidence for exact identity and return alternatives when ambiguous.

### 2. Critical: the legacy response path fabricates verification

Evidence: `modules/ai_recognition.py:1802` through `:1864`.

If a model JSON response contains `identified_place`, the production function enters a branch described as compatibility for unit tests. It fabricates three independent sources, an OSM node-1 URL, and a Wikipedia link, then returns `VERIFIED / HIGH`. Confidence defaults to 0.94. This branch skips real candidate verification, EXIF conflict calibration, and the subsequent educational-institution filter.

Reproduction: an arbitrary `identified_place` payload with no external evidence produced `VERIFIED / HIGH / 0.94`.

Fix: remove test-specific response behavior from production. Validate the model response against a defined schema and route accepted responses through the same verifier.

### 3. Critical: website availability is counted as location evidence

Evidence: `modules/ai_recognition.py:805`, `:861`, `:936`, `:1000`, `:1143`.

Official sources include generic government homepages. The portal probe reads a response chunk but never checks whether its contents mention the candidate. An HTTP success is sufficient to count the portal as evidence. One populated source category makes `_verify_candidate_online` return `verified=True`; two can produce final `VERIFIED` status with a single model-generated supporting clue.

Reproductions:

- A reachable generic homepage alone yielded `verified=True`, with no geocode, Wikipedia article, or Wikidata entity.
- A homepage plus an article and one generic supporting clue yielded `VERIFIED / HIGH / 0.79`.

The code verifies that pages/results exist, not that the photographed building matches them. Wikipedia and Wikidata are also counted separately without establishing source independence.

Fix: retrieve and inspect candidate-specific records. Validate entity identity, location, category, and evidence provenance. Treat portal availability as an operational check, never as recognition evidence.

### 4. High: the reference index contains conflicting labels and sparse visual coverage

Evidence: `database/india_top2000_clip_index.npz`; `modules/train_india_model.py:530` through `:574`, `:678` through `:686`; `modules/fetch_nearby_images.py:65`.

Measured directly from the active preferred index:

| Property | Count |
| --- | ---: |
| Place labels | 2,000 |
| Labels with image embeddings | 256 |
| Labels backed only by text embeddings | 1,744 (87.2%) |
| Groups of identical image vectors assigned to multiple labels | 19 |
| Labels involved in those groups | 40 |

Examples include Ramappa Temple / Ramappa Lake; Tirumala Sri Venkateswara Temple / Srivari Padalu Viewpoint; and Talakona Waterfall / Kailasakona Waterfalls / Siddheshwara Swamy Temple Talakona.

Hashing the actual JPEG files independently found nine groups of byte-identical files under different names. Some are aliases; others are distinct places, including Araku Coffee Museum / Padmapuram Botanical Gardens and Govindaraja Swamy Temple / ISKCON Tirupati Temple. Exact duplicate vectors can also arise from the same source image saved differently or inherited hub imagery.

The retrieval code resolves strong visual ties using rounded similarity, text alignment, and popularity, with no required visual lead over the runner-up. Thus a shared photograph can be assigned to whichever label wins these secondary rules.

An isolated stored-vector self-retrieval probe returned a different label for 24 of 256 image-backed entries. This used the function's fallback negative baseline, not the loaded negative-prompt model, and bypassed image encoding; it demonstrates index/ranking ambiguity, not a 9.4% real-photo error rate. Some differing labels are aliases.

Fix: canonicalize aliases; remove conflicting image assignments; curate several independently verified views per actual landmark; keep display thumbnails separate from recognition references. Reject unresolved shared-reference ties.

### 5. High: name searches can combine different real-world entities

Evidence: `modules/ai_recognition.py:695`, `:727`, `:771`, `:965`, `:1882`, `:1191`.

Wikipedia, Wikidata, and Nominatim each use their first result. Wikipedia and Wikidata are initially queried without geographic context. Parenthetical disambiguation is removed. Wikipedia validation only requires one shared word of at least three characters, allowing generic words such as "temple". Wikidata and geocoding results have no equivalent identity agreement check.

Candidates are reordered by source count, which favors well-documented places rather than the strongest image match. The final display name can be overwritten by the second model's `location_name`, while coordinates remain from the earlier geocoder result.

Impact: the page can combine one temple's name, another entity's coordinates, and an unrelated article into a convincing result.

Fix: resolve stable entity IDs, retain disambiguators and geographic context, compare multiple geocoder candidates, validate name/category/coordinate agreement, and prevent travel-text synthesis from changing the selected entity.

### 6. High: exact-location decisions use broad geographic and weak semantic gates

Evidence: `modules/train_india_model.py:688` through `:718`; `modules/ai_recognition.py:1119`, `:1675`.

The EXIF branch accepts a candidate within 20 km with image-to-text similarity as low as 0.24. The hint branch accepts any shared name token of at least four characters plus similarity of 0.25. A generic hint such as "temple" can therefore steer selection. Semantic-only matching accepts 0.305 with a 0.018 lead; these thresholds have no measured calibration in the checked-in tests. Strong visual matching executes before the EXIF/hint branches. Later geographic conflict checks reject only distances over 50 km.

These radii can distinguish regions but cannot establish which nearby temple, waterfall, or viewpoint appears in the image. Reported EXIF accuracy is passed into metadata but not used to set these gates. `GPSDOP` is also treated as meters in `modules/geolocation.py:75`, although it is not a meter-valued positioning error.

Fix: separate camera coordinates, landmark coordinates, and current device location. Use accuracy-aware geographic constraints and category-specific distance expectations. Use hints to constrain candidates rather than verify them. Calibrate acceptance and abstention on labeled examples.

## Other contributing findings

7. **Online research is disabled by default.** `modules/ai_recognition.py:559` requires `ENABLE_GOOGLE_SEARCH=1`. The project `.env` has no assignment for that flag, and `.env.example` does not expose it. Unless the process environment sets it, prompts asking Gemini to research online run without the search tool. Even when enabled, search failure silently falls back to an ungrounded JSON call. The later Python HTTP verification still runs; these are different mechanisms. Require recorded grounding for claims that research verified the image.

8. **This builds an embedding index, not a fine-tuned landmark classifier.** `modules/train_india_model.py:99`, `:189`, `:516` load a pretrained quantized CLIP model and encode references/prompts; there is no weight training or held-out training/evaluation split. Most labels only have text vectors. Center-cropping to 224 pixels can discard distinctive side details (`:121`), and upload resizing to 1024 pixels/JPEG quality 85 can reduce small-sign readability (`modules/image_processing.py:100`). OCR is requested from Gemini rather than independently extracted and checked. These constraints matter most for visually similar sites.

9. **Device-nearby results can appear after photo identification failed.** `modules/ai_recognition.py:1369` fills nearby attractions using EXIF/device coordinates for insufficient-evidence and multiple-match results, and `:1529` adds a device anchor. `templates/recommendations.html:196` renders these under "Nearby Famous Tourist Spots". The initial recognition prompt does distinguish browser GPS from photo GPS, but result assembly reintroduces device-based recommendations into the photo result. Label the origin explicitly and separate them from photo-derived results.

10. **Tests provide little evidence of real recognition accuracy.** `tests/test_app.py:38` generates solid-color test images; most recognition tests stub model or verifier responses. The local-index test at `:902` reuses a reference image, and the fallback test at `:916` exercises the legacy direct-payload bypass. There is no checked-in held-out photo benchmark for confusing landmarks, unknown places, alternate viewpoints, image-reference collisions, or confidence reliability. Add those cases and measure false verified results and distance error, not just response structure.

11. **Configuration and dependencies do not match the current pipeline.** `requirements.txt` omits mandatory imports `onnxruntime` and `tokenizers`; importing the recognition stack requires them even if only Gemini is desired. `Config.CONFIDENCE_THRESHOLD` is not consulted by the recognition gates. NVIDIA settings exist, but `_run_ai_json` uses Gemini only. The README's `ENABLE_CLIP` switch is not implemented in the current code. `enable_thinking` is discarded at `modules/ai_recognition.py:466`. Correct the dependency manifest and documentation before treating deployment behavior as reproducible.

12. **Catalog metadata has weak identity/provenance guarantees.** `modules/train_india_model.py:275` guesses missing states using the nearest state anchor, and `:317` deduplicates by lowercase name rather than stable entity identity. `modules/fetch_nearby_images.py:35` explicitly substitutes hub article images for some distinct attractions; fallback image searches accept the first usable thumbnail. The catalog has no per-reference visual-verification provenance or accuracy radius. The index cache also lacks content/version invalidation. Audit coordinates and entity boundaries alongside the image-label fixes.

## Recommended implementation order

1. Remove the legacy response bypass and automatic local `VERIFIED` result/confidence floor. Use a single evidence gate for every path.
2. Remove homepage reachability from recognition confidence and validate agreement between retrieved entities.
3. Repair duplicate/mislabeled references and canonical aliases, then rebuild the index with versioned provenance.
4. Add a held-out landmark benchmark, unknown-image cases, and regression cases for the reproduced defects. Derive thresholds from those measurements.
5. Make grounded-search status explicit; preserve entity identity through dossier generation; distinguish device discovery from photo identification.
6. Add independent OCR checks where useful and expand real visual coverage for visually similar or currently text-only places.

Until these are addressed, the UI's "VERIFIED" badge and displayed percentage should not be interpreted as a measured probability of identifying the exact photographed location.
