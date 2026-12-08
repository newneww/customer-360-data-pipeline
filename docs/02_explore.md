# Step 3: Explore the data

## Business question

How messy is the customer data, exactly, and which problems will hurt matching most?

## Plan

1. Look at the raw files **as the company would**: without the answer key in `data/truth/`.
2. Measure each field that could link records (phone, tax ID, province, name): how much is
   missing, and in how many forms it is written.
3. Check for duplicates inside each system and for customers shared between systems.
4. End with **one ranked list of issues**, each with a number and a planned fix. That list is the
   to-do list for Step 4.

## What I did

[`notebooks/01_explore.ipynb`](../notebooks/01_explore.ipynb): nine short sections, each
"question → code → what we see". Tables only; the results are saved in the notebook, so it can be
read on GitHub without running anything.

## Findings

**1. Phone, the main link between systems, is written six ways.** Every system mixes
`0812345678`, `081-234-5678`, `081 2345678`, `+66812345678`, `+66 81 234 5678` and `812345678`
(leading 0 lost, usually by Excel) in roughly equal shares. Compared as text, the same number does
not match itself. All six can be fixed by rule.

**2. LINE is the weak system.**

| % missing | ERP | POS | LINE |
|---|---|---|---|
| Phone | 6.5 | 5.1 | **49.6** |
| Province | 5.4 | 4.8 | **34.2** |
| Tax ID | 7.8 | n/a | n/a |

Half of LINE contacts have no phone, and 29 nicknames or first names (`Boss`, `Ann`, `ช่างเอก`)
are each shared by 10 or more contacts, covering 766 of 1,500 LINE rows. 259 LINE contacts (17%)
have only a name.

**3. Each system damages names in its own way.** ERP: two thirds carry legal prefixes or suffixes
(`บจก.`, `หจก.`, `บริษัท … จำกัด`) and 242 carry branch tags (`(สาขา2)`). POS: extra spaces in 1 of 10
names. LINE: emoji in a quarter of names.

**4. Province is written 39 ways for 13 provinces.** Bangkok alone appears as `กรุงเทพมหานคร`,
`กรุงเทพฯ`, `กทม`, `กทม.` and `Bangkok` in almost equal numbers.

**5. Duplicates exist inside systems.** After a rough phone clean, 39 phones repeat in the ERP
(37 tax IDs too) and 125 in the POS.

**6. The systems clearly share customers.** 907 phones appear in both ERP and POS; 219 in all three.
There are 2,586 distinct phones against 5,233 rows: a first, rough sign that the real number of
customers is about half of what the systems add up to.

### Ranked issue list (input to Step 4)

| # | Issue | Size | Impact on matching | Plan |
|---|---|---|---|---|
| 1 | Phone in 6 formats | every phone | **High** | Standardise to 10 digits starting with `0` |
| 2 | Phone missing | 956 rows, 744 of them LINE | **High** | Cannot fix; match on name + province |
| 3 | Shared nicknames | 29 names, 766 LINE rows | **High** (false merges) | Flag; never match on them alone |
| 4 | Legal prefixes/suffixes, branch tags | 978 + 242 ERP rows | **High** | Strip into a comparable `name_key` |
| 5 | Duplicates within a system | ~330 rows | **High** (inflates count) | Match within systems too |
| 6 | Tax ID with dashes | 327 ERP rows | Medium | Keep digits; require 13 |
| 7 | Province: 39 spellings | every province | Medium | Lookup table to official name |
| 8 | Emoji, extra spaces | ~620 rows | Low | Strip and collapse |
| 9 | Province missing | 702 rows | Low | Leave empty |
| 10 | Tax ID missing | 116 ERP rows | Low | Leave empty |

## Decisions and trade-offs

- Explored **without the answer key**, to see only what the company itself could see (decision log #8).
- Ranked issues by **impact on matching**, not by how many rows they touch: emoji affect more rows
  than tax-ID dashes but matter less (#9).
- Used a deliberately **rough** phone clean here, only to count; the real rule comes in Step 4 with
  tests (#10).
- Some LINE contacts with only a nickname will **never** be matched with confidence. This is
  accepted, in line with the precision-first target from Step 1.

## Next step

Step 4: turn issues 1, 4, 6, 7 and 8 into tested cleaning rules, and prepare `name_key` and a
common-name flag for the matching in Step 5.
