# BankCalc v4.0

A participatory finance (Islamic banking) instalment calculator built with **Flask** and vanilla JavaScript. The application computes monthly payments and generates a full amortisation schedule using the standard annuity formula, presented through a real-time, single-page UI with dark mode, side-by-side comparison, and print/PDF export.

> **Educational use only.** Results are indicative and do not constitute a binding financial offer. Always consult a licensed financial institution for real financing decisions.

---

## Features

| Feature | Details |
|---|---|
| **Real-time calculation** | Results update ~400 ms after the last keystroke — no submit required |
| **Amortisation schedule** | Full month-by-month table: principal share, profit share, remaining balance |
| **Side-by-side comparison** | Compare two financing scenarios (type, amount, term) simultaneously |
| **Cost breakdown bar** | Animated proportional bar showing principal vs total profit at a glance |
| **Dark mode** | Follows OS preference; persisted in `localStorage` |
| **Print / PDF export** | Browser print dialog with print-optimised CSS (form hidden, table expanded) |
| **Session persistence** | Form values survive a page refresh via `sessionStorage` |
| **Accessible** | ARIA labels, `role="alert"` errors, keyboard navigation, `prefers-reduced-motion` |
| **Responsive** | Two-column desktop layout collapses to single column on mobile |

---

## Project structure

```
bank4/
├── app.py                  # Flask application: routes + financial logic
├── templates/
│   ├── base.html           # Jinja2 base template (header, footer, theme toggle)
│   └── index.html          # Main calculator page (form + results + JS controller)
├── static/
│   └── css/
│       └── styles.css      # Full design system (tokens, layout, components, print)
├── requirements.txt
└── README.md
```

---

## Getting started

### Prerequisites

- Python 3.9 or later
- pip

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/your-username/bankcalc.git
cd bankcalc

# 2. Create and activate a virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate        # macOS / Linux
.venv\Scripts\activate           # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the development server
python app.py
```

Open [http://localhost:5000](http://localhost:5000) in your browser.

---

## API reference

### `GET /`

Returns the rendered calculator page. Passes the `FINANCING_TYPES` catalogue to Jinja2 for `<option>` generation and client-side constraint embedding via `data-*` attributes.

---

### `POST /calculate`

Validates inputs and returns a complete amortisation result.

**Request body** (JSON):

```json
{
  "financing_type": "1",
  "principal":      "500.000",
  "term":           "120"
}
```

| Field | Type | Description |
|---|---|---|
| `financing_type` | string | Key from the `FINANCING_TYPES` catalogue (`"1"` – `"4"`) |
| `principal` | string | Financing amount in Turkish locale format (dot thousands, comma decimal) |
| `term` | string / number | Repayment term in months |

**Success response** (HTTP 200):

```json
{
  "type_name":       "Konut Finansmanı",
  "profit_rate":     2.89,
  "principal":       500000.0,
  "term":            120,
  "monthly_payment": 14939.27,
  "total_payable":   1792712.50,
  "total_profit":    1292712.50,
  "schedule": [
    {
      "month":           1,
      "monthly_payment": 14939.27,
      "principal_share": 489.27,
      "profit_share":    14450.00,
      "remaining":       499510.73
    }
  ],
  "warning": null
}
```

**Error response** (HTTP 400):

```json
{ "error": "Amount must be between 100,000 and 10,000,000 TRY for Konut Finansmanı." }
```

---

## Financial calculation

The monthly instalment is computed using the standard **present-value annuity formula**:

```
PMT = P × [r(1+r)ⁿ] / [(1+r)ⁿ − 1]
```

where:
- `P` — principal (financing amount)
- `r` — monthly profit rate as a decimal (e.g. `0.0289` for 2.89 %)
- `n` — number of monthly instalments (term)

In Islamic participatory finance the profit rate replaces the conventional interest rate. The periodic payment formula is mathematically identical; only the contractual basis differs (profit-sharing agreement vs loan interest).

The amortisation schedule is then built iteratively:
- **Profit share** each month = remaining balance × `r`
- **Principal share** = fixed payment − profit share
- **Remaining balance** = previous balance − principal share

---

## Financing types (configurable)

All types and their constraints live in the `FINANCING_TYPES` dict at the top of `app.py`. To add or modify a type, edit that dictionary — no other file needs to change.

| ID | Name | Rate | Min (TRY) | Max (TRY) | Min term | Max term |
|---|---|---|---|---|---|---|
| 1 | Konut Finansmanı (Housing) | 2.89 % | 100,000 | 10,000,000 | 12 mo. | 240 mo. |
| 2 | Taşıt Finansmanı (Vehicle) | 3.49 % | 50,000 | 2,000,000 | 12 mo. | 60 mo. |
| 3 | İhtiyaç Finansmanı (Personal) | 3.99 % | 5,000 | 500,000 | 3 mo. | 36 mo. |
| 4 | Ticari Finansman (Commercial) | 2.45 % | 200,000 | 50,000,000 | 6 mo. | 120 mo. |

---

## Version history

| Version | Key changes |
|---|---|
| **v4.0** | AJAX real-time calculation · Full amortisation table · Compare mode · Cost breakdown bar · Dark mode · Print/PDF · sessionStorage · Jinja2 base template · ARIA accessibility · Responsive layout |
| v3.1 | Dynamic min/max hints per financing type via `data-*` attributes · Turkish locale input masking · `enforceNumericInput` · `limitInputValues` |
| v3.0 | CSS stylesheet integration · `container` / `results` / `error-message` div structure |
| v2.2 | Basic client-side validation (non-negative check) · `secili_tur_no` state persistence |
| v2.1 | Initial working form with server-side calculation · No validation or styling |

---

## Development notes

### Why `type="text"` for the amount input?

Turkish locale uses `.` as a thousands separator and `,` as a decimal separator. A `type="number"` input would reject `"1.250.000"` as invalid. Using `type="text"` with `inputmode="numeric"` gives us a numeric keyboard on mobile while letting us apply locale formatting freely.

### Debouncing

The AJAX calculation is debounced with a 400 ms delay (`scheduleCalculation` in `index.html`). This prevents a burst of requests while the user is still typing and gives a snappy feel without hammering the server.

### Print CSS

`@media print` in `styles.css` hides the form panel and force-expands the amortisation table wrapper (overriding the `hidden` attribute) so printed output always includes the full schedule.

---

## License

MIT — see `LICENSE` for details.
