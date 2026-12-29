# IR: professional, rental and capital income

This page documents the non-salary categories of the `impot_revenu` pipeline,
the dated historical rules encoded from the 2007 finance law, and the 2027
update of LF n° 60-26 for the salary scale, professional expenses and family
deduction. The salarial pipeline runs from 2007 (see the historical scales in
[coverage](coverage.md)).

## Scope

| Category | Variable | Rule |
|---|---|---|
| Professional | `revenu_professionnel_net` | Net profit under the *résultat net réel* (from 2007) or *simplifié* (from 2022), supplied as an input (CGI arts. 30–39) |
| Rental | `revenus_fonciers_bruts` | Gross rents; 40 % abatement gives `revenu_foncier_net` (art. 64-II, from 2007); pre-2019 withholding rates and the 30,000 DH rental exemption are not encoded |
| Rental withholding | `retenue_fonciere` | From 2025 only: 10 % below 120,000 DH gross, 15 % at or above; none at or below 40,000 DH in 2025–2026 and 60,000 DH from 2027 (arts. 73-II-B-5°, C-4°, 160 bis; LF n° 60-24, LF n° 60-26 art. 7-I); non-liberatory excess is refundable through the annual reconciliation outputs; pre-2025 rental inputs raise when withholding is read |
| Pensions | `pension_nette_imposable_annuelle` | Historical art. 60-I abatements from 2007; 50 % IR reduction on base schemes in 2025 (LF 60-24 art. 8-IV-8); base-scheme and CIMR group-contract pensions exempt from 2026 (arts. 57-27°, 60-I, 73-I) |
| Dividends | `dividendes_bruts` | 10 % in 2007–2012, 15 % in 2013–2024, 12.5 % in 2025, 11.25 % in 2026 and 10 % from 2027 (art. 73-II-B/C, 247-XXXVII-C; the 2023–2024 profit-year schedule is not modelled) |
| Fixed-income interest | `interets_bruts` | 30 % liberatory from 2007 (art. 73-II-G-3°) |
| Listed shares | `plus_values_actions_cotees` | 10 % in 2007 and 15 % from 2008 (art. 73-II-B/C) |
| Unlisted securities | `plus_values_titres_non_cotes` | 20 % from 2010 (art. 73-II-F-2°); the pre-2010 rate is not verified |
| Foreign capital | `revenus_capitaux_etrangers_bruts`, `taux_profits_capitaux_etrangers` | Foreign capital income and profits taxed separately from 2008: 30 %/20 % in 2008–2010, 15 %/20 % from 2011 (art. 73-II-C-2°, F-5°, G-6°) |
| Global base | `revenu_global_imposable` | Salary net + pension net + professional net + rental net + foreign income (from 2008), floored at zero (arts. 22, 25) |
| Global IR | `impot_sur_le_revenu` | Barème on the global base after article 28 deductions, less the family deduction, less the rental withholding (2025+; none under the 20 % option); the historical formula floors the credit at zero |
| Annual reconciliation | `ir_prelevement_source_annuel`, `credit_retenues_ir`, `remboursement_retenues_ir`, `solde_ir_annuel_apres_retenues` | Sums the twelve monthly salary withholdings and the non-liberatory rental withholding, credits them up to the annual tax before withholdings and refunds the excess (CGI art. 241 bis-I; BO page *point à vérifier*); the CM complement is neither credited nor refunded and liberatory withholdings are excluded |
| Family deduction | `deduction_charges_famille` | Amount in force × dependents; art. 74-II eligibility is computed from household roles, age, studies, disability and the exempt-bracket income ceiling (narrow declarations; legacy `nombre_personnes_a_charge` override) |
| Capital total | `impot_capitaux_mobiliers` | Sum of the three liberatory tax leaves (the plus-values leaf carries two rates) |
| Household total | `impot_sur_le_revenu_menage` | Sum of members' global IR, capital taxes and foreign capital taxes |

The salary barème (art. 73-I) is unchanged from 2025 through 2026: 0 % up to
40,000 DH, then 10 %, 20 %, 30 %, 34 % and 37 %. LF n° 60-26 replaces it with
transitional annual schedules for 2027–2030 (art. 247-XXXXVII) and the target
2031 schedule (art. 73-I):

- **2027:** 0 % up to 60,000 DH, then 10 % (60,001–80,000), 20 %
  (80,001–100,000), 34 % (100,001–180,000), 37 % above;
- **2028:** 0 % up to 60,000 DH, then 10 % (60,001–100,000), 25 %
  (100,001–200,000), 37 % above;
- **2029:** 0 % up to 60,000 DH, then 10 % (60,001–130,000), 20 %
  (130,001–200,000), 35 % above;
