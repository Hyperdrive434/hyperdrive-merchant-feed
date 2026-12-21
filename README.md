# Hyper Drive Merchant Center feed

Supplemental product data for Google Merchant Center (account 115191851), rebuilt every night by a GitHub Action.

**File Google fetches:** `https://raw.githubusercontent.com/Hyperdrive434/hyperdrive-merchant-feed/main/hyperdrive-merchant-supplemental.tsv.gz`

What it sets, per product id from the main feed (`https://www.hyperdrive.co.nz/api/facebook.xml`):

| Column | Source |
|---|---|
| description | The product's own page copy on hyperdrive.co.nz (Description tab, promo banners and price lines removed). Pages not read yet get a short factual description. |
| title, brand | Main feed title/brand with "(Sale)", "(Special)", "(Clearance)" removed. Blank = keep the main feed's value. |
| google_product_category | Mapped from the site category (`gen/catmap.py`). Blank = keep the main feed's value. |
| custom_label_3 | Tyre size / roof rack make labels from the Search Republic sheet (`static/sheet-titles.tsv`), used by Google Ads campaigns. |
| custom_label_4 | `mobile_fit_auckland` tyre tags (`static/mobile.tsv`). |
| excluded_destination, link | Exclusions and link fixes carried over from the earlier "Product Remediation" file (`static/remediation.tsv`). |

Nightly job (`.github/workflows/nightly.yml`, 3 AM NZ): download the main feed, read pages of new products plus 1,500 of the oldest cached pages (older than 30 days), rebuild, commit. Run it by hand from the Actions tab ("Run workflow").

The file holds only product data that is already public on hyperdrive.co.nz. No prices, costs, stock or customer data.

## Product reviews (star ratings)

`hyperdrive-product-reviews.xml` is a Google product review feed (schema 2.5) built
nightly by `gen/reviews.py` from the customer reviews on each product page. Review
counts come from the category listings; products the listings miss (roof racks,
suspension) are re-checked once a week. Reviews of fitting services are left out.
A review shown on several product pages is written once, listing each product.
Merchant Center fetches it from:

https://raw.githubusercontent.com/Hyperdrive434/hyperdrive-merchant-feed/main/hyperdrive-product-reviews.xml
