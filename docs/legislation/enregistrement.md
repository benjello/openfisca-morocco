# Droits d'enregistrement et conservation foncière

The package models registration duties on real-estate acquisitions, company
capital contributions and *fonds de commerce* transfers from **2007**
(`DEBUT_ENREGISTREMENT = 2007`, CGI 2007 and successive finance laws),
land-conservation fees from **2016** (`DEBUT_CONSERVATION_FONCIERE = 2016`,
Décret n° 2-16-375, BO n° 6484), and gratuitous transmissions (donations and
succession acts) from **2026** (`DEBUT_TRANSMISSIONS_GRATUITES = 2026`). The
parameter tree carries the BO-verified historical rates back to 2007, including
`terrain_nu` at 4 % from 17 May 2012 to 11 June 2017 and 5 % from 12 June 2017.

## Rates

### Acquisitions and capital contributions

| Operation | 2007 | 2008–2012-05-16 | 2012-05-17–2017-06-11 | From 2017-06-12 | Source |
|---|---:|---:|---:|---:|---|
| Built premises (residential, commercial, professional, administrative) | 2.5 % | 3 % | 4 % | **4 %** | CGI art. 133-I-B then 133-I-F-1°; LF 38-07; LF 22-12 |
| Vacant land or buildings to be demolished | 2.5 % | 3 % | 4 % | **5 %** | CGI art. 133-I-B then 133-I-F-2°, then 133-I-G-1°; LF 38-07; LF 22-12; LF 73-16 |
| Sale of a *fonds de commerce* (going concern) | 5 % | 6 % | 6 % | **6 %** | CGI art. 133-I-A-1°; LF 38-07 |
| Movable property (and the matching liability share, art. 133-I-H) | 2.5 % | 3 % | 3 % | **3 %** | CGI art. 133-I-B-5°; LF 38-07 |
| Merchandise stock sold with a *fonds de commerce*, when separately inventoried and valued | 1 % | 1.5 % | 1.5 % | **1.5 %** | CGI art. 133-I-C-10°; LF 38-07 |
| Capital contributions (*apports en capital*) | 0.5 % | 1.5 % | 1.5 % (to 2017-12-31) | **1 %** (2018–2020), **0.5 %** (2021+) | CGI art. 133-I-D-8°, 133-I-D-10°, 133-I-H; LF 38-07; LF 68-17; LF 65-20 |

The 2017-06-12 rate change applies to acts concluded from the publication of
LF n° 73-16; the 2012-05-17 rate change applies to acts concluded from the
publication of LF n° 22-12. Annual simulations read parameters at the start of
the year; use the daily parameter dates for acts concluded at those boundaries.

The 500,000 DH threshold for company formations is the **total subscribed
capital** of the operation (cash apports plus non-exempt apports), not the
post-increase share capital (DGI circular 721 — full text not re-verified in
this change, `point à vérifier`). Cash apports count toward it but, from 1
January 2018, are excluded from the taxable base (art. 129-IV-23°, LF n° 68-17).
Before 2018 cash apports are taxable in the capital base.

| Company formation / capital increase | Duty | Source |
|---|---|---|
| Before 2013, capital contribution | Proportional rate with a **1,000 DH minimum** | CGI art. 133-I-D-8° and 133-II |
| From 2013, **total subscribed capital** ≤ 500,000 DH **and a non-exempt apport** | **1,000 DH fixed** | CGI art. 135-I-1° (LF n° 115-12; entry-into-force date unconfirmed, 2013-01-01 modelling date) |
| From 2013, total capital > 500,000 DH **and a non-exempt apport** | Proportional rate on the non-exempt apport, **minimum 1,000 DH** | CGI art. 133-I-H and 133-II |
| Cash-only formation from 2018 | **0** (exempt, art. 129-IV-23°) | LF n° 68-17 |

