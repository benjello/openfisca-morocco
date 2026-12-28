# Impôt sur les sociétés (IS) et cotisation minimale (CM)

The package models the corporate income tax and the minimum contribution on
the `Company` entity for annual periods from **2007-01-01** under CGI articles
19 and 144. The parameter tree encodes the statutory rate history from the
2007 finance law (LF n° 43-06) through the 2023–2026 convergence trajectory.

## IS rates

### 2007–2022 schedule

| Period | General schedule | Financial establishments |
|---|---|---|
| 2007 | 35 % flat | 39.6 % |
| 2008–2010 | 30 % flat | 37 % |
| 2011–2012 | 30 %; **15 %** if turnover ≤ 3,000,000 DH excl. VAT | 37 % |
| 2013–2015 | 30 %; **10 %** if fiscal profit ≤ 300,000 DH | 37 % |
| 2016–2017 | Proportional on total profit: 10 % (≤ 300,000), 20 % (≤ 1,000,000), 30 % (≤ 5,000,000), 31 % (> 5,000,000) | 37 % |
| 2018 | Progressive by tranche: 10 % (≤ 300,000), 20 % (≤ 1,000,000), 31 % (> 1,000,000) | 37 % |
| 2019 | Progressive by tranche: 10 %, 17.5 %, 31 % | 37 % |
| 2020–2021 | Progressive by tranche: 10 %, 20 %, 31 % | 37 % |
| 2022 | Proportional on total profit: 10 % (≤ 300,000), 20 % (≤ 1,000,000), 31 % (> 1,000,000) | 37 % |

Financial establishments (credit institutions, Bank Al-Maghrib, CDG and
insurance/reinsurance companies) keep the financial rate throughout. For the
progressive years 2018–2021, `taux_is_applique` reports the effective average
rate so that `is_theorique = bénéfice × taux_is_applique` remains coherent.

Sector-specific and temporary IS rates are **not modelled**: the 17.5 % sector
list (2008–2019), the 8.75 % export free-zone rate, the 10 % offshore/CFC rate,
the 2019 listed-sector top rate, the 2020–2021 listed-sector 20 % and
industrial 28 % rates, and the 2022 listed-sector and industrial 26 % rates.
They can be added later through explicit activity inputs rather than guessed.

### 2023–2026 convergence trajectory

The table below gives the **2026** step of the 2023–2026 convergence
trajectory; the parameter tree encodes the dated intermediate rates for each
band.

| Situation | Rate |
|---|---|
| Net profit below 100,000,000 DH, and the profit has stayed below that threshold for three consecutive years | **20 %** |
| Net profit **≥ 100,000,000 DH** | **35 %** |
| Credit institutions, Bank Al-Maghrib, CDG, insurance/reinsurance | **40 %** |

The 35 % rate is subject to the exclusions of art. 19-I-B: Casablanca Finance
City service companies, industrial acceleration zones, and companies bound by
an investment convention of at least 1.5 billion DH. The model exposes
`exclusion_taux_35`; the caller asserts the exclusion.

From fiscal years opening on or after **2026-01-01** (LF n° 50-25 pour 2026,
art. 7-I and IV-4, BO n° 7465 bis pp. 3832 & 3841), microfinance institutions
incorporated as *sociétés anonymes* benefiting from the transfer of assets and
liabilities of microfinance associations are excluded from the 40 % financial
rate for their first five consecutive operating fiscal years (falling back to
the general 20 % / 35 % schedule). The model exposes
`exclusion_taux_financier_microfinance`; it is gated by
`impot_societes.taux.exclusion_microfinance_en_vigueur` so it has no effect
before 2026.

The 100,000,000 DH threshold belongs to the 2023+ convergence regime:
`benefice_atteint_100m` is `False` before 2023.

The three-year condition is exposed as `benefice_sous_seuil_trois_ans`
(default `True`). The model does not inspect prior years: the years **after** a
crossing must set it to `False` for three consecutive exercises, which applies
35 % even below 100,000,000 DH.

The threshold itself is exposed as `benefice_atteint_100m`. It must not be
forced to `False` at or above the statutory 100,000,000 DH threshold; it exists
to correct the float32 rounding just below it. OpenFisca stores
money as float32, whose granularity at 100,000,000 DH is about 8 DH; the flag
defaults to the rounded comparison and can be set explicitly for a profit within
a few dirhams of the threshold. The same float32 quantization applies to the
amounts.

## Cotisation minimale

The base is the turnover plus other operating, financial and subsidy products
(`chiffre_affaires_annuel` + `produits_accessoires_financiers`), excluding VAT.

### Rate history