- **2030:** 0 % up to 60,000 DH, then 10 % (60,001–150,000), 20 %
  (150,001–200,000), 30 % above;
- **2031 and after:** 0 % up to 60,000 DH, then 10 % (60,001–150,000), 20 %
  (150,001–500,000), 30 % above.

From 2027 the family deduction is 700 DH per dependent, capped at 4,200 DH
(LF n° 60-26; art. 74), and the professional-expense forfait is a flat 45 %
capped at 35,000 DH (art. 59-I-A: the 25 % general rate of 2023–2026 is
replaced by 45 %, and the special forfait of art. 59-I-B is abrogated).

The article 74-II dependent conditions are computed from 2007: the taxpayer
may claim a declared spouse (`conjoint_a_charge`) and children in the
household's `children` role or declared as legally taken in
(`enfant_legalement_recueilli`); a child counts while aged at most 21, or 25
when pursuing studies (`enfant_poursuit_etudes`), disability waives the age
limit (`enfant_handicape_ir`), and the child's annual global income may not
exceed the art. 73-I exempt bracket. A legacy `nombre_personnes_a_charge`
input still overrides the formula. The 27-year limit and no-studies rule
described in the 2026 CGI finding aid are not encoded because the amending BO
page was not transcribed (`point à vérifier`); the woman-taxpayer clause and
mid-year changes effective on the first day of the next month are also out.

## Article coverage (arts. 21–86, 160 bis and 241 bis-I)

| Articles | Status |
|---|---|
| 21–24 | out — definitions, territoriality and general exemptions; no computation |
| 25 | modelled — global taxable income (foreign income at gross from 2008) |
| 26, 27 | out — group and arrival-in-Morocco rules |
| 28 | partial — donations, housing-loan interest (10 % since 2007) and retirement premiums (6 % 2007–2014, 10 % from 2015; salary-only cap full net salary 2007–2014, 50 % from 2015); non-cumulation rules out |
| 29 | out — assessment of living expenses |
| 30, 31 | partial — professional-income definition used, exemptions and reductions in 31 not modelled |
| 32–39 | modelled — net réel input, net simplifié with the 15 % centres-de-gestion abatement, loss carry-forward supplied as an input; the art. 39 turnover ceilings are not checked |
| 40–42 bis | modelled — CPU coefficients, ceilings and annual duty table, auto-entrepreneur rates and ceilings (unified regimes from 2022); the single-client service surplus of 2023+ uses caller scalar inputs; 42 ter out |
| 43–55 | partial — 45 bis-II represented only by the single-client service turnover and client-count inputs; turnover options, agricultural regimes and related procedures out |
| 56–60 | modelled — salarial pipeline and pensions (60-I abatement) |
| 61-I | modelled — definition of rental income |
| 61-II, 63, 65 | partial — profit on disposal, 15 % forfait, main-residence exemption (8 years 2007–2022, 5 years from 2023) and annual exemption (60,000 DH in 2007, 140,000 DH for disposals from 17 May 2012); other transactions and exemptions of 61-II/63 and 62 out |
| 64 | modelled — 40 % abatement (2007+) and the 20 % liberatory option of 64-IV (2025+); pre-2019 withholding rates not encoded |
| 66, 69 | modelled — capital income definition and net amount; dated liberatory rates from 2007 (unlisted gains from 2010) |
| 67, 68 | out — taxable event and exemptions |
| 70, 70 bis | out — net profit on disposals (the 65 computation is used for property) |
| 71, 72 | out — tax period and place |
| 73 | modelled — barème, 2027–2030 transitional schedules and dated specific rates (including foreign capital income and profits) |
| 74 | partial — family deduction and art. 74-II eligibility computed from roles and narrow declarations; 27-year rule unverified, woman-taxpayer clause and mid-month transitions out |
| 75–81 | partial — the family reductions are imputed on the pension withholding (75); other reductions, the 80 % foreign-pension reduction (76) and related rules out |
| 82–86 | out — declaration and payment procedure |
| 160 bis | partial — rental withholding 40,000 DH (2025–2026) / 60,000 DH (2027) dispensation applied to a person's aggregate rents; per-payer disaggregation and art. 15 ter out |
| 241 bis-I | modelled — annual reconciliation and automatic refund of creditable salary and rental withholdings (BO page *point à vérifier*) |

## Professional regimes

`regime_professionnel` selects the regime (net réel by default):

- **net réel** — `revenu_professionnel_net` is reduced by
  `deficit_professionnel_reportable` (the caller supplies only the four
  preceding years, art. 12) and enters the global base;
- **net simplifié** — same base, with the 15 % abatement for members of an
  approved management centre (art. 38-III);
