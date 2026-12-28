# Impôt sur les sociétés (IS) et cotisation minimale (CM)

The package models the corporate income tax and the minimum contribution on
the `Company` entity for annual periods from **2007-01-01** under CGI articles
9, 16, 19 and 144. The parameter tree encodes the statutory rate history from
the 2007 finance law (LF n° 43-06) through the 2023–2026 convergence
trajectory.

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
an investment convention of at least 1.5 billion DH. Each ground is exposed as
a narrow boolean input (`exclusion_taux_35_cfc_service`,
`exclusion_taux_35_zone_acceleration_industrielle`,
`exclusion_taux_35_convention_investissement`); the aggregate
`exclusion_taux_35` is their computed OR and remains overridable, so callers
asserting compliance with the convention conditions (amount, five-year
commitment, tangible fixed assets retained ten years, annual statement, copy of
the convention attached to the first return, exclusions of public
establishments/enterprises and subsidiaries) can supply either the narrow flag
or the aggregate.

From fiscal years opening on or after **2026-01-01** (LF n° 50-25 pour 2026,
art. 7-I and IV-4, BO n° 7465 bis pp. 3832 & 3841), microfinance institutions
incorporated as *sociétés anonymes* benefiting from the transfer of assets and
liabilities of microfinance associations are excluded from the 40 % financial
rate for their first five consecutive operating fiscal years (falling back to
the general 20 % / 35 % schedule). The model exposes the qualifying status
`est_institution_microfinance_sa_apport` and computes
`exclusion_taux_financier_microfinance` from `date_debut_exploitation` over the
five calendar exercises starting with the year of first exploitation. The
computed flag is gated by
`impot_societes.taux.exclusion_microfinance_en_vigueur` and
`impot_societes.taux.duree_exclusion_microfinance`, and remains overridable.
The exercise count is by calendar year and is not prorated for non-calendar
fiscal years; the qualifying status is a caller assertion. The exclusion only
changes the rate when `est_etablissement_financier` is also true; otherwise the
general schedule already applies.

The 100,000,000 DH threshold belongs to the 2023+ convergence regime:
`benefice_atteint_100m` is `False` before 2023. It must not be forced to
`False` at or above the statutory 100,000,000 DH threshold; it exists to
correct the float32 rounding just below it. OpenFisca stores money as float32,
whose granularity at 100,000,000 DH is about 8 DH; the flag defaults to the
rounded comparison and can be set explicitly for a profit within a few dirhams
of the threshold. The same float32 quantization applies to the amounts.

The three-year condition is exposed as `benefice_sous_seuil_trois_ans`
(default `True`). The model does not inspect prior years: the years **after** a
crossing must set it to `False` for three consecutive exercises, which applies
35 % even below 100,000,000 DH.

LF n° 55-23 pour 2024 (art. 1-I and art. 19-I-B, BO n° 7259 bis p. 2928,
effective from 2024-01-01) excludes from that three-year condition a threshold
crossing due to non-current disposal or withdrawal gains of art. 9-I-C-1°. The
model exposes the included-gain input
`produits_non_courants_cession_immobilisations_art_9_ic1` and the arithmetic
indicator `franchissement_seuil_100m_par_produits_cession_non_courants` (false
before 2024). The indicator compares the stored float32 amounts, so a value
within a few dirhams of the threshold should be checked or overridden by the
caller. The rate consequence of the indicator is **not wired** pending
confirmation of the exact rate treatment from the consolidated article; the
caller can override `benefice_atteint_100m = False` to express the carve-out.
Note that `benefice_sous_seuil_trois_ans` does not override
`benefice_atteint_100m = True` in the current formula.

### Article 16 forfait (non-resident contractors)

Non-resident companies awarded works, construction or assembly contracts may
opt for the art. 16 forfait, taxed at **8 %** of the VAT-exclusive contract
amount under art. 19-III-A (including incorporated materials and equipment for
turnkey contracts). The rate parameter `taux_forfaitaire_art_16` is 8 % from
2007-01-01; the 2007–2026 continuity of art. 19-III-A was verified against the
*Bulletin officiel*.