| Period | Normal rate | Reduced rate | Minimum for companies |
|---|---|---|---|
| 2007–2013 | 0.50 % | 0.25 % | 1,500 DH |
| 2014–2018 | 0.50 % | 0.25 % | 3,000 DH |
| 2019 | 0.75 % | 0.25 % (medicines added to the list) | 3,000 DH |
| 2020–2021 | 0.50 %; 0.60 % if current result before depreciation declared negative for two consecutive exercises beyond the exemption period | 0.25 % | 3,000 DH |
| 2022 | 0.50 %; 0.40 % if current result before depreciation declared positive; 0.60 % if negative for two consecutive exercises | 0.25 % | 3,000 DH |
| 2023–2026 | 0.25 % | 0.15 % | 3,000 DH |

The reduced rate applies to sales of fuel, gas, butter, oil, sugar, flour,
water, electricity and medicines, by commercial companies. Medicines were added
to the list in 2019; the model does not split the input by product history, so
callers should pass zero reduced turnover for medicines before 2019.

`chiffre_affaires_produits_taux_reduit` is the part of turnover eligible for
the reduced rate; it is clipped to the total turnover. `exonere_cotisation_minimale`
lets the caller assert the 36-month start-up exemption (capped at 60 months from
incorporation); the dates themselves are not inputs.

The 2020–2022 modulations are driven by two narrowly scoped boolean inputs,
both defaulting to `False` (base 0.50 %):

- `resultat_courant_hors_amortissement_negatif_deux_exercices` raises the
  normal rate to 0.60 % in 2020–2022;
- `resultat_courant_hors_amortissement_positif` lowers the normal rate to
  0.40 % in 2022 only.

The flags are expected to be mutually exclusive; if both are supplied in 2022
the 0.60 % increase takes precedence. Neither flag has an effect outside
2020–2022.

The 6 % (4 % since 2023) rate for professional/agricultural income subject to
IR (CGI arts. 89-I-12° and 91-VI-1°) does not apply to `Company` and is not
modelled here.

## Liquidation

```
is_du_brut    = max(is_theorique, cotisation_minimale)
is_net_a_payer = max(0, is_du_brut − max(credit_impot, 0))
```

`benefice_fiscal` is an input: the model does not reconstruct the fiscal profit
from accounting. A negative profit produces zero IS but the CM floor still
applies unless the company is exempted.

The credit is subtracted from `is_du_brut` (the higher of IS and CM), so it can
reduce the amount below the CM floor; the floor applies before credits. This
follows the issue's liquidation formula and is a deliberate modelling choice,
not a statement that every credit is legally imputable against the CM.

## Variables

Inputs: `benefice_fiscal`, `chiffre_affaires_annuel`,
`produits_accessoires_financiers`, `chiffre_affaires_produits_taux_reduit`,
`est_etablissement_financier`, `exclusion_taux_financier_microfinance`,
`benefice_sous_seuil_trois_ans`, `exclusion_taux_35`,
`exonere_cotisation_minimale`,
`resultat_courant_hors_amortissement_negatif_deux_exercices`,
`resultat_courant_hors_amortissement_positif`, `credit_impot`.

Outputs: `taux_is_applique`, `is_theorique`, `base_cotisation_minimale`,
`cotisation_minimale`, `is_du_brut`, `is_net_a_payer`; `benefice_atteint_100m`
is derived and overridable.

## What is not modelled

Current-law scope and computation gaps are tracked in #261.