**Share premium (*prime d'émission*)** is excluded from the 500,000 DH
threshold but included in the capital duty base. **Liabilities affecting
capital contributions** (art. 133-I-H) are excluded from the capital base and
taxed as a mutation at the rate of the assets to which they relate (built
premises, vacant land, *fonds de commerce* or movable property), with the
100 DH proportional minimum. Applying the share-premium and liability rules to
periods before 2018 is a modelling choice (`point à vérifier`).

Proportional duties have a **100 DH minimum** (art. 133-II), raised to
**1,000 DH for company formations**. A **2 % additional duty** applies to acts
executed from **1 July 2026** (LF n° 50-25 pour 2026, art. 7-I and IV-15, BO
n° 7465 bis) when the deed omits the payment modalities/references
(`references_paiement_omises`) or when payment is not made via a traceable
method under art. 11-II (`paiement_par_moyen_tracable`). For immovable property
the surcharge applies when the **total price exceeds 300,000 DH**; a *fonds de
commerce* has no threshold. On a mixed payment (part cash, part traceable),
supplying `montant_paye_en_especes` applies the 2 % surcharge only to the cash
portion (art. 133-III, final paragraph), whereas omitted references or
`paiement_par_moyen_tracable = False` with zero cash portion apply 2 % to the
full price. The act date is `date_acte_enregistrement`, which defaults to
2026-07-01; set an earlier date for an act concluded before July 2026.

### Built premises with attached land (5× limit)

When `type_acquisition_immobiliere = immeuble_bati`, `valeur_terrain_attache`
is the part of the price corresponding to the land supporting the built
premises. Under CGI art. 133-I-F-1°, that land is taxed at the built-premises
rate only up to **five times the covered built area**
(`superficie_couverte_batie`); the excess over that limit is taxed at the
vacant-land rate. The split uses `superficie_terrain_attache`:

- eligible share = min(land area, 5 × covered area) ÷ land area;
- eligible land value × built rate + excess land value × vacant-land rate.

The same fields exist for the second acquisition and for companies
(`_2`, `_societe`, `_societe_2`).

### Company formations: multiple acquisitions

Up to **two acquisitions** can be declared per entity and year through the
primary inputs and their `_2` counterparts (`valeur_bien_acquis_2`,
`type_acquisition_immobiliere_2`, payment fields, areas, stock, exemptions and
`date_acte_enregistrement_2`). Duties, conservation fees and the 2 % surcharge
are computed separately for each acquisition and summed. The capital duty on
`droits_enregistrement_constitution_societe` is separate and applies alongside
the acquisition fields.

### Exemptions (CGI art. 129)

`motif_exoneration_enregistrement` (and `_2`, `_societe`, `_societe_2`)
selects an exemption from the enumerated motives below. The caller attests
that the motive's legal conditions (reciprocity, convention, construction
commitment, attestation, etc.) are met; the model does not verify them.

| Motive | Modelled from | Effect |
|---|---|---|
| `etablissement_hotelier_terrains` | 2018 (LF n° 68-17, art. 129-IV-24°) | Exempts acquisition duty (e.g. hotel-establishment land) |
| `apport_nature_pur_simple` | 2018 (LF n° 68-17, art. 129-IV-23°, second paragraph) | Exempts the capital duty for a *apport en nature pur et simple* valued by a *commissaire aux apports* |
| `etat_etranger_representation`, `etat_habous_collectivites`, `associations_handicapes`, `organismes_interet_public`, `promoteur_immobilier_terrains`, `zone_acceleration_industrielle`, `casablanca_finance_city`, `passif_restructuration` | 2021 (`point à vérifier` for earlier enactment dates) | Exemption or partial exemption as named |

Before their modelled start these motives raise a `ValueError` instead of
silently applying an exemption. Applying a motive before 2018 is refused for
all art. 129 motives; the non-2018 motives are refused before 2021. Cash
apports (`apport_capital_numeraires`) are exempt from 2018 without needing a
motive; before 2018 they are taxed in the capital base.

### Land-conservation fees

The land-conservation fee is modelled from **2016** (Décret n° 2-16-375, BO
n° 6484, published 21 July 2016): **1.5 % ad valorem + 100 DH fixed**, with a
**500 DH minimum** on the inscription. The **100 DH certificate of ownership**
is a separate, optional formality exposed by `demande_certificat_propriete`;
it is not part of the inscription tariff. For the 2016 annual period the
published tariff is read at its 21 July 2016 date; from 2017 it is read at the
period start. Before 2016 the fee is zero; the earlier conservation regime is
not modelled. The decree's entry-into-force date and printed folios remain a
`point à vérifier`, and the exemptions listed in article 1 of the decree are
not modelled.

### What changed in issue #42

> Two rates in issue #42 were incorrect: 6 % applies to a *fonds de commerce*,
> not to built commercial premises (4 %), and a company formation is not
> simply 0.5 % — cash contributions are exempt from 2018 and small non-exempt
> contributions pay a 1,000 DH fixed duty.

## Gratuitous transmissions and succession

Gratuitous transmissions remain modelled from **2026** only
(`DEBUT_TRANSMISSIONS_GRATUITES = 2026`); earlier periods are not encoded.
**There is no inheritance tax in Morocco.** The 2026 CGI contains no
death-transfer tariff: the estate passes to the heirs without a mutation duty,
whatever the degree of kinship. `droits_mutation_par_deces` is therefore always
zero. The duties that arise on a death concern the acts that record it, and
donations between living persons:

