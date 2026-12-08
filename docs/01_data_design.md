# Step 2: Data design

## Business question

What data do we have to work with, and can we trust it to tell us whether the matching works?

## Plan

1. Use **synthetic** data for a fictional company, so no real person's data is published.
2. Make it **messy in the same ways real Thai customer data is messy**, each mess tied to a real
   habit of the people who type it. Clean data would make the project trivial and the results
   meaningless.
3. Keep an **answer key** (which record is which real customer) so accuracy can be measured,
   not guessed.
4. Make it **reproducible**: a fixed random seed, so anyone gets the same files.

## What I did

[`data/generate.py`](../data/generate.py) creates 3,000 real customers, then writes each one into
some of the three systems the way that system's users would type it.

```bash
python data/generate.py
```

| Output | Rows | Purpose |
|---|---|---|
| `data/raw/erp_customers.csv` | 1,491 | Input |
| `data/raw/pos_members.csv` | 2,242 | Input |
| `data/raw/line_contacts.csv` | 1,500 | Input |
| `data/truth/customer_truth.csv` | 5,233 | Answer key: source record → real customer. **Evaluation only.** |
| `data/truth/customers_true.csv` | 3,000 | The real customers, as the company would like to know them |

Running the script twice gives byte-identical files (checked with `git diff`).

### Who is in which system

| System | Who gets in | Share of real customers |
|---|---|---|
| ERP | Businesses only (hardware stores, contractors) with a credit account | 75% of businesses |
| POS | Anyone who registers as a member at a branch counter | 70% |
| LINE OA | Anyone who follows the company's LINE account | 50% |

Of the 3,000 customers, **2,774 appear in at least one system**; the other 226 never registered
anywhere and cannot be found by any method.

### The mess, and the real-world habit behind each one

| Mess | Where | How often | Real-world cause |
|---|---|---|---|
| Legal prefixes and suffixes: `บจก.`, `หจก.`, `บริษัท … จำกัด`, `ร้าน…`, `(สาขา 2)` | ERP | most business names | Credit clerks type the registered company name |
| Owner's personal name instead of the shop name | POS | 40% of business members | At the counter, people give their own name |
| Typos (dropped, doubled or swapped letter) | ERP, POS | 10–12% of names | Fast typing on Thai keyboards |
| Extra or doubled spaces | POS | 10% | Copy-paste and hurried entry |
| Nickname or first name only (`เจ๊หมวย`, `Ann`) | LINE | ~50% of contacts | Customers choose their own LINE display name |
| Emoji in name (`… 🏗️`) | LINE | ~25% | Same |
| Phone in six formats: `0812345678`, `081-234-5678`, `+66812345678`, `+66 81 234 5678`, `812345678`, `081 2345678` | All | every phone | Different staff, and Excel dropping the leading 0 |
| Phone missing | ERP 6.5%, POS 5.1%, **LINE 49.6%** | | LINE followers only leave a phone if they fill the sign-up form |
| Tax ID with dashes (`1-2345-67890-12-3`) | ERP | 25% | Copied from printed documents |
| Tax ID missing | ERP 7.8% | | Not collected at account opening |
| Province spelled up to five ways: `กรุงเทพมหานคร`, `กรุงเทพฯ`, `กทม`, `กทม.`, `Bangkok`; nicknames like `โคราช`, `หาดใหญ่` | All | every province | No drop-down list; free text in Thai or English |
| Province missing | ERP 5.4%, POS 4.8%, LINE 34.2% | | Optional field |
| Same customer registered twice | ERP 46 customers, POS 142 customers | | Account opened again; member re-registered at another branch |

## Findings

- The data is hard in the right ways: the strongest keys (tax ID, phone) are often formatted
  differently or missing, and names are least reliable exactly where they are most needed (LINE).
- **LINE is the hardest system**: half its records have no phone and many names are nicknames.
  Some LINE records will be impossible to match with confidence. That is realistic and the plan
  must accept it rather than force matches.
- Duplicates exist **inside** systems too, so matching must run within each system as well as
  across them.
- The headline number the business reports today, 5,233 "customers", overstates the true 2,774 by
  about 89%.

## Decisions and trade-offs

- Keep the answer key in a separate `truth/` folder, never read by the pipeline code
  (decision log #4).
- Generate random tax IDs rather than valid check-digit ones: the project is about matching, not
  tax-ID validation, so validity checks would add work without changing the result (#6).
- Use a fixed seed and commit the generated CSVs so readers can open the data on GitHub without
  running anything (#7).

## Next step

Step 3: explore the raw files as if the answer key did not exist, measure each problem, and rank
them by how much they hurt matching.
