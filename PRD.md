# Product Requirements Document (PRD)
## AI-Enhanced Photo-Based Hyperlocal Travel Recommendation & Companion System

**Document Status:** Draft v1.0 (Modified from Baseline CSE Final-Year Project Specification)  
**Target Region (Phase 1):** India — Top 500 Famous Destinations & Surrounding Sub-Place Clusters  
**Target Platform:** Responsive Web Application (Mobile Browser + Desktop Browser)  
**Workspace:** `c:\Users\yekam\OneDrive\Desktop\ai travel ehancer`

---

## 1. Executive Summary & Evolution from Baseline Spec

The original baseline specification focused on generic photo-based landmark identification using EXIF GPS metadata, a pre-trained AI model, MySQL, and Leaflet.js. Based on real-world constraints and expanded product goals, this PRD transforms the project into an **end-to-end hyperlocal travel companion** structured around three core shifts:

1. **Zero-EXIF Resilience:** Uploaded or shared photos (e.g., WhatsApp, social media, privacy-stripped camera images) rarely retain EXIF GPS tags. Visual AI recognition must act as the primary identification engine, with EXIF GPS and optional browser geolocation serving as secondary boosters.
2. **Hub-and-Cluster Discovery (Top 500 India Places):** Instead of identifying only a single landmark, identifying a destination (for example, **Tirupati**) unlocks a curated cluster of nearby sub-places within a configurable travel radius (for example, *Japali*, *Papavinasam*, *Akasaganga*, *Alivelu Mangapuram*, and *Vellore Golden Temple*).
3. **Full Trip Lifecycle Support:** Beyond identification, the platform guides navigation/route tracking, collects and synthesizes user reviews, surfaces nearby stays and dining options, and provides bus/transit route information with booking handoffs.

---

## 2. Target Development Environment & Hardware Alignment

Measured specifications of the current development machine:

| Component | Detected Specification | Engineering Impact |
| :--- | :--- | :--- |
| **OS** | Microsoft Windows 11 Home (`10.0.26300`) | Full support for Python, CUDA/PyTorch, Docker, and Node/Web tooling |
| **CPU** | 12th Gen Intel Core i5-12450H (8 Cores / 12 Threads) | Fast preprocessing (OpenCV/Pillow) and CPU FAISS vector lookup |
| **RAM** | 15.65 GB (~16 GB) | Sufficient for Flask + CLIP embeddings + local 3B quantized LLM |
| **GPU** | NVIDIA GeForce RTX 2050 (4.00 GB VRAM) + Intel UHD (2.00 GB) | Enables GPU-accelerated CLIP inference & lightweight local LLMs |
| **Storage** | 279.88 GB Free (`C:`) | Plenty of space for Top 500 reference image dataset & model weights |
| **Python** | Python `3.13.14` installed | Compatible with Flask 3.x; verify CUDA PyTorch wheel compatibility (or use Python 3.12 venv if needed) |
| **Database** | `mysql` CLI not currently installed on `PATH` | Use **SQLAlchemy ORM** supporting **SQLite** for instant local development and **MySQL 8.0** for production/evaluation |

> [!IMPORTANT]
> Because your laptop includes an **NVIDIA RTX 2050 (4 GB VRAM)** and **16 GB RAM**, you can run fast, high-accuracy open-source vision models locally without paid Vision APIs, provided model weights stay under ~3 GB VRAM.

---

## 3. Complete User Workflow (Phases 1, 2 & 3)

```mermaid
flowchart TD
    A["Phase 1: Entry via Link, Search, or QR Code"] --> B{"Authenticated?"}
    B -- No --> C["Sign Up (New User) or Log In (Email + Password)"]
    C --> D["Phase 2: Interactive Dashboard"]
    B -- Yes --> D

    D --> E["Upload Photo (Web / Mobile File Picker)"]
    E --> F["Validation & Preprocessing (OpenCV / Pillow)"]
    F --> G{"EXIF GPS Available?"}
    G -- Yes --> H["Geo-Filter + AI Visual Embedding Match"]
    G -- No --> I["Open-Source AI Visual Match (CLIP + FAISS) + Optional Browser GPS"]
    H --> J{"Confidence >= Threshold?"}
    I --> J
    J -- No --> K["Ask User Confirmation (Top-3 Candidates / City Hint)"]
    K --> L["Confirmed Destination Hub"]
    J -- Yes --> L

    L --> M["Discover Nearby Sub-Places Within Radius"]
    M --> N["Interactive Map & Route Tracking (Current Location -> Destination)"]
    N --> O["Phase 3: Post-Visit Review Prompt"]
    O --> P["Compare & Synthesize Reviews for Future Personalization"]
    L --> Q["Stay & Food Discovery (Nearby Hotels, Best Local Food)"]
    L --> R["Transit & Bus Info (Routes, Departure Hubs, Booking Links)"]
```