| Act | Duty | Source |
|---|---|---|
| Testament, revocation, mortis causa gift | **200 DH fixed** | CGI art. 135-II-2° |
| Inventory after death (gross assets) | **1 %** | CGI art. 133-I-D-9° |
| Delivery of legacies | **1 %** | CGI art. 133-I-D-4° |
| Partition between co-heirs (net assets) | **1.5 %** | CGI art. 133-I-C-6° |
| Donation to direct line, spouse, siblings, kafala child | **1.5 %** | CGI art. 133-I-C-4° |
| Donation to anyone else — built property | **4 %** | CGI art. 133-I-F-1° |
| Donation to anyone else — vacant land | **5 %** | CGI art. 133-I-G-1° |
| Donation to anyone else — *fonds de commerce* | **6 %** | CGI art. 133-I-A-1° |
| Donation to anyone else — movable property | **3 %** | CGI art. 133-I-B-5° |

The taxable base follows CGI art. 132: the **net assets** to partition for a
partition (debts are deducted), the **value of the donated property without
deduction of charges** for a donation, and the **gross assets** for an
inventory after death. `valeur_biens_transmis` and `passif_successoral` are
separate inputs so that this distinction is explicit:
`base_imposable_transmission` deducts the liabilities only for a partition.

Proportional duties keep the **100 DH minimum** (art. 133-II); the 200 DH
testament duty is fixed. No abatement or allowance exists for donations: the
family rate is a reduced rate, not an exemption.

## Variables

Household:

- `valeur_bien_acquis`, `valeur_bien_acquis_2`,
  `type_acquisition_immobiliere`, `type_acquisition_immobiliere_2` (built /
  vacant land / *fonds de commerce*; **no default**, an unset type yields 0);
- `paiement_par_moyen_tracable` (`_2`), `montant_paye_en_especes` (`_2`),
  `references_paiement_omises` (`_2`), `demande_certificat_propriete` (`_2`);
- `valeur_terrain_attache` (`_2`), `superficie_couverte_batie` (`_2`),
  `superficie_terrain_attache` (`_2`);
- `valeur_marchandises_stock` (`_2`),
  `inventaire_detaille_marchandises_stock` (`_2`);
- `motif_exoneration_enregistrement` (`_2`);
- `date_acte_enregistrement` (`_2`);
- `droits_enregistrement`, `frais_conservation_fonciere`,
  `frais_acquisition_immobiliere_totaux`;
- for transmissions: `type_acte_transmission`, `valeur_biens_transmis`,
  `passif_successoral`, `lien_parente_donateur`, `nature_bien_transmis`,
  `base_imposable_transmission`, `droits_transmission_gratuite` and
  `droits_mutation_par_deces` (always zero).

Company: the same inputs and amounts with the `_societe` suffix and the `_2`
counterparts (e.g. `valeur_bien_acquis_societe_2`), plus
`apport_capital_numeraires` (taxable before 2018, exempt from 2018, and counted
in the 500,000 DH total capital threshold), `apport_capital_non_exonere`,
`apport_capital_prime_emission`, `apport_capital_total`,
`assiette_apport_capital`, `passif_apport_immeuble_bati`,
`passif_apport_terrain_nu`, `passif_apport_fonds_commerce`,
`passif_apport_biens_meubles`, `passif_apport_capital_total`,
`date_acte_enregistrement_societe`, `date_acte_enregistrement_societe_2`,
`droits_enregistrement_societe`, `frais_conservation_fonciere_societe`,
`frais_acquisition_immobiliere_totaux_societe` and
`droits_enregistrement_constitution_societe`.

## What is not modelled

Tracked in #262 and in the parameters' `point à vérifier` notes.

- notary fees, mortgage registration and other professional costs;
- bank-credit and similar specific traceable-payment carve-outs under CGI
  art. 11-II (the caller asserts `paiement_par_moyen_tracable`,
  `montant_paye_en_especes`, and `references_paiement_omises`);
- CGI art. 129 exemptions not listed in the `motif_exoneration_enregistrement`
  enum, and the exemptions listed in article 1 of Décret n° 2-16-375; the
  legal conditions of the enumerated motives are asserted by the caller, not
  verified by the model;
- the pre-2016 conservation regime (returns zero before 2016) and registration
  duties before 2007: a supplied acquisition or constitution input before 2007
  raises `Registration duties are only modelled from 2007.`; a lone act date
  before 2007 is ignored for the duty guard;