- reconstruction of the fiscal profit from accounting (depreciation, provisions,
  loss carry-forwards, tax credits' eligibility);
- temporary and sector-specific IS rates (17.5 % sector list, export free-zone
  8.75 %, offshore/CFC 10 %, 2019 listed-sector top rate, 2020–2021 listed and
  industrial rates, 2022 listed and industrial 26 % rates);
- the five-year operating-period clock for the microfinance SA exclusion
  (`exclusion_taux_financier_microfinance` is asserted by the caller because
  the first operating fiscal year is not an input);
- the art. 19-I-B final-paragraph carve-out for a threshold crossing caused by
  non-current asset-disposal gains (the `benefice_sous_seuil_trois_ans` flag can
  express it, but the prior-year rule is not computed);
- the 8 % forfaitary rate of art. 19-III-A for non-resident contractors awarded
  works, construction or assembly contracts, and the art. 144-I-A exclusion of
  companies taxed under that forfait;
- art. 144-I-C-1° (public-service concessionaires are excluded from the 36-month
  CM exemption) and art. 144-I-C-3° (temporary cessation waives only the 3,000 DH
  minimum); the `exonere_cotisation_minimale` flag is a caller assertion;
- the product-list history of the reduced CM rate (medicines added in 2019);
- the CM modulation booleans 2020–2022 are caller assertions (the model does
  not reconstruct prior-year current results);
- carry-forward or refund of excess credits (they are floored at zero);
- the 4 % (6 % before 2023) CM rate for IR professions (the `Company` entity is
  outside its scope);
- the 36/60-month CM exemption dates (the caller asserts the exemption);
- the three-year condition and the 35 % exclusions are caller assertions, not
  prior-year computations;
- the CM instalments and the IS withholding/instalment schedule;
- negative turnover/products are clamped to zero component by component, so a
  negative component cannot offset a positive one.

## Sources

- [Loi de finances n° 43-06 pour 2007, BO 5487 bis](https://www.sgg.gov.ma/BO/bo_fr/2007/bo_5487-bis_fr.pdf)
  (CGI art. 19 p. 19 and art. 144-I-D p. 69 — 35 % / 39.6 %, CM 0.50 % /
  0.25 %, 1,500 DH floor)
- [Loi de finances n° 38-07 pour 2008, BO 5591 bis](https://www.sgg.gov.ma/BO/bo_fr/2007/bo_5591-bis_fr.pdf#page=7)
  (art. 19 p. 1751 — 30 % / 37 %)
- [Loi de finances n° 43-10 pour 2011, BO 5904 bis](https://www.sgg.gov.ma/BO/bo_fr/2010/bo_5904_fr.pdf#page=14)
  (art. 19-II-D p. 2168 — 15 % if CA ≤ 3,000,000 DH HT; [art. II-2 dates
  d'effet p. 2175](https://www.sgg.gov.ma/BO/bo_fr/2010/bo_5904_fr.pdf#page=21))
- [Loi de finances n° 115-12 pour 2013, BO 6113 bis](https://www.sgg.gov.ma/BO/bo_fr/2012/BO_6113-bis_fr.pdf#page=61)
  (art. 19-II-B p. 3023 — 10 % if bénéfice ≤ 300,000 DH; [art. IV-2 p.
  3034](https://www.sgg.gov.ma/BO/bo_fr/2012/BO_6113-bis_fr.pdf#page=72))
- [Loi de finances n° 110-13 pour 2014, BO 6217 bis](https://www.sgg.gov.ma/BO/bo_fr/2013/BO_6217-bis_Fr.pdf#page=11)
  (art. 144-I-D p. 2903 — 3,000 DH CM floor)
- [Loi de finances n° 70-15 pour 2016, BO 6423 bis](https://www.sgg.gov.ma/BO/bo_fr/2015/BO_6423-bis_Fr.pdf#page=7)
  (art. 19 p. 4831 — proportional 10/20/30/31 %; [art. IV-2 p.
  4847](https://www.sgg.gov.ma/BO/bo_fr/2015/BO_6423-bis_Fr.pdf#page=23))
- [Loi de finances n° 68-17 pour 2018, BO 6633 bis](https://www.sgg.gov.ma/BO/bo_fr/2017/BO_6633-bis_Fr.pdf#page=12)
  (art. 19-I-A p. 1464 — progressive 10/20/31 %; [art. III-5 p.
  1484](https://www.sgg.gov.ma/BO/bo_fr/2017/BO_6633-bis_Fr.pdf#page=32))
- [Loi de finances n° 80-18 pour 2019, BO 6736 bis](https://www.sgg.gov.ma/BO/bo_fr/2018/BO_6736-bis_Fr.pdf#page=17)
  (art. 7-I p. 1968, art. 19 p. 1970, art. 144-I-D p. 1975 — 17.5 % middle
  IS rate, CM 0.75 %, medicines added to reduced list)
- [Loi de finances n° 70-19 pour 2020, BO 6838 bis](https://www.sgg.gov.ma/BO/bo_fr/2019/BO_6838-bis_Fr.pdf#page=10)
  (art. 19 p. 2404, art. 144-I-D p. 2411 — IS 10/20/31 %, CM 0.50 % and 0.60 %
  malus; [effect pp. 2419–2420](https://www.sgg.gov.ma/BO/bo_fr/2019/BO_6838-bis_Fr.pdf#page=25))
- [Loi de finances n° 76-21 pour 2022, BO 7049 bis](https://www.sgg.gov.ma/BO/bo_fr/2021/BO_7049-bis_Fr.pdf#page=14)
  (art. 6-I and 19-I-A p. 2618 — proportional 10/20/31 %; [art. 144-I-D p.
  2620](https://www.sgg.gov.ma/BO/bo_fr/2021/BO_7049-bis_Fr.pdf#page=16) —
  CM 0.40 % bonus / 0.60 % malus; [art. V-1/V-4 p.
  2629](https://www.sgg.gov.ma/BO/bo_fr/2021/BO_7049-bis_Fr.pdf#page=25))
- [Loi de finances n° 50-22 pour 2023, BO 7154 bis](https://www.sgg.gov.ma/BO/FR/2873/2022/BO_7154-bis_Fr.pdf#page=27)
  (20 % / 35 % / 40 %, 100,000,000 DH threshold, art. 247-XXXVII-A pp.
  2164–2165, and 0.25 % / 0.15 % CM rates)
- [Loi de finances n° 50-25 pour 2026, BO 7465 bis](https://www.sgg.gov.ma/BO/FR/2873/2025/BO_7465-bis_fr.pdf#page=24)
  (art. 7-I & IV-4, pp. 3832 & 3841 — five-year microfinance SA exclusion from
  the 40 % rate from 2026-01-01)

The 2012, 2014, 2015, 2017 and 2021 finance laws did not change the general IS
or CM rates.