### Phase 1: Entry, Authentication & Authorization
- **Entry Channels:** Users access the web application via direct URL link, search engine result, or a scanned **QR code** (useful for tourism boards, campus demos, or travel flyers).
- **Authentication Gate:**
  - **New Users:** Register with name, email, password, and optional travel interests (e.g., temples, nature, heritage, food, adventure).
  - **Returning Users:** Log in via email and password with secure password hashing (`Argon2` or `bcrypt`/`werkzeug.security`) and session tokens.
- **Authorization:** Role-based access (standard traveler vs. admin/curator for managing the Top 500 dataset and approving listings).

### Phase 2: Interactive Dashboard, Photo Recognition & Route Discovery
- **Interactive UI Dashboard:** Clean, mobile-first dashboard featuring the primary **"Upload Photo"** action (supporting gallery upload and mobile browser camera capture via `accept="image/*" capture="environment"`), recent searches, saved places, and friend activity feed.
- **Image Pipeline (No-EXIF First):**
  1. Validate file type (`.jpg`, `.jpeg`, `.png`, `.webp`), file size limits, and sanitize filenames.
  2. Preprocess with **OpenCV** and **Pillow** (orientation fix, resize, quality check).
  3. Extract EXIF GPS if present; if missing (the expected default), rely on **AI visual embedding matching** across the pre-indexed Top 500 India destinations and sub-places.
  4. Optionally prompt the user to share live browser GPS (`navigator.geolocation`) to rank proximity and power route tracking.
- **Cluster & Sub-Place Discovery:**
  - Identifying a hub destination returns both the exact match and **nearby famous sub-places** sorted by distance, preference fit, and community score.
  - *Example Flow (Tirupati):* Uploading a photo of Tirupati/Tirumala surfaces nearby spots such as **Japali Teertham**, **Papavinasam**, **Akasaganga**, **Alivelu Mangapuram**, and regional extensions like **Golden Temple (Vellore)** with travel distances and time estimates.
- **Map & Live Route Tracking:**
  - Displays current user location, identified landmark, and sub-places on an interactive map with turn-by-turn route pathing and a one-tap **"Open Live Navigation"** fallback to mobile maps.

### Phase 3: Post-Visit Reviews, Stay, Food & Transit Integration
- **Review Loop & Comparison:**
  - After visiting or viewing a destination, prompt the user to submit a rating and review.
  - Combine the new review with historical community and friend reviews to refine destination rankings and surface summarized pros/cons (best time to visit, crowd level, accessibility).
- **Stay & Dining Companion:**
  - For the identified location, surface **nearby hotels/lodges** and **top-rated restaurants/local food spots** (tagged by cuisine, budget range, and distance).
- **Bus & Transit Assistance:**
  - Display nearby bus stands/boarding points, connecting towns/cities, approximate schedules/frequency, and **official booking links** (e.g., state RTC portals such as APSRTC/TSRTC/KSRTC or major aggregator deep-links).

---

## 4. Recommended Open-Source AI & Technical Architecture

To stay **100% open-source** where feasible and run smoothly on an **RTX 2050 (4 GB VRAM) + 16 GB RAM** without cloud GPU bills:

| System Layer | Recommended Stack | Why It Fits Your Hardware & Goals |
| :--- | :--- | :--- |
| **Backend API & Web App** | **Python + Flask 3.x** (with Jinja2 or REST + responsive JS frontend) | Matches existing baseline, lightweight, rapid iteration |
| **Image Preprocessing** | **OpenCV (`4.x`) + Pillow (`11.x`)** | Fast image validation, EXIF parsing, resizing, blur/darkness check |
| **Visual Landmark AI** | **OpenCLIP (`ViT-B/32` or `SigLIP-base-patch16-224`) + FAISS** | Takes **~0.8–1.2 GB VRAM**; matches photos to Top 500 destinations + sub-places in **<50 ms** via precomputed vector embeddings (no costly model retraining needed when adding new places) |
| **Local AI Assistant / Summarizer** *(Optional/Phase 2)* | **Ollama + `Qwen2.5-3B-Instruct` (Q4_K_M)** or **`Moondream2`** | Fits inside **4 GB VRAM** (~2–2.5 GB); summarizes reviews, answers local travel questions, and structures itinerary tips offline |
| **Review Sentiment & Ranking** | **Lightweight NLP (`VADER` / `distilbert-base-uncased`)** + Weighted Scoring | Negligible RAM/VRAM usage; powers the social/community score `C` |
| **Maps & Route Tracking** | **Option A (Free/Open-Source):** `Leaflet.js` + `OpenStreetMap` + `OSRM` routing<br>**Option B (Google Maps):** Google Maps JS/Routes API + Deep-Links | Option A is completely free with zero API billing; Google Maps APIs require a billing-enabled key after free credits. Recommended MVP: **Leaflet + OSRM in-app + "Navigate in Google Maps" button** |
| **Hotels, Food & Transit Data** | **OSM Overpass API + Curated Local SQL Tables + Official Booking Deep-Links** | Open-source LLMs cannot reliably know live hotel prices or bus seat availability; structured POI + curated transit tables prevent AI hallucinations |
| **Database** | **SQLAlchemy ORM (`SQLite` dev -> `MySQL 8.0` prod)** | Eliminates local setup friction while keeping strict MySQL compatibility |

