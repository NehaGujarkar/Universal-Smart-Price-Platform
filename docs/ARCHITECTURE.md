# Universal Smart Price Comparison Platform — Phase 1 Architecture & Design

## 1. Requirements Analysis

The **Universal Smart Price Comparison Platform** lets shoppers paste a product URL from supported Indian e-commerce stores (Amazon India, Flipkart, Croma, Reliance Digital, Myntra, Ajio), automatically identifies the canonical product and variant, matches equivalent listings across other supported retailers, evaluates eligible offers (instant discounts, bank cards, coupons, cashback, exchange, EMI), computes the **lowest effective purchase price**, and tracks historical prices, wishlists, and target price alerts.

### Core Functional Pillars
1. **URL Ingestion & Validation**: Strict domain allowlist, URL normalization, and platform-specific product ID extraction (ASIN, Flipkart PID, Croma/Reliance/Myntra/Ajio SKU).
2. **Product Extraction & Normalization**: Structured metadata normalization (brand, model, GTIN/EAN/MPN, variant attributes like storage/RAM/color/size).
3. **Cross-Retailer Matching Engine**: Deterministic identifier match (GTIN/EAN/MPN) first, falling back to weighted normalized-title + brand + attribute similarity scoring.
4. **Effective Price & Offer Engine**: Rule-based evaluation of `Offer` + `OfferCondition` records (min cart value, bank/card network, payment mode, coupon applicability, max discount cap, stackability).
5. **Price History & Analytics**: Time-series `PriceRecord` storage rendered as interactive multi-retailer Recharts graphs.
6. **User Workspace**: JWT authentication (access + refresh tokens), personalized dashboard, wishlist management, target price alerts & notifications, search history, and user activity auditing.

---

## 2. High-Level System Architecture

```
[ React + Vite + TS + Tailwind + Recharts ]
                    │  HTTPS / JSON (Axios + JWT Interceptor)
                    ▼
[ Load Balancer / Nginx Reverse Proxy ]
                    │
                    ▼
[ FastAPI Async API Layer (Uvicorn / Gunicorn Workers) ]
   ├── Auth & Security (JWT + Bcrypt/PBKDF2)
   ├── Comparison Orchestrator + Matcher + Offer Engine
   ├── Retailer Adapter Registry (Amazon IN, Flipkart, Croma, Reliance Digital, Myntra, Ajio)
   └── Cache-Aside Layer ──────────────────► [ Redis 7 (Cache + Rate Limit + Broker) ]
                    │                                       │
                    ▼                                       ▼
[ PostgreSQL 16 (Normalized 13-Table Schema) ]   [ Celery Workers + Celery Beat ]
  (Async SQLAlchemy 2.0 + Connection Pooling)      - Periodic Price Refresh
                                                   - Target Price Alert Evaluation
                                                   - Notification Dispatch
```

### Architecture Decisions Explained Simply
- **FastAPI (Async Python)**: Handles high concurrent I/O (calling multiple retailer APIs, Redis, and PostgreSQL simultaneously) with automatic OpenAPI/Swagger docs and Pydantic v2 validation.
- **Adapter Pattern for Retailers (SOLID)**: Every retailer implements a single `RetailerAdapter` interface. Adding a new store (e.g., Tata CLiQ or Nykaa) requires adding one adapter class without modifying core comparison logic.
- **Transparent Data Provenance (`DataSourceMode`)**: Every response explicitly tags whether data came from `OFFICIAL_API`, `AFFILIATE_API`, or `SANDBOX_DEMO`. The platform **never** disguises demo/sandbox data as live retailer pricing.
- **Cache-Aside with Redis**: Popular product comparisons are cached by normalized URL / product ID (short TTL, e.g. 5–15 minutes) to respect retailer API rate limits and cut P95 latency.
- **Celery + Beat Background Workers**: Price history refreshes and alert checks run asynchronously outside the HTTP request cycle so user requests stay fast.

---

## 3. Normalized Database Schema (13 Tables)

| # | Table | Purpose & Key Indexes |
|---|-------|-----------------------|
| 1 | `users` | Account credentials, profile, active status. Unique index on `email`. |
| 2 | `products` | Canonical product identity (brand, model, category, GTIN/EAN/MPN). Indexed on `(brand, category)` and `gtin`. |
| 3 | `product_variants` | Specific SKU variations (storage, RAM, color, size). FK -> `products`. Indexed on `product_id`. |
| 4 | `retailers` | Supported platforms (`amazon_in`, `flipkart`, `croma`, `reliance_digital`, `myntra`, `ajio`), base domain, API integration status. Unique `slug`. |
| 5 | `retailer_products` | Mapping of a `product_variant` to a specific retailer listing (`external_sku`, `product_url`, `data_source_mode`, `in_stock`). Unique `(retailer_id, external_sku)`. |
| 6 | `price_records` | Time-series snapshots (`mrp`, `selling_price`, `currency`, `recorded_at`). Composite index on `(retailer_product_id, recorded_at DESC)` for fast chart queries. |
| 7 | `offers` | Structured deals (`INSTANT_DISCOUNT`, `BANK_OFFER`, `COUPON`, `CASHBACK`, `EXCHANGE`, `EMI`) with `discount_type`, `discount_value`, `max_discount`, `stackable`. |
| 8 | `offer_conditions` | Eligibility rules per offer (`min_order_value`, `bank_name`, `card_type`, `payment_method`, `coupon_code`, `requires_prime_or_plus`, `emi_tenure_months`). |
| 9 | `wishlists` | User saved variants. Unique `(user_id, product_variant_id)`. |
| 10 | `price_alerts` | User target price thresholds (`target_price`, `is_active`, `last_triggered_at`). Indexed on `(is_active, product_variant_id)`. |
| 11 | `price_alert_notifications` | Triggered alert delivery log (`triggered_price`, `retailer_name`, `message`, `is_read`). Indexed on `(user_id, is_read)`. |
| 12 | `search_history` | User & anonymous URL/keyword lookup audit (`query_input`, `resolved_product_id`, `created_at`). Indexed on `(user_id, created_at DESC)`. |
| 13 | `user_activity` | Security & engagement audit log (`action`, `entity_type`, `entity_id`, `metadata_json`). Indexed on `(user_id, created_at DESC)`. |