- **contribution professionnelle unique** — turnover × the art. 40-I
  coefficient for the selected category, taxed at 10 % (art. 73-II-B-6°), plus
  the annual complementary duty read from the published table. The art. 41-II-A
  ceiling follows the category: 500,000 DH for the eleven service categories,
  2,000,000 DH for the commercial, industrial and artisanal ones;
- **auto-entrepreneur** — 0.5 % of turnover up to 500,000 DH for commercial,
  industrial or artisanal activity, 1 % up to 200,000 DH for services, plus the
  complementary duty. Above the ceiling the regime does not apply and the tax is
  zero; the taxpayer must select another regime.

Above its art. 41-II ceiling the CPU regime does not apply and the tax is zero,
as for the auto-entrepreneur. Both taxes are liberatory: they are reported
separately and added to the household total, not to the global base. The
simplified, CPU and auto-entrepreneur parameter trees keep documentary earlier
dates (2014 and 2019 for the auto-entrepreneur, 2021 for the CPU) marked
`point à vérifier`; the computation is gated at 2022 and raises earlier.

### Single-client service turnover (CGI arts. 40-I, 42 bis, 45 bis-II)

For CPU and auto-entrepreneur service activities the model exposes a separate
liberatory withholding on the annual surplus of service turnover above a
per-client threshold: 80,000 DH per client with a 30 % rate for 2023–2026
(LF n° 50-22, art. 73-II-G-8°) and 100,000 DH per client with a 20 % rate from
2027 (LF n° 60-26, art. 73-II-F-17°, art. 73-II-G abrogated). The caller
declares the turnover realised with clients above the threshold
(`chiffre_affaires_services_clients_depassant_seuil`) and their count
(`nombre_clients_services_depassant_seuil`); `surplus_services_client_unique`
is the excess over `nb_clients × threshold`, capped at the regime turnover, and
`retenue_surplus_services_client_unique` applies the rate. A declaration
outside CPU/auto-entrepreneur service eligibility raises; a pre-2023
declaration raises. The withholding is not added to `revenu_global_imposable`,
`impot_regimes_professionnels`, `total_retenues_ir_imputables` or the annual
refund. The ordinary CPU/auto-entrepreneur tax is still computed on the full
turnover; whether the surplus should be removed from that base is not settled
in the model. The exact LF n° 50-22 page of art. 73-II-G-8° and the
transitional rates of art. 247-XXXVIII (28 %, 26 %, 24 %, 22 % for 2027–2030)
remain `points à vérifier` / limitations.

### Cotisation minimale for IR professional income (CGI art. 144)

Taxpayers under **net réel** or **net simplifié** are subject to the
*cotisation minimale* (`cotisation_minimale_ir`, parameters in
`impot_revenu/cotisation_minimale.yaml`, dated from 2007 to 2026); CPU and
auto-entrepreneur taxpayers are excluded (art. 144-I-A).

- **Base** (`base_cotisation_minimale_ir`): `chiffre_affaires_professionnel` +
  `produits_accessoires_financiers_professionnels` (art. 144-I-B).
- **Rates (from 2023-01-01, LF n° 50-22):** `0.25 %` normal, `0.15 %` on
  essential-goods turnover (`chiffre_affaires_professionnel_taux_reduit`), and
  `4 %` for liberal professions listed in arts. 89-I-12° and 91-VI-1°
  (`profession_liberale_cotisation_minimale`; `6 %` before 2023).
- **Floor:** `1,500 DH` from `2014-01-01` (LF n° 110-13 pour 2014), even with
  zero turnover (`soumis_cotisation_minimale_ir_sans_ca = True`). First three
  accounting years of activity are exempt (`exonere_cotisation_minimale_ir = True`,
  art. 144-I-C-2°).
- **Regularisation (art. 144-I-E):** `complement_cotisation_minimale_ir`
  compares `cotisation_minimale_ir` against the share of net barème IR
  attributable to `revenu_professionnel_imposable` (`IR × R_pro / R_global`)
  and adds any positive excess to `impot_sur_le_revenu`. Pre-2016 three-year
  excess-CM carryforward and 2020–2022 multi-year RCA rate modulations
  (`0.60 %` / `0.40 %`) are not modelled.

## Social contributions of the self-employed

The AMO and pension contributions of the self-employed (lois 98-15 and 99-15)
follow two schemes, selected by `regime_professionnel`:

- **net réel and net simplifié** — AMO of 6.37 % (décret 2.18.623, art. 1) and
  pension of 10 % (décret 2.18.625, art. 2) of `revenu_forfaitaire_independant`,
  the category's forfait income. The forfait is fixed by decree, category by
  category, as multiples of the SMIG: the model takes it as an input and does
  not reconstruct the multiples. The 2019 decrees set no ceiling: each
  contribution is the rate times the forfait income;
