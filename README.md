# EEIP: Explainable Equity Intelligence Platform

[![tests](https://github.com/JustASudoNooB/eeip/actions/workflows/tests.yml/badge.svg)](https://github.com/JustASudoNooB/eeip/actions/workflows/tests.yml)

[![First screen of the EEIP site](docs/site.jpg)](https://justasudonoob.github.io/projects/#eeip)

**[Open the interactive version](https://justasudonoob.github.io/projects/#eeip)** or see [all twelve projects](https://justasudonoob.github.io/projects/).

Reads a company's accounts and says what it found, why it matters, and where the number can mislead. Every figure comes with
the rule that judged it. Built for Indian (Nifty 500) companies.

**Status:** seven engines, the API and the web app work, with 61 tests. It has not been run on live data yet, so the companies
in this repository are invented and marked as such on every card.

## How a number is judged

Each measure gets two questions: is it good in itself, and is it good for this sector and next to the company's own past? The two
answers cross to give the verdict, and a rule writes the sentence. When a measure makes no sense, such as debt to equity for
a bank, the engine leaves it blank, says why and keeps it out of the score.

| Engine | Covers |
|---|---|
| Financial | 12 measures with their caveats, and the ones that banks are excused from |
| Company | Scale, profitability, size within the sector, and how much of the evidence is there |
| Valuation | Multiples and a cash-flow model that prints every assumption it uses |
| Thesis | The case for and the case against, each line tied to a number |
| Business quality and industry | How steady the business is, and how it compares with its sector |
| Research priority | One score built on 70 of 100 points. The other 30 belong to engines that are not built |

## Run it

```bash
# API
cd backend
pip install -r requirements.txt
python scripts/build_dev_db.py          # only if data/eeip.db is missing
uvicorn app.main:app --reload

# web app, in a second terminal
cd frontend
npm install
npm run dev                             # http://localhost:5173
```

Tests: `cd backend && python -m pytest`

## What is not done

- Live data. `backend/scripts/validate_sources.py` tests which fields Yahoo Finance fills and whether the rupee amounts are in the
  right units. It has to pass before a real company goes in.
- Price risk, market trend and governance.
- `INDIA_10Y_GSEC` in `backend/app/config.py` is a placeholder rate.

The design rules are in [the architecture document](docs/EEIP_MASTER_ARCHITECTURE.md) and
[the interpretation spec](docs/EEIP_INTERPRET_SPEC_FINANCIAL.md).

For learning, not advice.

## Licence

The code is under the [MIT licence](LICENSE). Data and fonts made by others keep their own terms.
