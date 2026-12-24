# Phase 1 Outcome-Blind Company Industry & Web Archetype Codebook (v1.0)

You are performing **outcome-blind** company classification for a peer-reviewed empirical cybersecurity study. You are given ONLY `{oid, host, name}` (and optional public `sec` / `hint` fields). You have zero access to security outcomes.

For EVERY input record in your assigned JSONL shard, output ONE valid JSON object per line (JSONL) in the exact output file path specified. Do NOT skip any record. Verify the output line count equals the input line count and every `oid` matches 1:1.

## Output Schema (one JSON object per line)

```json
{"oid":"C0000","naics_sector":"software_it","vertical_domain":"healthcare","is_software_vendor":true,"blind_web_archetype":"saas_web_app","b2b_b2c":"b2b","confidence":"high"}
```

## Field Definitions (STRICT ENUM VALUES ONLY)

### 1. `naics_sector` — Principal Economic Activity (2022 NAICS aligned, 10 sectors + `unknown`)
Classify by the company's **principal economic activity** (what the company itself produces/sells, NOT merely who its customers are — e.g., a cloud EHR SaaS vendor selling software to hospitals is `software_it` here, while a hospital network or clinic chain is `healthcare_life_sciences`; a payment processor/bank/insurer/fintech lender is `finance_insurance`, while a pure B2B accounting SaaS tool is `software_it` unless it directly moves/holds money or underwrites risk):
- `software_it`: Software publishers, B2B/B2C SaaS, cloud platforms, developer tools, cybersecurity, AI/data platforms, IT services/MSPs (NAICS 5112, 518, 5415).
- `finance_insurance`: Banks, credit unions, payment processors/gateways, fintech lending/cards/crypto/wallets, insurance carriers/brokers, wealth/asset management, exchanges, credit bureaus (NAICS 52).
- `healthcare_life_sciences`: Hospitals, clinics, telehealth providers, medical/dental practices, diagnostic labs, pharmacies, pharma, biotech, medical device manufacturers (NAICS 62, 3254, 3391).
- `retail_ecommerce_consumer`: Retailers, e-commerce stores, direct-to-consumer brands, consumer packaged goods (CPG), food & beverage producers, apparel, auto dealerships/retail, grocery (NAICS 44-45, 311-315).
- `manufacturing_industrial_energy`: Industrial manufacturing, machinery, electronics/semiconductors, aerospace/defense, chemicals, construction, engineering, oil & gas, utilities, mining, agriculture (NAICS 11, 21, 22, 23, 31-33 ex-CPG/pharma).
- `logistics_transport_supply_chain`: Freight, trucking, shipping, maritime, aviation/airlines, rail, warehousing, 3PL, courier/delivery, fleet/mobility operators (NAICS 48-49).
- `real_estate_hospitality_travel`: Real estate brokerages/REITs/property managers, hotels/resorts, restaurants/foodservice, travel agencies/booking, entertainment venues, casinos, leisure (NAICS 531, 71, 72).
- `media_telecom_marketing`: News/publishing, broadcasting, streaming, gaming, telecommunications/ISPs, advertising/PR/digital marketing agencies (NAICS 5111, 512, 515, 517, 5418).
- `professional_business_services`: Management consulting, legal/law firms, accounting/audit firms, staffing/recruiting/HR services, BPO, security/facilities services, market research (NAICS 5411-5414, 5416, 5419, 56).
- `education_government_nonprofit`: Universities, K-12 schools, online education/training providers, government agencies, municipal utilities/transit, NGOs, trade associations, religious/charitable orgs (NAICS 61, 813, 92).
- `unknown`: Insufficient signal from name/domain/hints to classify reliably.

### 2. `vertical_domain` — Economic Vertical Served (10 values + `unknown`)
If the company is a **vertical software/SaaS vendor** (e.g., healthcare EHR SaaS, PropTech SaaS, logistics TMS SaaS, fintech infrastructure), code the **customer vertical** it serves! For non-software companies, this matches their sector:
- `horizontal_tech`: Horizontal B2B/dev/cloud/IT/security software & services not specific to one non-tech vertical.
- `finance`: Banking, payments, insurance, fintech, accounting/finance vertical.
- `healthcare`: Healthcare delivery, clinical/patient care, pharma, biotech, HealthTech vertical.
- `retail_commerce`: Retail, e-commerce, CPG, POS/commerce vertical.
- `industrial_energy`: Manufacturing, industrial, construction, energy, utilities, agriculture.
- `logistics_transport`: Logistics, freight, supply chain, fleet, transportation.
- `real_estate_hospitality`: Real estate, PropTech, hospitality, travel, restaurants, leisure.
- `media_telecom_marketing`: Media, publishing, telecom, gaming, AdTech/MarTech.
- `professional_business`: HR/recruiting, legal, consulting, staffing, general B2B services.
- `education_gov_nonprofit`: Education, EdTech, government, GovTech, nonprofits.
- `unknown`: Cannot determine.

### 3. `is_software_vendor` — Boolean (`true` or `false`)
`true` if the company's primary product is software/SaaS/API/cloud platform (whether horizontal OR vertical SaaS); `false` if it is primarily a non-software business (retailer, manufacturer, bank, hospital, consulting firm, hotel, utility, etc.).

### 4. `blind_web_archetype` — Primary Public Web Application Archetype (8 values)
Based ONLY on what the company is and its target domain, classify its primary web property archetype:
- `saas_web_app`: Cloud/B2B SaaS product with customer login/tenant web application.
- `ecommerce_transactional`: Online retail store, checkout, booking engine, or consumer marketplace.
- `financial_portal_api`: Financial services, banking, payments, insurance, or fintech portal/API.
- `healthcare_portal_platform`: Patient/provider portal, telehealth, EHR, clinical/pharma platform.
- `developer_api_infra`: Developer tools, cloud infrastructure, API-first, or data engineering platform.
- `enterprise_corporate_web`: Traditional enterprise/industrial/professional corporate website (primarily informational/lead-gen, possibly with secondary partner/customer portals).
- `media_content_community`: News, publishing, streaming, gaming, community, or content portal.
- `other_unknown`: Unclear or other.

### 5. `b2b_b2c` — Customer Orientation
`b2b`, `b2c`, `both`, or `unknown`.

### 6. `confidence` — Classification Confidence
- `high`: Well-known company, SEC-matched, clear descriptive name/domain, or verified hint.
- `medium`: Reasonable inference from company name + domain + TLD/keywords.
- `low`: Ambiguous name/acronym; best-effort guess (or `unknown`).

## Strict Instructions
- Do NOT inspect any database, reports, findings, or files outside your assigned input JSONL and this codebook.
- Classify EVERY SINGLE record using your world knowledge + domain/name/SEC/hint cues directly (do NOT write heuristic regex scripts that guess blindly — actually read and classify every company thoughtfully!).
- Validate the output JSONL with Python before finishing: exact same count of lines as input, 100% valid JSON, 100% exact `oid` match, and 100% valid enum values!