- **CPU and auto-entrepreneur** — the AMO equals the complementary duty of
  art. 73-II-B-6° (décret 2.21.928, art. 4 for the auto-entrepreneur; décret
  2.21.749, art. 3 for the CPU) and the pension is 1.57 times that AMO.

`amo_independant` and `retraite_independant` expose the two contributions and
`cotisations_independant` their sum. For the CPU and the auto-entrepreneur the
AMO is already included in `impot_contribution_professionnelle_unique` and
`impot_auto_entrepreneur` (which collect the complementary duty with the tax):
`amo_independant` repeats that amount for analysis and must not be added to
those tax variables. `impot_liberatoire_auto_entrepreneur` isolates the 0.5 %/1 %
tax itself, and `revenu_net_auto_entrepreneur` is the turnover less that tax and
less the two contributions.

Two features of the scheme are not modelled: the option to pay no pension when
the forfait income is below the threshold of art. 5 of loi 99-15 (amount fixed
by art. 1 of décret 2.18.625), and the choice of a contribution base above the
forfait (art. 15 of loi 99-15).

## Article 28 deductions and the rental option

`deductions_revenu_global` sums donations (no ceiling in art. 28-I for individuals;
the 2 ‰ cap of art. 10-I-B-2° applies to the corporate taxable result and is not
applied here), housing-loan interest capped at 10 % of global income since 2007,
and retirement premiums. The retirement-premium cap is 6 % of global income in
2007–2014 and 10 % from 2015. For a taxpayer with only salary income the cap is
the full net salary in 2007–2014 and 50 % of net salary from 2015; with salary
and other income the taxpayer may elect between that salary cap and the global
cap, and the model keeps the more favourable; with no salary the cap is the
global cap. The barème applies to the income after these deductions.

`option_foncier_liberatoire` (2025+) moves gross rents out of the global base
and taxes them at 20 % (arts. 64-IV and 73-II-F-12°); the 10 %/15 % withholding
is then not imputed. The request procedure is not modelled.

## Pensions and life annuities

Pensions and life annuities are salaried income (art. 56). Pension taxation is
modelled from **2007** across three regimes:

- **2007–2024:** all pensions (base schemes, CIMR and other schemes) are
  taxable after the CGI art. 60-I abatement (40 % flat in 2007–2012, 55 % flat
  in 2013, 55 %/40 % split at 168,000 DH in 2014–2019, 60 %/40 % in 2020–2022,
  and 70 %/40 % from 2023).
- **2025 (transitional rule, LF n° 60-24 art. 8-IV-8):** all pensions remain
  in the art. 60-I taxable base, and a **50 % reduction of the IR due**
  (`reduction_ir_pensions_regimes_base`) applies to the share of tax
  attributable to base-scheme pensions (art. 59-II-A: CNSS, RCAR, civil and
  military). CIMR and other complementary schemes are excluded from this 2025
  reduction.
- **From 1 January 2026 (art. 57-27°, LF n° 60-24 and LF n° 50-25):** pensions
  paid by the base schemes listed in article 59-II-A and private-sector CIMR
  group contracts meeting article 28-III are fully exempt; other complementary
  schemes and foreign pensions remain taxable after the 70 %/40 % abatement.

`pension_regimes_base_annuelle` sums twelve months of the CNSS old-age and
RCAR pensions computed in the retirement model; `pension_complementaire_cimr_annuelle`
and `pension_autre_regime_annuelle` are caller inputs.
`cotisations_pensions` (art. 59-III/IV) is the annual sum of the AMO
contribution withheld on CNSS and RCAR pensions (`cotisation_amo_pensions`);
other contributions are the caller's, and the variable can still be supplied
as an input. CMR pensions are not modelled. Applying the barème (art. 73-I), the
family deduction (art. 74) and, in 2025, the 50 % base-scheme IR reduction
gives `retenue_pension_annuelle`; `pension_nette_annuelle` is the pension after
that withholding (art. 156) and does not subtract the AMO or other social
contributions. `pension_nette_imposable_annuelle` enters the
global base, so the annual `impot_sur_le_revenu` regularises the withholding
when the household also has other income. Pension income before 2007 raises.

## Property gains and foreign income

The taxable profit on a property disposal is the sale price less sale costs,
less the acquisition price increased by the 15 % acquisition-cost forfait and by
investment expenses (art. 65). Disposals totalling at most 60,000 DH in 2007
and 140,000 DH for disposals from 17 May 2012 are exempt (art. 63-II-A); the
2012 annual period resolves 60,000 DH at 1 January 2012 and a `2012-05-17`
parameter key carries the new threshold. A main residence held for at least
eight years is exempt in 2007–2022, five years from 2023 (art. 63-II-B). The
rate is 20 % (art. 73-II-F-6°) from 2007. The annual revaluation coefficient is
not applied.

