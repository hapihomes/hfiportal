# Philippines HRIS (Employee Data): User Guide

Module: `ph_hr_employee` (Odoo 19.0, Community and Enterprise, depends on `hr` only)

## 1. What it adds

On the employee record it adds the Philippine data that payroll and BIR / SSS / PhilHealth / Pag-IBIG reports need:

| Item | Where it shows |
|---|---|
| First / Middle / Last name (BIR format) | Personal tab > Philippines |
| TIN | Personal tab > Philippines |
| SSS number | Personal tab > Philippines |
| PhilHealth number (PIN) | Personal tab > Philippines |
| Pag-IBIG number (MID) | Personal tab > Philippines |
| Minimum Wage Earner flag | Personal tab > Philippines |
| Substituted Filing flag | Personal tab > Philippines |
| Dependents list | Personal tab > Philippines > Dependents |

Marital status, number of dependent children, birthday and private address already exist in standard Odoo (Personal tab). They are not duplicated.

## 2. Before you start

1. The module must be installed (Apps > search "Philippines - HRIS").
2. You need the access right **Employees / Officer: Manage all employees** (or Administrator). Without it the Personal tab is hidden by Odoo.
3. The **Philippines section only appears when the employee's company has Philippines as its country.**
   - Check it under **Settings > Companies > your company > Country**.
   - Also check the **Company** field on the employee. In a multi-company database, the employee must belong to the PH company.

## 3. Fill in an employee

1. Go to **Employees** and open an employee (or click **New**).
2. Open the **Personal** tab.
3. **Standard fields first**: **Marital Status**, **Dependent Children**, **Birthday**, **Private address**, filled in as needed.
4. Scroll to the **Philippines** block and fill in:
   - **First Name / Middle Name / Last Name**: the legal name as it should print on BIR forms, for example `Juan` / `Reyes` / `Dela Cruz`. This is separate from the display name at the top of the form.
   - **SSS No.**: 10 digits.
   - **TIN**: 9 digits, or 12 with the branch code.
   - **PhilHealth No. (PIN)**: 12 digits.
   - **Pag-IBIG MID No.**: 12 digits.
5. Tick **Minimum Wage Earner** if the employee earns the statutory minimum wage. Payroll uses this later for tax exemption.
6. Leave **Substituted Filing** ticked (the default) if you, as the only employer for the year, file the annual return on the employee's behalf. Untick it if the employee files their own return, for example when they had more than one employer.
7. Click **Save**.

### Automatic formatting
You can type the numbers with or without dashes, spaces or other characters. On save they are formatted:

| Field | You type | Saved as |
|---|---|---|
| TIN | `123456789001` | `123-456-789-001` |
| TIN (no branch) | `123456789` | `123-456-789` |
| SSS | `1234567890` | `12-3456789-0` |
| PhilHealth | `123456789012` | `12-345678901-2` |
| Pag-IBIG | `123456789012` | `1234-5678-9012` |

### Validation
For employees of a Philippine company, a number with the wrong count of digits is rejected with a message such as "TIN of Juan Dela Cruz must have 9 or 12 digits." Fix the number and save again. Employees of companies in other countries are not validated.

## 3A. Move numbers from your old Studio fields

If your numbers are stored in Studio custom fields, the module copies them into its own fields:

| Studio field (old) | Module field (new) |
|---|---|
| `x_studio_tin_no` | TIN |
| `x_studio_sss_no` | SSS No. |
| `x_studio_phic_no` | PhilHealth No. (PIN) |
| `x_studio_hdmf_no` | Pag-IBIG MID No. |

**When it runs**
- Automatically when the module is installed or upgraded to version 19.0.1.1.0 or later.
- On demand: **Employees list > tick employees (or none) > Actions > "Import PH numbers from Studio fields"**. This needs the **Employees / Administrator** right. It always processes all employees, including archived ones, and ends with a message such as "12 employee(s) updated, 40 number(s) copied, 2 with an unexpected length".

**Rules**
- Only **empty** module fields are filled. It never overwrites a number already entered in the module, so you can run it again safely.
- Valid numbers are formatted (`123456789` becomes `123-456-789`).
- Numbers with the wrong digit count are copied **as typed** and counted in the message. They are not rejected, so the import never fails halfway. The next time you edit such an employee, Odoo asks you to fix the number.
- The Studio fields themselves are not changed or deleted.

**Check your data afterwards**
- If a Studio field is a number type, leading zeros are already lost in it (for example a TIN starting with 0). Check those employees by hand.
- Once you are happy, remove the old Studio fields from the employee form in Studio so the form doesn't show the same number twice.

## 4. Add dependents

1. On the employee, go to **Personal > Philippines > Dependents**.
2. Click **Add a line**.
3. Enter **Full Name**, choose **Relationship** (Spouse, Child, Parent, Sibling, Other) and the **Birthdate**. **Age** is calculated for you. **Note** is optional.
4. Save the employee. To remove a dependent, click the trash icon on the line.

This list is for your 201 file and reports. It does not change **Dependent Children** in the standard fields, so keep that number up to date if payroll or other apps use it.

## 5. Everyday tasks

| I want to… | Do this |
|---|---|
| Correct a wrong TIN | Edit the field and save. The change is recorded in the employee's chatter. |
| Re-run the Studio import | Employees list > Actions > "Import PH numbers from Studio fields". |
| Check who is a Minimum Wage Earner | Employees list > Filters > Custom Filter, then pick "Minimum Wage Earner" is set. |
| Find an employee by TIN | Use the search box with a custom filter on **TIN**. |
| Enter a number someone sent with dashes | Paste it as is. It is reformatted on save. |

## 6. Troubleshooting

| Problem | Cause and fix |
|---|---|
| No Philippines section on the Personal tab | The employee's company country is not Philippines, or you lack HR Officer access. See section 2. |
| "… must have N digits" on save | The number has the wrong digit count. Count the digits without dashes and correct it. |
| TIN is not formatted | It had an unexpected length (not 9 or 12), so it was left as typed. Fix it for the PH company, or it will be rejected. |
| Number shown twice (Studio field and module field) | Both exist. After the import, remove the old Studio field from the form in Studio. |
| Import says "Studio fields not found" | The field names differ from `x_studio_tin_no`, `x_studio_sss_no`, `x_studio_phic_no`, `x_studio_hdmf_no`. Check the technical names in Settings > Technical > Fields. |
| Personal tab not visible at all | Standard Odoo hides it from users without **Employees / Officer** rights. |

## 7. Coming next

Later phases will read this data: attendance rules (holidays, undertime, night differential), payroll tax computation using the Minimum Wage Earner flag, and the BIR 2316 and alphalist reports using the names, TIN and substituted-filing flag.