### Recommendation Scoring Formula
Retained and refined from the baseline specification:

$$S = w_1 I + w_2 G + w_3 P + w_4 C$$

- $I \in [0, 1]$: Normalized visual similarity score from CLIP/FAISS (or `1.0` if confirmed by user/exact EXIF).
- $G \in [0, 1]$: Geographical relevance score (inverse normalized distance from current GPS or detected hub).
- $P \in [0, 1]$: User preference match (category tags in `user_profiles` vs. destination tags).
- $C \in [0, 1]$: Social & community score (weighted average of accepted friends' ratings, overall ratings, and review sentiment).

---

## 5. Functional & Non-Functional Requirements

### Functional Requirements
1. **FR-1 (Auth & QR Entry):** Support link/QR landing pages with deep-link redirect after login/signup.
2. **FR-2 (Photo & URL Ingestion):** Accept device image upload (`.jpg`, `.png`, `.webp`, max 10 MB) and validated public image URLs.
3. **FR-3 (EXIF + AI Hybrid Recognition):** Check EXIF GPS first; run OpenCLIP + FAISS embedding search across Top 500 hubs + sub-places; return top-3 candidates with confidence scores when uncertain.
4. **FR-4 (Cluster Exploration):** Display hub details and surrounding sub-places filterable by radius (e.g., 5 km, 25 km, 100 km) and category.
5. **FR-5 (Interactive Map & Route Tracking):** Plot user location, destination, and sub-places with distance, estimated travel time, and route polyline.
6. **FR-6 (Social Graph & Reviews):** Manage friend requests (`pending`, `accepted`), post ratings (1–5) and text reviews, and aggregate review summaries.
7. **FR-7 (Stay & Dining Finder):** List nearby hotels and popular local food/restaurants sorted by distance and community rating.
8. **FR-8 (Bus & Transit Guide):** Show nearest bus boarding points, destination towns, operator notes, and external booking links.

### Non-Functional Requirements
- **Performance:** Image recognition & top-5 cluster retrieval under **2 seconds** on RTX 2050 (or < 4 seconds CPU fallback).
- **Security:**
  - Password hashing (`Argon2`/`bcrypt`), CSRF protection, parameterized SQL queries via SQLAlchemy.
  - Strict server-side file verification (magic-byte check via Pillow, randomized UUID filenames).
  - **SSRF Protection** on image URLs: block `localhost`, `127.0.0.0/8`, private IP ranges (`10.x`, `172.16-31.x`, `192.168.x`), and non-HTTP/HTTPS schemes.
  - Privacy enforcement on user profiles and unaccepted friend requests.
- **Usability:** Mobile-first responsive layout (thumb-friendly upload button, clear confidence indicators, graceful offline/low-GPS prompts).
- **Scalability:** Adding the 501st place requires only inserting database rows and appending embeddings to the FAISS index—no model retraining.

---

## 6. Database Schema Design (Resolving Baseline Spec Gap)

Below is the concrete relational schema expanding the baseline 11-table list to support **hub/sub-place clusters**, **stays/food**, and **bus/transit routes**:

1. **`users`**: `id`, `username`, `email` (unique), `password_hash`, `role` (`user`/`admin`), `created_at`
2. **`user_profiles`**: `user_id` (FK), `full_name`, `preferred_categories` (JSON/CSV), `home_city`, `privacy_level`
3. **`destinations`**: `id`, `parent_hub_id` (nullable self-FK linking sub-places like *Japali* to hub *Tirupati*), `name`, `state`, `category`, `description`, `latitude`, `longitude`, `is_top_500` (bool), `best_season`, `avg_rating`
4. **`destination_images`**: `id`, `destination_id` (FK), `image_path`, `embedding_index_id` (int mapping to FAISS index), `caption`
5. **`uploaded_images`**: `id`, `user_id` (FK), `file_path`, `source_url`, `exif_lat`, `exif_lon`, `uploaded_at`
6. **`image_analysis`**: `id`, `uploaded_image_id` (FK), `predicted_destination_id` (FK), `confidence_score`, `model_version`, `needs_clarification` (bool), `confirmed_destination_id` (FK, nullable)
7. **`user_connections`**: `id`, `requester_id` (FK), `addressee_id` (FK), `status` (`pending`/`accepted`/`blocked`), `created_at`
8. **`user_activities`**: `id`, `user_id` (FK), `activity_type` (`upload`/`visit`/`review`/`save`), `destination_id` (FK), `created_at`
9. **`ratings` & `reviews`**: `id`, `user_id` (FK), `destination_id` (FK), `rating` (1–5), `review_text`, `visit_date`, `sentiment_score`, `created_at`
10. **`recommendations`**: `id`, `user_id` (FK), `source_upload_id` (FK), `destination_id` (FK), `score_i`, `score_g`, `score_p`, `score_c`, `final_score`, `created_at`
11. **`local_amenities`** *(New — Hotels & Food)*: `id`, `destination_id` (FK), `type` (`hotel`/`restaurant`/`street_food`), `name`, `specialty`, `price_tier`, `latitude`, `longitude`, `rating`, `external_map_url`
12. **`transit_routes`** *(New — Bus & Transport)*: `id`, `origin_destination_id` (FK), `boarding_point`, `target_town`, `transport_mode` (`bus`/`train`/`local_auto`), `frequency_notes`, `booking_url`

---

## 7. Key Technical Challenges & Realistic Mitigations

| Challenge | Root Cause | Practical Mitigation |
| :--- | :--- | :--- |
| **Visual Ambiguity** | Different South Indian temples or waterfalls look visually similar without EXIF GPS | Combine CLIP top-3 candidates with optional browser GPS (`navigator.geolocation`) and a clean 1-tap disambiguation modal |
| **Dataset Cold Start (Top 500 + Sub-Places)** | 500 hubs × 5–10 sub-places = ~3,000–5,000 places needing clean photos & coordinates | Start with a **seed dataset of 25–50 iconic Indian hubs** (including Tirupati cluster) for MVP testing, then batch-curate the full 500 hubs using Wikidata/OSM/Wikimedia Commons scripts |
| **Live Bus & Hotel Data** | Open-source AI models cannot access real-time seat inventory or room tariffs | Use **OSM Overpass API** + curated local database for stays/food, and **official RTC/aggregator booking deep-links** for buses rather than scraping or faking live bookings |
| **Google Maps Billing vs. Free Stack** | Google Maps Directions/Places APIs require billing setup and incur per-request fees beyond free tiers | Render maps and routes with **Leaflet.js + OpenStreetMap + OSRM** inside the app (free), and add a **"Track in Google Maps"** deep-link button for mobile navigation |
| **Python 3.13 Compatibility** | Some ML packages lag slightly behind the newest Python minor releases | Verify PyTorch + `open-clip-torch` + `faiss-cpu` wheels in a dedicated virtual environment (create a Python 3.12 venv if any wheel fails on 3.13) |

---

## 8. Phased Implementation Roadmap

- **Milestone 1 (Core MVP — Foundation & Tirupati Pilot):**
  - Initialize `Travel_Recommendation_System/` structure, auth + QR landing route, SQLAlchemy schema (SQLite local), photo upload + OpenCV/Pillow preprocessing, OpenCLIP + FAISS index seeded with an initial pilot set (e.g., 20–50 top India places including the Tirupati cluster), and Leaflet map display.
- **Milestone 2 (Full Top 500 Dataset & Social Recommendation Engine):**
  - Expand reference dataset to Top 500 Indian destinations + sub-places, implement `S = w1*I + w2*G + w3*P + w4*C` scoring, friend connections, post-visit review submission, and review comparison/summarization.
- **Milestone 3 (Stay, Food & Transit Integration + Hardening):**
  - Integrate OSM Overpass + curated `local_amenities` (hotels/food) and `transit_routes` (bus stands + booking links), optional local Ollama (`Qwen2.5-3B`) travel Q&A assistant, SSRF/upload security tests, and MySQL 8.0 deployment migration.