Foreign income other than capital is included in the global base at gross
(art. 25) from 2008; before 2008 it raises. Foreign capital income and profits
are taxed from 2008 (30 % and 20 % in 2008–2010, 15 % and 20 % from 2011) under
art. 73-II-C-2°, F-5° and G-6° and are not added to the base.

## Individual taxation

Moroccan IR is assessed per taxpayer, not per household: each person has their
own global income and family deduction. `impot_sur_le_revenu_menage` is therefore
a **sum of individual liabilities**, not a joint barème. It is informational and
matches what the household owes in total, but it cannot be used to derive a
marginal rate for the household.

## Historical depth (2007–2025)

Historical depth is tracked in #256; current-law salary and withholding gaps in #257.

- The salarial pipeline uses the historical scales from 2007 (2007–2008, 2009,
  2010–2024, 2025–2026), the 2027–2030 transitional schedules of
  art. 247-XXXXVII and the 2031 target scale of art. 73-I (LF n° 60-26). The
  corresponding professional-expense deduction on gross taxable pay before
  contributions runs from 17 % capped at 24 000 DH in 2007–2008; 20 % capped
  at 28 000 DH in 2009; 20 % capped at 30 000 DH from 2010 to 2022; 35 %/25 %
  capped at 35 000 DH from 2023 to 2026, where the 78 000 DH threshold switches
  the whole forfait to 25 %; and a flat 45 % capped at 35 000 DH from 2027.
  The family deduction is 180 DH in 2007–2008, 360 DH from 2009 to 2024, 500 DH
  in 2025, 600 DH in 2026 and 700 DH from 2027. IR before 2007 is not modelled.
- Non-salary rules are dated in the parameter tree from the first visually
  verified finance law, and a simulation before the category's start year
  raises instead of applying a later rate:
  - **Rental:** 40 % abatement (`revenu_foncier_net`) from 2007 (LF n° 43-06).
    The 10 %/15 % withholding and the 40,000 DH dispensation apply from 2025
    (LF n° 60-24), as does the 20 % liberatory option (`option_foncier_liberatoire`,
    art. 64-IV).
  - **Capital income:** dividends 10 % in 2007–2012 (LF n° 43-06), 15 % from
    2013 (LF n° 115-12), 12.5 % in 2025, 11.25 % in 2026 and 10 % from 2027
    (LF n° 60-24 / LF n° 60-26); fixed-income interest 30 % from 2007; listed
    share gains 10 % in 2007 and 15 % from 2008 (LF n° 38-07 / LF n° 48-09);
    unlisted securities gains 20 % from 2010 (earlier rates not verified).
  - **Property gains:** 20 % rate and 15 % acquisition-cost forfait from 2007;
    annual exemption threshold 60,000 DH in 2007, raised to 140,000 DH for
    disposals from 17 May 2012 (LF n° 22-12); main-residence period 8 years in
    2007–2022 and 5 years from 2023 (LF n° 50-22). The 2012 annual period
    resolves the threshold at 1 January 2012 and therefore keeps 60,000 DH;
    an explicit `2012-05-17` parameter key carries the new value.
  - **Article 28 deductions:** housing-loan interest capped at 10 % from 2007;
    retirement premiums capped at 6 % of global income in 2007–2014 and 10 %
    from 2015; for salary-only taxpayers the cap is the full net salary in
    2007–2014 (LF n° 43-06) and 50 % of net salary from 2015 (LF n° 100-14).
  - **Foreign income:** included in the global base at gross from 2008, when
    LF n° 38-07 removed foreign movable capital income from the global base
    and introduced the specific rates; foreign capital income and profits are
    taxed at 30 % and 20 % in 2008–2010 and 15 % and 20 % from 2011 (LF
    n° 43-10), with the 2008-01-01 date a documented modelling choice because
    the 2008 finance law's entry-into-force wording was not inspected.
- Annual reconciliation of salary withholdings applies from 2007; the
  non-liberatory rental withholding enters it from 2025.
- Professional net income under the *résultat net réel* regime is accepted
  from 2007, whenever the barème exists; the simplified, CPU and
  auto-entrepreneur regimes are modelled from **2022** (LF 76-21 CPU
  coefficients table). Earlier parameter dates (net simplifié 2007,
  auto-entrepreneur 2014 and 2019, CPU 2021) are documentary only; the
  2014/2019 auto-entrepreneur effective dates and the 2021 CPU coefficient
  table are marked `point à vérifier`, so those regimes raise before 2022. The
  LF 50-22 (2023) single-client service withholding is modelled separately
  from 2023 (80,000 DH per client, 30 %; 100,000 DH and 20 % from 2027), with
  separate liberatory outputs outside `impot_regimes_professionnels`.