---

## 4. End-to-End Application Workflow

1. **User Pastes URL** -> Frontend validates URL syntax and sends `POST /api/v1/compare/url` with optional user offer profile (bank name, card type, exchange value, coupon code, EMI preference).
2. **URL Parser** -> Identifies retailer slug and extracts external product ID (e.g., Amazon ASIN `B0CHX2F5QT`). Rejects unsupported domains with a clear `422` message.
3. **Cache Lookup** -> Checks Redis for a recent normalized listing snapshot.
4. **Adapter Fetch & Matching** -> Calls the retailer adapter (Official/Affiliate API if credentials are configured; clearly labeled Sandbox Demo catalog if `ALLOW_SANDBOX_DEMO_FALLBACK=true` in dev). Matches the item to a canonical `ProductVariant` and fetches sibling `RetailerProduct` listings across all 6 retailers.
5. **Offer & Effective Price Engine** -> Evaluates all active `Offer` + `OfferCondition` records against the user's selected bank/coupon/exchange/EMI eligibility, respects stackability and max-discount caps, and ranks retailers by **lowest effective purchase price**.
6. **Persistence & Response** -> Logs `SearchHistory` (and `UserActivity` if signed in) and returns ranked comparisons, offer breakdowns, and data-source provenance badges.
7. **Background Monitoring** -> Celery Beat periodically triggers price refresh jobs, appends `PriceRecord` rows, evaluates active `PriceAlert` rules, and inserts `PriceAlertNotification` records when `effective_price <= target_price`.

---

## 5. Retailer API Access & Compliance Matrix

| Retailer | Official / Permitted Data Source | Access Requirement | Rate Limit / Compliance Notes |
|----------|----------------------------------|--------------------|-------------------------------|
| **Amazon India** | Amazon Product Advertising API (PA-API 5.0) | Approved Amazon Associates India account + Access/Secret Keys + Partner Tag | Strict TPS quota tied to qualifying sales; 24h price caching rules; attribution required. |
| **Flipkart** | Flipkart Affiliate Product Feed & Search API | Approved Flipkart Affiliate account (`Fk-Affiliate-Id`, `Fk-Affiliate-Token`) | Respect feed polling intervals and affiliate link attribution. |
| **Croma** | Croma Partner / Affiliate Feed (via Cuelinks / Admitad / direct B2B) | Commercial partner or affiliate network API key | Use authorized product feeds only; honor robots.txt & ToS. |
| **Reliance Digital** | Partner / Affiliate Feed API | Commercial partner or affiliate network approval | Cache feed snapshots; avoid unauthorized scraping. |
| **Myntra** | Partner / Affiliate Catalog Feed | Approved fashion affiliate / partner API | Variant matching must account for size & color availability. |
| **Ajio** | Partner / Affiliate Catalog Feed | Approved partner / affiliate network API | Normalize MRP vs. coupon-gated selling prices carefully. |

> **Honesty Policy**: Without live API credentials, adapters run in explicit `SANDBOX_DEMO` mode and every API payload and UI card displays a visible **Sandbox Demo Data** badge. Setting `ALLOW_SANDBOX_DEMO_FALLBACK=false` in production enforces live API credentials only.

---

## 6. Scalability Plan (50,000–100,000 Users Target)

- **Horizontal API Scaling**: Stateless FastAPI containers behind Nginx/AWS ALB; scale replicas independently of workers.
- **Database Performance**: Async SQLAlchemy connection pooling (`pool_size=20, max_overflow=30`), read replicas for price-history analytics, and time-based partitioning on `price_records` once rows exceed tens of millions.
- **Caching Strategy**: Multi-tier Redis caching (URL-to-product mapping, comparison results, top trending products) with stampede protection.
- **Asynchronous Processing**: Offload periodic catalog syncs and alert evaluations to horizontally scalable Celery worker pools with separate queues (`price_refresh`, `alerts`).
- **Load Testing Verification**: Actual concurrency capacity must be benchmarked using Locust or k6 against staging infrastructure before production launch.

---

## 7. Key Technical Challenges & Solutions

1. **Cross-Retailer Product Matching Accuracy**: Retailers format titles differently (e.g., `"Apple iPhone 15 (128 GB) - Black"` vs `"iPhone 15 128GB Midnight"`). *Solution*: Prioritize exact GTIN/EAN/MPN when provided; otherwise normalize brand, model number, storage/RAM tokens, and apply weighted Jaccard + token-set similarity with a minimum confidence threshold.
2. **Complex Offer Stacking Rules**: Bank offers often exclude certain EMI tenures or cannot stack with specific coupons. *Solution*: Model `stackable` flags and structured `OfferCondition` rows so the offer engine deterministically picks the highest-saving valid combination.
3. **Retailer API Rate Limits**: Spikes in identical URL lookups can exhaust PA-API quotas. *Solution*: Normalize URLs to `(retailer, external_sku)` cache keys before calling adapters and serve cached snapshots within policy TTLs.
4. **Price History Table Growth**: Frequent snapshots grow `price_records` rapidly. *Solution*: Record a new snapshot only when price changes or at scheduled daily checkpoints, and index `(retailer_product_id, recorded_at DESC)`.