The opt-in and the contract amount are explicit inputs:
`option_imposition_forfaitaire_art_16` (default `False`) and
`montant_marches_art_16_ht` (clamped to zero). When the option is selected,
`taux_is_applique` returns 8 %, `is_theorique` is 8 % of the contract amount
(the ordinary profit base is ignored), and `cotisation_minimale` is zero under
the art. 144-I-A exclusion. The forfait branch takes precedence over every
historical schedule. Selecting the option while leaving
`montant_marches_art_16_ht` at its default `0` yields a zero IS and zero CM by
construction, so callers must supply the contract amount. The payment-at-source
mechanics of art. 19-III-A are not modelled.

## Cotisation minimale

The base is the turnover plus other operating, financial and subsidy products
(`chiffre_affaires_annuel` + `produits_accessoires_financiers`), excluding VAT.
This is an approximation of the detailed art. 144-I-B product list (operating
and financial products, operating subsidies and certain non-current products);
the caller supplies the aggregated components.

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
the reduced rate; it is clipped to the total turnover.

### Start-up exemption (art. 144-I-C-1°)

Companies other than public-service concessionaires are exempt from the CM for
the 36 first months following the start-of-exploitation date, with the
exemption ending at the latest after the 60 first months following the date of
incorporation. The model exposes:

- `date_constitution_societe` and `date_debut_exploitation` (`ETERNITY` date
  inputs, default `1970-01-01`: no exemption is opened until a real date is
  supplied);
- `est_concessionnaire_service_public` (boolean, default `False`);
- parameters `duree_exoneration_debut_exploitation_mois` (36) and
  `plafond_exoneration_depuis_constitution_mois` (60), both dated 2007-01-01.

`exonere_cotisation_minimale` is computed from those inputs (calendar-month
index comparison at `period.start`, day-of-month ignored) and remains
overridable for a caller assertion where the administrative treatment differs.
A fiscal year straddling the 36- or 60-month boundary is not prorated; the
exemption is tested for the exercise as a whole at `period.start`.

### Temporary cessation (art. 144-I-C-3° and art. 150 bis)

`declaration_cessation_temporaire_art_150_bis` (boolean, default `False`)
asserts that a valid temporary-cessation declaration was filed for the
exercise. The provision applies to exercises opened from 2018-01-01 and is
ignored before that date. It waives only the minimum of the CM: the
turnover-based CM remains due (zero if there is no turnover), and the full
start-up exemption still returns zero. The caller is responsible for the art. 150 bis conditions (two
exercises, renewable once; filing deadline; resumption within one month;
IS/IR returns still due; the VAT prior-turnover declaration and payment are not
modelled).

### 2020–2022 modulations

The 2020–2022 modulations are driven by two narrowly scoped boolean inputs,
both defaulting to `False` (base 0.50 %):

- `resultat_courant_hors_amortissement_negatif_deux_exercices` raises the
  normal rate to 0.60 % in 2020–2022;
- `resultat_courant_hors_amortissement_positif` lowers the normal rate to
  0.40 % in 2022 only.

The flags are expected to be mutually exclusive; if both are supplied in 2022
the 0.60 % increase takes precedence. Neither flag has an effect outside
2020–2022.

### IR liberal professions

The 6 % (4 % since 2023) CM rate for professional/agricultural income subject
to IR (CGI arts. 89-I-12° and 91-VI-1°) applies on the `Person` entity, not on
`Company`. It is modelled under the IR professional regimes
(`cotisation_minimale_ir`, `profession_liberale_cotisation_minimale`,
`base_cotisation_minimale_ir`, and the IR exemption/regularisation variables);
see [`impot-revenu-categories.md`](impot-revenu-categories.md).

## Liquidation

```
is_du_brut              = max(is_theorique, cotisation_minimale)
credit_impot_impute     = min(max(credit_impot, 0), is_du_brut)
credit_impot_non_impute = max(max(credit_impot, 0) − is_du_brut, 0)
is_net_a_payer          = is_du_brut − credit_impot_impute
```