- The AMO and pension contributions on forfait income are modelled from 2019
  (décrets 2.18.623 and 2.18.625); the CPU and auto-entrepreneur contributions
  follow the 2026 regimes.
- The default CNSS/AMO chain starts in 2002-04 (CNSS) and 2006-01 (AMO);
  the employer family-allowance contribution-rate parameter is dated from
  1961-04-01, but the other CNSS parameters needed by the chain start in
  2002-04.
  From 2007 the annual contribution deduction computes from monthly
  `salaire_brut` without an explicit override; before 2006-01 the AMO
  parameters are absent.
- Foreign income is taken at its gross positive amount from 2008: a negative
  `revenus_etrangers_bruts` is clamped to zero; before 2008 a nonzero negative
  input raises. Foreign capital income must use
  `revenus_capitaux_etrangers_bruts`, not `revenus_etrangers_bruts`.
- The start guards are simulation-wide: a calculation that reads a gated
  variable raises when any person in the simulation has a nonzero input before
  the category's start year, even if another household is the one being
  inspected. Because `impot_sur_le_revenu` reads `retenue_fonciere` whenever
  `option_foncier_liberatoire` is false, a nonzero rental input in 2007–2024
  raises at the 2025 withholding guard even though `revenu_foncier_net`
  itself computes. A nonzero unlisted-securities-gains input before 2010
  raises, and foreign income or foreign capital income raises before 2008.

## Rental withholding

Rental withholding is modelled from 2025 only (LF n° 60-24); the pre-2019
rates and the 30,000 DH exemption are not encoded, and the withholding raises
before 2025. The withholding is a prepayment, not a final tax: rental income
stays in the global base and the withholding is imputed against the IR due. The
historical `impot_sur_le_revenu` formula still caps its credit at the tax
otherwise due; the separate reconciliation outputs (`total_retenues_ir_imputables`,
`credit_retenues_ir`, `remboursement_retenues_ir`) include the non-liberatory
rental withholding and refund the excess under CGI art. 241 bis-I (BO page
*point à vérifier*). Under `option_foncier_liberatoire` the withholding is
outside the credit and refund and only `impot_foncier_liberatoire` applies.
The 40,000 DH dispensation applies in 2025–2026 and 60,000 DH from 2027 (LF n° 60-26
art. 7-I), applied to the gross rents of each person, although art. 160 bis
grants it per payer: two payers each paying 30,000 DH are dispensed by law but
produce a 6,000 DH withholding here, now refundable through the annual
reconciliation when the rental regime is not liberatory; per-payer
disaggregation remains unmodelled.

## Order of operations

1. each category is determined separately: salary net, professional net (with
   loss carry-forward and the simplified abatement), rental net or 20 % option,
   foreign income;
2. the global base sums the categories that are not taxed at a liberatory rate;
3. the article 28 deductions are applied to that base, then the barème;
4. the family deduction reduces the tax, then the rental withholding is imputed;
   the annual reconciliation outputs separately report total creditable salary
   and rental withholdings, the credit and any refund;
5. liberatory taxes (capital, CPU, auto-entrepreneur, 20 % rents, property
   gains, foreign capital) are computed separately and added to the household
   total.

## Not modelled

Historical depth is tracked in #256; current-law salary and withholding gaps in #257.

- single-client service turnover: the model takes two scalar caller inputs
  (`chiffre_affaires_services_clients_depassant_seuil` and
  `nombre_clients_services_depassant_seuil`) instead of a per-client ledger,
  keeps the ordinary CPU/auto-entrepreneur tax on the full turnover, and omits
  the art. 247-XXXVIII transitional rates of 28 %, 26 %, 24 % and 22 % for
  2027–2030; the exact LF n° 50-22 page of art. 73-II-G-8° is a `point à
  vérifier`;
- a taxpayer with several activities: the model takes one
  `categorie_professionnelle`, whereas art. 40-I requires each activity to be
  determined at its own coefficient and then summed;
- the art. 41-II-B condition of membership of the compulsory health insurance
  and the art. 43/44 option procedure, including the two-consecutive-year rule;
- professional loss history: the caller supplies the reportable deficit and is
  responsible for the four-year limit of art. 12, including the exception for
  booked depreciation;
- the art. 28 non-cumulation rules with arts. 59-II-A, 59-V and 65-II;
- the art. 65-II acquisition-loan interest (and its Mourabaha/Ijara
  equivalents) added to the cost base;
- the once-per-five-years condition of the main-residence exemption
  (art. 63-II-B);
