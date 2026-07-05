"""
app.py — BankCalc v4.0 Flask Application
=========================================
A participatory finance (Islamic banking) installment calculator built with
Flask. The app exposes two routes:

    GET  /           → Renders the main calculator page.
    POST /calculate  → JSON API endpoint that validates inputs, computes the
                       amortisation schedule, and returns the full result set.

All financial logic is kept server-side so that the UI can call /calculate
via AJAX for real-time updates without a full page reload.

Note: Profit rates and loan limits used here are illustrative examples only.
      This tool is for educational purposes and does not constitute a real
      financial offer.
"""

from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

# ---------------------------------------------------------------------------
# Financing type catalogue
# ---------------------------------------------------------------------------
# Each key is the internal type ID sent by the HTML <select> element.
# Fields:
#   name        — Human-readable display label (Turkish, intentionally kept
#                 in the UI language for the end user).
#   profit_rate — Monthly profit rate as a percentage (e.g. 2.89 = 2.89 %).
#   min_amount  — Minimum principal the bank will finance (TRY).
#   max_amount  — Maximum principal the bank will finance (TRY).
#   min_term    — Minimum repayment term in months.
#   max_term    — Maximum repayment term in months.
# ---------------------------------------------------------------------------
FINANCING_TYPES = {
    "1": {
        "name": "Konut Finansmanı",       # Housing Finance
        "profit_rate": 2.89,
        "min_amount": 100_000,
        "max_amount": 10_000_000,
        "min_term": 12,
        "max_term": 240,
    },
    "2": {
        "name": "Taşıt Finansmanı",       # Vehicle Finance
        "profit_rate": 3.49,
        "min_amount": 50_000,
        "max_amount": 2_000_000,
        "min_term": 12,
        "max_term": 60,
    },
    "3": {
        "name": "İhtiyaç Finansmanı",     # Personal / Consumer Finance
        "profit_rate": 3.99,
        "min_amount": 5_000,
        "max_amount": 500_000,
        "min_term": 3,
        "max_term": 36,
    },
    "4": {
        "name": "Ticari Finansman",       # Commercial Finance
        "profit_rate": 2.45,
        "min_amount": 200_000,
        "max_amount": 50_000_000,
        "min_term": 6,
        "max_term": 120,
    },
}


# ---------------------------------------------------------------------------
# Financial calculation helpers
# ---------------------------------------------------------------------------

def calculate_amortisation(principal: float, monthly_rate_pct: float, term: int) -> tuple:
    """
    Build a full amortisation schedule using the standard annuity formula.

    Islamic participatory finance uses a pre-agreed profit share rather than
    compound interest. Mathematically the periodic payment formula is the same
    as a conventional equal-instalment loan, only the terminology differs
    (profit share vs interest). This function therefore uses the standard
    present-value annuity formula:

        PMT = P × [r(1+r)^n] / [(1+r)^n − 1]

    where:
        P — principal (loan amount)
        r — monthly profit rate as a decimal  (rate_pct / 100)
        n — number of monthly instalments (term)

    Parameters
    ----------
    principal : float
        The financed amount in TRY.
    monthly_rate_pct : float
        Monthly profit rate as a percentage value (e.g. 2.89 for 2.89 %).
    term : int
        Repayment term in months.

    Returns
    -------
    schedule : list[dict]
        One row per month containing:
            month           — instalment number (1-based)
            monthly_payment — fixed payment amount each month (TRY)
            principal_share — portion of the payment reducing the principal
            profit_share    — portion of the payment covering the profit
            remaining       — outstanding principal after this payment
    monthly_payment : float
        The fixed monthly instalment amount (TRY), rounded to 2 decimal places.
    total_payable : float
        Sum of all instalments (principal + total profit), rounded to 2 d.p.
    """
    r = monthly_rate_pct / 100  # convert percentage to decimal

    # Edge case: zero-profit financing (straight principal division)
    if r == 0:
        monthly_payment = principal / term
    else:
        monthly_payment = principal * (r * (1 + r) ** term) / ((1 + r) ** term - 1)

    schedule = []
    remaining = principal
    total_profit = 0.0

    for month in range(1, term + 1):
        profit_share = remaining * r                    # profit on outstanding balance
        principal_share = monthly_payment - profit_share  # balance reduction this month
        remaining -= principal_share
        total_profit += profit_share

        # Clamp floating-point rounding errors on the final instalment
        if remaining < 0.01:
            remaining = 0.0

        schedule.append({
            "month": month,
            "monthly_payment": round(monthly_payment, 2),
            "principal_share": round(principal_share, 2),
            "profit_share": round(profit_share, 2),
            "remaining": round(remaining, 2),
        })

    total_payable = round(principal + total_profit, 2)
    return schedule, round(monthly_payment, 2), total_payable