- for transmissions: the institutional exemptions of CGI art. 129 (e.g. the
  share-transfer exemption of 129-IV-25°, subject to an attestation), the
  usufruct / bare-ownership valuation table of art. 132-I-4° (the value is an
  input), the family home as a distinct asset (it has no special rule since
  there is no death duty), the succession scale by kinship (none exists), and
  the civil devolution of the estate (Moudawana), which the model does not
  reconstruct: `valeur_biens_transmis` is the value declared for the act;
- lease agreements and the other fixed or proportional duties of arts. 127–135;
- the conservation formalities other than the inscription (morcellement,
  bornage, duplicata, etc.);
- unresolved verification points (`point à vérifier`): LF n° 115-12
  entry-into-force article (2013-01-01 is the retained modelling date); exact
  printed/PDF folios of LF n° 73-16, LF n° 68-17, LF n° 50-25 and Décret
  n° 2-16-375 (entry-into-force date included); the full DGI circular 721
  text; and the pre-2021 enactment dates of the non-2018 art. 129 motives.

## Sources

- [CGI, BO 5487-bis](https://www.sgg.gov.ma/BO/bo_fr/2007/bo_5487-bis_fr.pdf)
  (2007 rates, art. 133; 100 DH minimum, art. 133-II)
- [Loi de finances n° 38-07, BO n° 5591 bis](https://www.sgg.gov.ma/BO/bo_fr/2007/bo_5591-bis_fr.pdf)
  (2008 rates: built/vacant/movable 3 %, *fonds de commerce* 6 %, stock 1.5 %,
  capital 1.5 %, applicable from 1 January 2008)
- [Loi de finances n° 22-12, BO n° 6048](https://www.sgg.gov.ma/BO/bo_fr/2012/bo_6048_fr.pdf)
  (4 % rate on built premises and vacant land, acts from 17 May 2012)
- [Loi de finances n° 115-12, BO n° 6113 bis](https://www.sgg.gov.ma/BO/bo_fr/2012/BO_6113-bis_Fr.pdf)
  (1,000 DH fixed duty and 500,000 DH threshold; entry into force
  `point à vérifier`)
- [Loi de finances n° 73-16, BO n° 6577 bis](https://www.sgg.gov.ma/BO/bo_fr/2017/BO_6577-bis_Fr.pdf)
  (5 % rate on vacant land, acts from 12 June 2017; printed folios
  `point à vérifier`)
- [Loi de finances n° 68-17, BO n° 6633 bis](https://www.sgg.gov.ma/BO/bo_fr/2017/BO_6633-bis_Fr.pdf)
  (capital rate 1 %, cash-apport and art. 129-IV-23°/24° exemptions from 2018;
  printed folios and entry-into-force folio `point à vérifier`)
- [Loi de finances n° 65-20, BO n° 6944 bis](https://www.sgg.gov.ma/Portals/0/BO/2020/BO_6944-bis_Fr.pdf)
  (0.5 % capital rate from 2021)
- [Loi de finances n° 50-25, BO n° 7465 bis](https://www.sgg.gov.ma/BO/FR/2873/2025/BO_7465-bis_fr.pdf#page=28)
  (art. 7-I and IV-15 — 2 % surcharge for acts from 1 July 2026; 300,000 DH
  threshold for immovable property, no threshold for a *fonds de commerce*,
  cash-only base on mixed payments; exact printed/PDF folios `point à vérifier`)
- [Décret n° 2-16-375, BO n° 6484](https://www.sgg.gov.ma/BO/bo_fr/2016/BO_6484_Fr.pdf)
  (conservation-foncière tariff; entry-into-force date and printed folios
  `point à vérifier`)

## Tests

`openfisca_morocco/tests/enregistrement.yaml` covers built property with and
without the certificate, vacant land, a *fonds de commerce*, the 100 DH and
500 DH floors, the 2 % surcharge, an unset type and a zero acquisition, the
historical 2007/2008/2014/2016/2018/2021 periods, and the transmission acts:
no death duty for a spouse, a child, a collateral or an unrelated beneficiary,
partition with liabilities, inventory without deduction of liabilities,
delivery of a legacy, a testament, family donations (child, spouse, sibling),
donations to third parties by asset nature, the 100 DH floor and an unset
kinship;
`openfisca_morocco/tests/test_enregistrement.py` covers company acquisitions,
the certificate, the cash exemption, the fixed 1,000 DH band, the 0.5 % band,
the pre-2007 duty guards and pre-2016 conservation zero, the pre-2026
transmission guards, the 1 July 2026 surcharge start, the absence of a
threshold for a *fonds de commerce*, the 300,000 DH boundary, share premium,
liabilities, multiple acquisitions, the 5× built-area limit, merchandise stock,
the dated art. 129 exemptions and the 2014/2018/2021 capital boundaries.