- the request procedure for the 20 % rental option, and its reservation to
  rents subject to the art. 160 bis withholding;
- the property-gain transaction list of art. 61-II (expropriation, exchange,
  contribution in kind, gratuitous transfers), the art. 62-II exclusions, the
  co-heir and social-housing exemptions of art. 63-II-C/D, the justification of
  acquisition costs above the 15 % forfait, and the revaluation coefficient;
- treaty relief, the credit mechanism of arts. 77 and 173/174, and exchange
  rates for foreign income;
- agricultural rents (art. 64-III), OPCI/OPCC/plan d'épargne specifics, the
  pre-2019 rental withholding rates and the 30,000 DH gross-rent exemption
  (art. 63-I), the pre-2010 unlisted-securities-gains rate, the 2023–2024
  dividend transitional schedule, the 2014/2019 auto-entrepreneur effective
  dates and the 2021 CPU coefficient table (*points à vérifier*), and the 2024
  one-off regularisation;
- art. 74-II: the 27-year age limit / no-studies rule of the 2026 finding aid
  (official amending BO page not transcribed, `point à vérifier`), the
  woman-taxpayer clause, mid-year eligibility changes taking effect on the
  first day of the following month, and non-cumulation between two taxpayers;
  the legacy `nombre_personnes_a_charge` input remains an override;
- per-payer rental withholding (art. 160 bis) and the 5 % RNR/RNS rent of
  art. 15 ter (from 2026-07-01 per the finding aid);
- annual reconciliation: the art. 241 bis-I page in the enacting BO is a
  `point à vérifier`, and the interaction of the CM complement with the refund
  follows the model's non-creditable/non-refundable reading;
- under a turnover regime, a supplied `revenu_professionnel_net` is ignored, and
  the auto-entrepreneur activity defaults to commercial when not set;
- the float32 storage of the turnover can move a duty just across a band edge
  (for example a computed 1,000.00003 falls in the 1,001–2,500 band);
- the dividend schedule after 2027 and the extension of the 2026 rates to later
  years, which are not separately justified;
- other LF n° 60-26 IR provisions: the 50 % allowance of art. 247-XXXXIX for
  RNS, CPU and auto-entrepreneur income, the pension amendments (art. 57-27°,
  58), and the other IR article amendments (art. 57-16°, 63-II-A, 82, 82 bis,
  82 quater, 173-IV and the remaining paragraphs of art. 241 bis).

The rules encoded are those of the CGI 2026 consolidated edition, completed by
the dated historical rules of the finance laws cited in the parameter
references (Lois de finances n° 43-06, 38-07, 48-09, 43-10, 22-12, 115-12,
100-14, 80-18, 50-22 and 60-24) and, for the 2027–2031 salary schedules,
professional expenses and family deduction, of Loi de finances n° 60-26
(BO n° 7568 bis, Arabic edition). The reviewed CGI text is the 2026
consolidated edition in the project corpus (consolidated `CGI-2026-FR`), which
reproduces the *Bulletin Officiel* and states that the Arabic edition controls
in case of divergence.

## Sources