def parse_turkish_number(raw: str) -> float:
    """
    Convert a Turkish-locale formatted number string to a Python float.

    In the Turkish locale the thousands separator is '.' and the decimal
    separator is ','.  For example:  "1.250.000,50"  →  1250000.5

    Parameters
    ----------
    raw : str
        Number string as received from the HTML input (may include '.' and ',').

    Returns
    -------
    float
        The parsed numeric value.

    Raises
    ------
    ValueError
        If the string cannot be converted to a float after stripping separators.
    """
    # Remove thousand-separator dots, then replace decimal comma with dot
    normalised = str(raw).replace(".", "").replace(",", ".")
    return float(normalised)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/", methods=["GET"])
def index():
    """
    Render the main calculator page.

    Passes the FINANCING_TYPES catalogue to the template so that Jinja2 can
    populate the <select> element and embed the type constraints as data-*
    attributes for client-side hint updates.
    """
    return render_template("index.html", financing_types=FINANCING_TYPES)


@app.route("/calculate", methods=["POST"])
def calculate():
    """
    JSON API endpoint — validate inputs and return the amortisation result.

    Expected request body (JSON)
    ----------------------------
    {
        "financing_type": "1",       // ID key from FINANCING_TYPES
        "principal":      "500.000", // Turkish-formatted number string (TRY)
        "term":           "120"      // Number of months as a string or int
    }

    Successful response (HTTP 200)
    ------------------------------
    {
        "type_name":    "Konut Finansmanı",
        "profit_rate":  2.89,
        "principal":    500000.0,
        "term":         120,
        "monthly_payment": 14939.27,
        "total_payable":   1792712.5,
        "total_profit":    1292712.5,
        "schedule": [
            { "month": 1, "monthly_payment": 14939.27,
              "principal_share": 489.27, "profit_share": 14450.0,
              "remaining": 499510.73 },
            ...
        ],
        "warning": null    // or a string if a business rule triggers a notice
    }

    Error response (HTTP 400)
    -------------------------
    { "error": "<human-readable message>" }
    """
    data = request.get_json(silent=True) or {}

    type_id   = data.get("financing_type")
    principal_raw = data.get("principal", "0")
    term_raw      = data.get("term", "0")

    # ── Parse & type-coerce the inputs ──────────────────────────────────────
    try:
        principal = parse_turkish_number(principal_raw)
        term = int(term_raw)
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid input values. Please enter numeric amounts."}), 400

    # ── Look up the financing type ───────────────────────────────────────────
    ftype = FINANCING_TYPES.get(type_id)
    if not ftype:
        return jsonify({"error": "Unknown financing type."}), 400

    # ── Validate principal against type-specific limits ──────────────────────
    if not (ftype["min_amount"] <= principal <= ftype["max_amount"]):
        return jsonify({
            "error": (
                f"Amount must be between "
                f"{ftype['min_amount']:,.0f} and {ftype['max_amount']:,.0f} TRY "
                f"for {ftype['name']}."
            )
        }), 400

    # ── Validate term against type-specific limits ───────────────────────────
    if not (ftype["min_term"] <= term <= ftype["max_term"]):
        return jsonify({
            "error": (
                f"Term must be between {ftype['min_term']} and "
                f"{ftype['max_term']} months for {ftype['name']}."
            )
        }), 400

    # ── Run the amortisation calculation ────────────────────────────────────
    schedule, monthly_payment, total_payable = calculate_amortisation(
        principal, ftype["profit_rate"], term
    )

    # ── Business-rule warnings ───────────────────────────────────────────────
    # Example: large housing finance applications may require branch visit
    warning = None
    if type_id == "1" and principal > 5_000_000:
        warning = (
            "Financing amounts above 5,000,000 TRY may require an in-branch "
            "application. Please contact your nearest branch."
        )

    return jsonify({
        "type_name":       ftype["name"],
        "profit_rate":     ftype["profit_rate"],
        "principal":       principal,
        "term":            term,
        "monthly_payment": monthly_payment,
        "total_payable":   total_payable,
        "total_profit":    round(total_payable - principal, 2),
        "schedule":        schedule,
        "warning":         warning,
    })


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # debug=True enables the Werkzeug reloader and interactive debugger.
    # Never run with debug=True in production.
    app.run(debug=True)
