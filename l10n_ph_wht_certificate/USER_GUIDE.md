# BIR 2307 / 2306 Withholding Certificates: User Guide

Module: `l10n_ph_wht_certificate` (Odoo 19.0, Community and Enterprise)

> **Status: Phase 2.** You can generate and review certificates. PDF printing, emailing to the vendor, the smart button on the bill and chatter attachments come in later phases.

## 1. What it does

When you pay a vendor and withhold tax, BIR requires you to give the vendor a certificate:

| Form | Name | Used for |
|---|---|---|
| **2307** | Certificate of Creditable Tax Withheld at Source | Expanded withholding tax (ATC `WI…` / `WC…`) and creditable business tax |
| **2306** | Certificate of Final Tax Withheld at Source | Final withholding taxes (for example `WV010`, `WV020`, `WC230`) |

The module builds one certificate **per vendor, per quarter, per form** from your posted vendor bills, grouped by ATC code, with the income payments split into the three months of the quarter.

## 2. One-time setup

### 2.1 Taxes need an ATC code
Open **Accounting > Configuration > Taxes**, open a withholding tax, go to the **Philippines** tab.

- **Philippines ATC**: for example `WC516`. Provided by `l10n_ph` for the standard taxes.
- **Withholding Certificate**: which form the tax is reported on (2307 or 2306). Filled in automatically from the ATC.
- **Certificate Section**: for 2307 only, the table of the form (Expanded Withholding Tax, or Business Tax).

You only need to touch the last two when the default is wrong, or when a tax has an ATC the module does not know. Those stay **empty** and are **skipped**. Common case: `WV080` and `WV100` default to 2306.

> A tax with an empty "Withholding Certificate" never appears on any certificate.

### 2.2 Vendor and company data
Certificates print the TIN and branch code, so fill these in:
- **Vendors**: TIN (`vat`), Branch Code, and First / Middle / Last name for individuals.
- **Your company**: TIN, Branch Code, RDO.

### 2.3 Who can use it
- **Accounting / Billing**: can read, create and edit certificates.
- **Accounting / Billing Manager**: also can delete.

## 3. Generating certificates

Only **posted** vendor bills and vendor credit notes count. Draft and cancelled documents are ignored. A certificate is always rebuilt from **all** posted bills of that vendor in that quarter, so you can run it again at any time without creating duplicates.

### Option A: from one vendor bill
1. Open a posted vendor bill that has a withholding tax.
2. Click **BIR 2307 / 2306 Certificate** in the header.
3. The certificate for that vendor and quarter opens (or is updated).

If the bill has both a 2307 tax and a 2306 tax, two certificates are produced and a list opens.

### Option B: from several bills (batch)
1. Go to **Accounting > Vendors > Bills**.
2. Tick the bills.
3. Open **Actions** and choose **BIR 2307 / 2306 Certificate**.
4. You get one certificate per vendor, quarter and form.

### Option C: the whole period (wizard)
1. Go to **Accounting > Vendors > Generate Certificates**.
2. Choose **Year** and **Quarter**.
3. Choose **Certificates**: both, 2307 only, or 2306 only.
4. Optionally pick **Vendors**. Leave empty for all vendors.
5. Click **Generate**. The list of certificates opens.

If no posted bill exists in the period, or none carries a certified tax, you get a message explaining why.

## 4. Reading a certificate

Open **Accounting > Vendors > Withholding Certificates**.

- **Number**: for example `2307/2026/Q2/0001`. Numbering restarts every quarter.
- **Payee** is the vendor. **Payor** is your company.
- **Year / Quarter**, with the **From / To** dates computed.
- **Income Payments** tab, one line per ATC:
  - **Section**: for 2307, the table on the form.
  - **ATC** and **Nature of Income Payment** (the tax description).
  - **1st / 2nd / 3rd Month**: the income payment by the bill's invoice date.
  - **Total** and **Tax Withheld**.
- **Source Bills** tab: the bills used. Click the **Bills** button to open them.
- Totals at the bottom: **Total Income Payment** and **Total Tax Withheld**.

### How the numbers are computed
- Income payment = the taxable base of the bill line for that tax, in company currency. If the withholding tax is applied on top of VAT (`is_base_affected`), the base includes VAT, exactly like the standard `l10n_ph` XLS export.
- Tax withheld = the tax amount, using the rate set on the tax. No rates are hard-coded.
- **Credit notes are subtracted.** A 1,000 bill and a 400 credit note in the same month give 600.
- The month comes from the bill's **Bill Date**.

## 5. Status flow

`Draft` → `Generated` → `Sent` (and `Cancelled`)

| Button | What it does |
|---|---|
| **Generate** | Rebuilds the lines from the posted bills of that vendor and quarter. It asks first, because it **replaces any lines you typed by hand**. Hidden once the certificate is sent or cancelled. |
| **Cancel** | Cancels the certificate. A new one can then be generated for the same vendor, quarter and form. |
| **Reset to Draft** | Reopens a cancelled certificate. |

Certificates created by the generator start in **Generated**. A **Sent** certificate cannot be regenerated: cancel it and reset it to draft first.

## 6. Extra fields on the certificate

On the **Signatures / Other** tab:
- **Date Signed (Payor / Payee)**.
- For 2306 only: **ICR No.** (alien payees) and **Substituted Filing** (prints the VAT / percentage-tax declaration block).

## 7. Searching and reporting
In the certificate list use the filters **BIR 2307 / 2306**, **Q1–Q4** and the **status** filters. Group by **Vendor**, **Type**, **Year**, **Quarter** or **Status**. The list shows running totals of income payments and tax withheld.

## 8. Troubleshooting

| Message / symptom | Cause and fix |
|---|---|
| "Only posted vendor bills and vendor credit notes can be used…" | The selected documents are drafts, cancelled, or not vendor documents. Post them first. |
| "No withholding certificate could be generated: none of the bills carries a tax with an ATC code classified…" | The bill's taxes have no ATC, or their **Withholding Certificate** field is empty. Fix it on the tax (section 2.1). |
| "Certificate … has already been sent…" | Cancel the sent certificate, reset it to draft, then generate again. |
| The button is not shown on the bill | The bill is not posted, is not a vendor bill / credit note, or no tax on it is certified. |
| An ATC is missing from the certificate | Its tax has an empty **Withholding Certificate**, or the tax is a *group of taxes*. |
| Duplicate certificate error | Only one non-cancelled certificate is allowed per company, vendor, form, year and quarter. Open the existing one. |

## 9. Known limitations (current version)

- **Group-of-taxes withholding** (for example the FWVAT taxes `WV080` / `WV100`) is not reported: the ATC is on the parent tax and the child taxes carry none. The standard `l10n_ph` XLS export has the same gap.
- **Taxes withheld on payment** (withholding registered at payment time rather than on the bill) are not included. Only taxes on the vendor bill lines are.
- Only **vendor bills and vendor credit notes** are used, never sales documents.
- The month split uses the bill date, not the payment date.
- Printing, emailing and chatter attachments are not available yet.