- [Code Général des Impôts (DGI)](https://www.tax.gov.ma) :
  - Article 25 (global income)
  - Articles 30 to 39 (professional income)
  - Articles 40-I, 42 bis and 45 bis-II (single-client service turnover, as amended from 2023 and 2027)
  - Article 59 (professional-expense forfait, as amended from 2027 by Loi de finances n° 60-26, art. 7-I and 7-IV-11°)
  - Articles 61 and 64 (rental income and 40 % abatement)
  - Articles 66 and 69 (capital income)
  - Article 73 (barème, including the 2031 target schedule of Loi de finances n° 60-26, art. 7-I and 7-IV-13°)
  - Article 74 (family deduction, as amended by Loi de finances n° 50-25 for 2026 and Loi de finances n° 60-26 from 2027, art. 7-I and 7-IV-14°)
  - Article 160 bis (rental withholding)
  - Article 241 bis-I (annual reconciliation and automatic refund; BO page *point à vérifier*)
  - Article 247-XXXXVII (2027–2030 transitional schedules, Loi de finances n° 60-26)
- Historical finance laws (visual *Bulletin officiel* reading):
  - [Loi de finances n° 43-06 pour 2007, BO n° 5487 bis](https://www.sgg.gov.ma/BO/bo_fr/2007/bo_5487-bis_fr.pdf#page=33) (arts. 28, 63–65, 73 and 160 bis, PDF pages 22 and 33–36)
  - [Loi de finances n° 38-07 pour 2008, BO n° 5591 bis](https://www.sgg.gov.ma/BO/bo_fr/2007/bo_5591-bis_fr.pdf#page=10) (arts. 25 and 73, PDF pages 8–10)
  - [Loi de finances n° 48-09 pour 2010, BO n° 5800 bis](https://www.sgg.gov.ma/BO/bo_fr/2009/bo_5800-bis_fr.pdf#page=10) (arts. 63-II, 64-II, 73-II and 247-II, PDF pages 9–10 and 19–20)
  - [Loi de finances n° 43-10 pour 2011, BO n° 5904 bis](https://www.sgg.gov.ma/BO/bo_fr/2010/bo_5904_fr.pdf#page=15) (art. 73-II-C, PDF pages 15 and 21)
  - [Loi de finances n° 22-12 pour 2012, BO n° 6048](https://www.sgg.gov.ma/BO/bo_fr/2012/bo_6048_fr.pdf#page=8) (arts. 63-II and 65, PDF pages 8 and 13)
  - [Loi de finances n° 115-12 pour 2013, BO n° 6113 bis](https://www.sgg.gov.ma/BO/bo_fr/2012/bo_6113-bis_fr.pdf#page=63) (art. 73-II-C-3°, PDF pages 63 and 73)
  - [Loi de finances n° 100-14 pour 2015, BO n° 6320 bis](https://www.sgg.gov.ma/BO/bo_fr/2014/BO_6320-bis_Fr.pdf#page=7) (art. 6-I, PDF page 7)
  - [Loi de finances n° 80-18 pour 2019, BO n° 6736 bis](https://www.sgg.gov.ma/BO/bo_fr/2018/BO_6736-bis_Fr.pdf#page=13) (arts. 63-I and 64-III, PDF pages 13–14 and 28–29)
  - [Loi de finances n° 50-22 pour 2023, BO n° 7154 bis](https://www.sgg.gov.ma/BO/FR/2873/2022/BO_7154-bis_Fr.pdf#page=30) (arts. 63-II-B and 73-II, PDF pages 24, 30–31 and 39–40)
  - [Loi de finances n° 60-24 pour 2025, BO n° 7362](https://www.sgg.gov.ma/BO/FR/2873/2024/BO_7362_fr.pdf#page=31) (arts. 64-IV, 73-II-F-12° and 160 bis, PDF pages 31, 36, 39 and 43)
- [Loi de finances n° 60-26 pour l'année budgétaire 2027, BO n° 7568 bis du 11 décembre 2026 (texte arabe)](https://www.sgg.gov.ma/BO/AR/3111/2026/BO_7568-bis_Ar.pdf)

## Tests

`openfisca_morocco/tests/impot_revenu_categories.yaml` covers the professional
base, the two rental withholding rates with the 120,000 DH boundary, the
40,000 DH exemption and its 42,000 DH edge, the 2027 60,000 DH threshold and
the 60,001 DH and 120,000 DH reconciliation cases, the 20 % liberatory rental
option, a professional deficit that cannot offset rental income, a credit that
binds, the 2026 family deduction and its six-person cap, the four liberatory
capital taxes (including the 2007/2013/2025 historical dividend rates and the
2027 rate), and a two-person household with mixed professional, rental and
dividend income, together with dated historical boundary cases.

`test_ir_regularisation.py` and `test_ir_mensuel.py` cover the annual
reconciliation outputs, refunds, the cotisation minimale complement, zero and
pre-2007 guards, multi-person and 500-person vectorisation;
`test_ir_charges_famille.py` covers the art. 74-II dependent eligibility and
age/income/study/disability boundaries; `test_ir_services_client_unique.py`
covers the single-client service withholding thresholds, rates, eligibility,
liberatory exclusion and 500-person vectorisation.

`ir_regimes_professionnels.yaml` covers both CPU coefficient bands, the
complementary duty, both auto-entrepreneur ceilings, the simplified abatement,
the loss carry-forward and the 2023 and 2026–2027 single-client service
withholding cases. `ir_deductions_globales.yaml` covers each art. 28 ceiling,
the pre-2015 retirement rules and the 20 % rental option. `ir_patrimoine.yaml`
covers the property profit computation, the historical exemptions and
thresholds, the foreign-income base and the foreign capital rates.

`openfisca_morocco/tests/test_ir_historical.py` checks the 2027–2031 annual and
monthly schedules, the 2007–2025 non-salary parameter anchors and transitions,
2007 property and deduction simulations, the 2012/2013/2023 property threshold
and residence changes, the 2008–2011 foreign income and capital rules and the
2025 rental option. `openfisca_morocco/tests/test_ir_categories_gating.py`
checks the start-year guards and dated category transitions, including the
2007/2014/2022/2026 regression years; `test_ir_deductions_election.py` checks
the salary-only and mixed-income article 28 elections before and after 2015;
`test_debuts_modelisation.py` checks the `debuts_modelisation` constants.
