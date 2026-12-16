# 3rd party services
Describes how cloud-based services are integrated with this repo

## Cloudflare
Cloudflare's R2 product is used for cloud storage as we accumulate data
### Access
Access is configured via API token
* Token: `dry-haze-7f6a`
  * Configuration: "Developer Services" token, including read/write access to R2 storage
  * Credentials are stored
  * Provisioned through 2027-08-21

### Pricing
[Cloudflare R2 pricing](https://developers.cloudflare.com/r2/pricing/)

Free tier includes:
Storage 	10 GB-month / month
Class A Operations 	1 million requests / month
Class B Operations 	10 million requests / month
Egress (data transfer to Internet) 	Free 1

## DataBento

Primary market-data vendor (CLAUDE.md Section 4.1). Historical data is pulled
via the Python `databento` client using `DATABENTO_API_KEY` from a local
`.env` file (never committed — see `.env.example`).

### Account

* Historical-data credit: $125
* Expiration: February 2027

### Cost estimation workflow

Before downloading anything, `notebooks/00_databento_cost_estimates.ipynb`
calls `metadata.get_cost` (pricing only, no data transfer) to price candidate
acquisitions against the acquisition-order phases in CLAUDE.md Section 4.5.
See `docs/data.md` for the resulting acquisition decision and full pricing
table.

### Pricing (reference)

[DataBento pricing](https://databento.com/pricing)

Historical data is billed per query based on dataset, schema, symbols, and
date range; cost scales roughly with schema granularity (`ohlcv-1s` <
`mbp-1` < `mbo`) and the number of symbols/days requested.