`benefice_fiscal` is an input: the model does not reconstruct the fiscal profit
from accounting. A negative profit produces zero IS but the CM floor still
applies unless the company is exempted.

The credit is capped at `is_du_brut` (the higher of IS and CM), so it can
reduce the amount below the CM floor; the floor applies before credits. This
follows the issue's liquidation formula and is a deliberate modelling choice,
not a statement that every credit is legally imputable against the CM.
`credit_impot_non_impute` is an **arithmetic residual** only; it does not
create a right to refund or carry-forward, and credit-specific regimes were
not researched for this model. Pre-2016 CM imputation on IS (LF 2007 art.
144-I-E) was removed for IS by LF 2016 (art. 144-I-E and IV-12, BO n° 6423
bis pp. 4837 and 4847) and is not modelled historically.

## Variables

Inputs: `benefice_fiscal`, `chiffre_affaires_annuel`,
`produits_accessoires_financiers`, `chiffre_affaires_produits_taux_reduit`,
`est_etablissement_financier`, `benefice_sous_seuil_trois_ans`,
`resultat_courant_hors_amortissement_negatif_deux_exercices`,
`resultat_courant_hors_amortissement_positif`, `credit_impot`,
`option_imposition_forfaitaire_art_16`, `montant_marches_art_16_ht`,
`date_constitution_societe`, `date_debut_exploitation`,
`est_concessionnaire_service_public`,
`declaration_cessation_temporaire_art_150_bis`,
`est_institution_microfinance_sa_apport`, `exclusion_taux_35_cfc_service`,
`exclusion_taux_35_zone_acceleration_industrielle`,
`exclusion_taux_35_convention_investissement`,
`produits_non_courants_cession_immobilisations_art_9_ic1`.

Computed and overridable: `exonere_cotisation_minimale`, `exclusion_taux_35`,
`exclusion_taux_financier_microfinance`, `benefice_atteint_100m`.

Outputs: `taux_is_applique`, `is_theorique`, `base_cotisation_minimale`,
`cotisation_minimale`, `is_du_brut`, `credit_impot_impute`,
`credit_impot_non_impute`, `is_net_a_payer`,
`franchissement_seuil_100m_par_produits_cession_non_courants`.

## What is not modelled

The scope choices below were reviewed in #261.

- reconstruction of the fiscal profit from accounting (depreciation, provisions,
  loss carry-forwards, tax credits' eligibility);
- temporary and sector-specific IS rates (17.5 % sector list, export free-zone
  8.75 %, offshore/CFC 10 %, 2019 listed-sector top rate, 2020–2021 listed and
  industrial rates, 2022 listed and industrial 26 % rates);
- the rate consequence of the art. 19-I-B final-paragraph carve-out for a
  threshold crossing caused by non-current disposal gains (the input and
  arithmetic indicator are exposed, the rate effect is not wired);
- prior-year profit history behind the three-year condition
  (`benefice_sous_seuil_trois_ans` is a caller assertion);
- the detailed art. 144-I-B product-by-product CM base (the caller supplies
  `chiffre_affaires_annuel` and `produits_accessoires_financiers`);
- the product-list history of the reduced CM rate (medicines added in 2019);
- non-calendar fiscal years and prorating of a boundary exercise straddling
  the 36/60-month CM exemption or the five-year microfinance window;
- the qualifying status of a microfinance SA and compliance with the
  investment-convention conditions (narrow caller inputs);
- the art. 150 bis filing/resumption/VAT mechanics and the two-exercise
  renewable duration beyond the caller-supplied declaration flag;
- the CM modulation booleans 2020–2022 are caller assertions (the model does
  not reconstruct prior-year current results);
- carry-forward or refund of excess credits (only the arithmetic residual is
  exposed); pre-2016 CM carry-forward on IS is not modelled historically;
- the 4 % (6 % before 2023) CM rate for IR professions lives on the `Person`
  entity under the IR professional regimes, not on `Company`;
- the CM instalments and the IS withholding/instalment schedule (the module
  computes annual liabilities on `YEAR` periods);
- the art. 16 forfait payment-at-source mechanics (the option and contract
  amount are inputs) and the interaction of tax credits with a forfait
  liability (the generic liquidation applies, not reviewed against art.
  19-III-A);
- negative turnover/products are clamped to zero component by component, so a
  negative component cannot offset a positive one.

## Sources

- [Loi de finances n° 43-06 pour 2007, BO 5487 bis](https://www.sgg.gov.ma/BO/bo_fr/2007/bo_5487-bis_fr.pdf#page=12)
  ([art. 9-I-C p. 12](https://www.sgg.gov.ma/BO/bo_fr/2007/bo_5487-bis_fr.pdf#page=12),
  [arts. 16 and 19 p. 19](https://www.sgg.gov.ma/BO/bo_fr/2007/bo_5487-bis_fr.pdf#page=19),
  [art. 144 p. 69](https://www.sgg.gov.ma/BO/bo_fr/2007/bo_5487-bis_fr.pdf#page=69)
  — 35 % / 39.6 %, art. 16 forfait / 8 % art. 19-III-A, CM 0.50 % / 0.25 %,
  art. 144-I-A/C/D/E, 1,500 DH floor)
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
  (art. 19 p. 4831 — proportional 10/20/30/31 %; [art. 144-I-E p.
  4837](https://www.sgg.gov.ma/BO/bo_fr/2015/BO_6423-bis_Fr.pdf#page=13) —
  removal of CM imputation for IS; [art. IV-12 p.
  4847](https://www.sgg.gov.ma/BO/bo_fr/2015/BO_6423-bis_Fr.pdf#page=23) —
  effect 2016-01-01)
- [Loi de finances n° 68-17 pour 2018, BO 6633 bis](https://www.sgg.gov.ma/BO/bo_fr/2017/BO_6633-bis_Fr.pdf#page=12)
  (art. 19-I-A p. 1464 — progressive 10/20/31 %; [art. 144-I-C-3° p.
  1472](https://www.sgg.gov.ma/BO/bo_fr/2017/BO_6633-bis_Fr.pdf#page=20) —
  temporary cessation; [art. 150 bis pp. 1482–1483](https://www.sgg.gov.ma/BO/bo_fr/2017/BO_6633-bis_Fr.pdf#page=30);
  [art. III-5 p. 1484](https://www.sgg.gov.ma/BO/bo_fr/2017/BO_6633-bis_Fr.pdf#page=32);
  [art. 13 effect p. 1485](https://www.sgg.gov.ma/BO/bo_fr/2017/BO_6633-bis_Fr.pdf#page=33))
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
  (art. 19 p. 2153 — 20 % / 35 % / 100,000,000 DH threshold and 35 %
  exclusions, 40 % financial; [art. 144-I-C-3° and I-D p.
  2158](https://www.sgg.gov.ma/BO/FR/2873/2022/BO_7154-bis_Fr.pdf#page=32) —
  0.25 % / 0.15 % CM rates, 3,000 DH floor)
- [Loi de finances n° 55-23 pour 2024, BO 7259 bis](https://www.sgg.gov.ma/BO/FR/2873/2023/BO_7259-bis_Fr.pdf#page=18)
  (art. 1-I and art. 19-I-B p. 2928 — disposal-gain carve-out from 2024-01-01)
- [Loi de finances n° 50-25 pour 2026, BO 7465 bis](https://www.sgg.gov.ma/BO/FR/2873/2025/BO_7465-bis_fr.pdf#page=24)
  (art. 7-I, p. 3832 — five-year microfinance SA exclusion from the 40 % rate;
  [art. 7-IV-4, p. 3841](https://www.sgg.gov.ma/BO/FR/2873/2025/BO_7465-bis_fr.pdf#page=33)
  — applicable to exercises opened from 2026-01-01)

The 2012, 2014, 2015, 2017 and 2021 finance laws did not change the general IS
or CM rates. The 8 % art. 16/19-III-A rate and base were checked across the
2007–2026 finance laws and no intervening amendment was found.
