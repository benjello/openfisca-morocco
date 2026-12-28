"""Impôt sur les sociétés (IS) et cotisation minimale (CM).

Sources : Code Général des Impôts (édition 2026), articles 19 et 144, et lois
de finances 2007 à 2026 pour l'historique.

IS (article 19) :
- historique 2007–2022 : taux droit commun 35 % (2007) puis 30 % (2008–2015),
  financiers 39,6 % puis 37 % ; taux réduit de 15 % si CA <= 3 000 000 DH HT
  (2011–2012), de 10 % si bénéfice <= 300 000 DH (2013–2015) ; barème
  proportionnel 10/20/30/31 % (2016–2017), progressif par tranches
  10/20/31 % (17,5 % en 2019) (2018–2021), puis proportionnel 10/20/31 %
  (2022). Les taux sectoriels et temporaires (liste sectorielle, ZFE, offshore,
  secteurs listés 2019–2022, industrie 2020–2022) sont hors périmètre ;
- à compter de 2023 (convergence 2023–2026) : 20 % pour les bénéfices
  inférieurs à 100 000 000 DH, sous réserve que le bénéfice soit resté sous ce
  seuil pendant trois exercices consécutifs ; 35 % à partir de
  100 000 000 DH, sous réserve des exclusions de l'article 19-I-B (Casablanca
  Finance City, zones d'accélération industrielle, convention d'investissement
  d'au moins 1,5 milliard de DH) ; 40 % pour les établissements de crédit et
  organismes assimilés, Bank Al-Maghrib, la Caisse de dépôt et de gestion et les
  entreprises d'assurances et de réassurance (article 19-I-C), à l'exclusion, à
  compter des exercices ouverts au 1er janvier 2026 et pendant cinq exercices
  consécutifs à compter du premier exercice d'exploitation, des institutions de
  microfinance constituées sous forme de société anonyme ayant bénéficié de
  l'apport des éléments d'actif et du passif des associations de microfinance
  (LF n° 50-25 pour 2026, art. 7-I et IV-4, BO n° 7465 bis pp. 3832 et 3841).
- `benefice_atteint_100m` est faux avant 2023 : le seuil de 100 000 000 DH est
  propre au régime de convergence.

CM (article 144) : assise sur le chiffre d'affaires hors taxes et les autres
produits d'exploitation et financiers. Taux normal 0,50 % (2007–2018), 0,75 %
(2019), 0,50 % (2020–2022, avec modulation 0,60 % en cas de résultat courant
hors amortissement négatif sur deux exercices consécutifs et 0,40 % en 2022 si
ce résultat est positif), 0,25 % depuis 2023 ; taux réduit 0,25 % de 2007 à
2022 puis 0,15 % pour les ventes des produits listés (médicaments ajoutés en
2019) ; minimum de 1 500 DH de 2007 à 2013 puis 3 000 DH depuis 2014 pour les
sociétés. Le taux de 6 % (4 % depuis 2023) des professions des articles
89-I-12° et 91-VI-1° vise les contribuables soumis à l'IR ; il ne s'applique
pas à l'entité `Company`.

Le modèle ne reconstitue pas le bénéfice fiscal à partir de la comptabilité :
`benefice_fiscal` est une entrée. La condition des trois exercices et les
exclusions du taux de 35 % sont des affirmations de l'appelant. L'exonération
de CM des 36 premiers mois (plafonnée à 60 mois depuis la constitution) est
également une entrée, `exonere_cotisation_minimale` ; les dates de constitution
et de début d'exploitation ne sont pas des inputs. Les modulations de CM
2020–2022 supposent des indicateurs explicitement fournis par l'appelant.
"""

from numpy import (
    clip,
    maximum as max_,
    minimum as min_,
    where,
    zeros_like,
)
from openfisca_core.periods import YEAR
from openfisca_core.variables import Variable

from openfisca_morocco.debuts_modelisation import (
    DEBUT_CM_TAUX_MAJORE,
    DEBUT_CM_TAUX_REDUIT_RESULTAT_POSITIF,
    DEBUT_COTISATION_MINIMALE_IS,
    DEBUT_IMPOT_SOCIETES,
    DEBUT_IS_BAREME_TRANCHES,
    DEBUT_IS_TAUX_PROGRESSIFS,
    DEBUT_IS_TAUX_PROPORTIONNELS_2022,
    DEBUT_REFORME_IS_2023,
    DEBUT_TAUX_REDUIT_BENEFICE,
    DEBUT_TAUX_REDUIT_CA,
)
from openfisca_morocco.entities import Company


def _taux_proportionnel(benefice, params):
    """Barème proportionnel à trois tranches (2022 et convergence 2023+)."""
    return where(
        benefice <= params.seuil_tranche_1,
        params.taux_normal_tranche_1,
        where(
            benefice <= params.seuil_tranche_2,
            params.taux_normal,
            params.taux_normal_tranche_3,
        ),
    )


def _impot_progressif(benefice, params):
    """IS progressif par tranches (2018–2021) : somme des tranches taxées."""
    base = max_(benefice, 0)
    tranche_1 = min_(base, params.seuil_tranche_1) * params.taux_normal_tranche_1
    tranche_2 = (
        min_(
            max_(base - params.seuil_tranche_1, 0),
            params.seuil_tranche_2 - params.seuil_tranche_1,
        )
        * params.taux_normal
    )
    tranche_3 = max_(base - params.seuil_tranche_2, 0) * params.taux_normal_tranche_3
    return tranche_1 + tranche_2 + tranche_3


def _taux_moyen_progressif(benefice, params):
    """Taux effectif moyen du barème progressif 2018–2021."""
    impot = _impot_progressif(benefice, params)
    return where(
        benefice > 0,
        impot / where(benefice > 0, benefice, 1.0),
        0.0,
    )


class benefice_fiscal(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Bénéfice net fiscal de l'exercice (négatif en cas de déficit)"
    reference = "https://www.tax.gov.ma"  # CGI, article 19


class chiffre_affaires_annuel(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Chiffre d'affaires annuel hors taxes"
    reference = "https://www.tax.gov.ma"  # CGI, article 144-I-B


class produits_accessoires_financiers(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Autres produits d'exploitation, produits financiers et subventions "
        "inclus dans la base de la cotisation minimale"
    )
    reference = "https://www.tax.gov.ma"  # CGI, article 144-I-B


class chiffre_affaires_produits_taux_reduit(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Chiffre d'affaires des ventes de produits pétroliers, gaz, beurre, "
        "huile, sucre, farine, eau, électricité et médicaments"
    )
    reference = "https://www.tax.gov.ma"  # CGI, article 144-I-D


class est_etablissement_financier(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    default_value = False
    label = (
        "Établissement de crédit ou organisme assimilé, Bank Al-Maghrib, CDG "
        "ou entreprise d'assurances et de réassurance"
    )
    reference = "https://www.tax.gov.ma"  # CGI, article 19-I-C


class exclusion_taux_financier_microfinance(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    default_value = False
    label = (
        "Institution de microfinance constituée en société anonyme ayant "
        "bénéficié de l'apport d'actif et de passif d'une association de "
        "microfinance, dans ses cinq premiers exercices consécutifs "
        "d'exploitation (exclue du taux de 40 % à compter de 2026)"
    )
    reference = (
        "https://www.sgg.gov.ma/BO/FR/2873/2025/BO_7465-bis_fr.pdf#page=24"
        # LF n° 50-25 pour 2026, art. 7-I (CGI art. 19-I-C al. 2) et art. 7-IV-4
    )


class benefice_sous_seuil_trois_ans(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    default_value = True
    label = (
        "Le bénéfice est resté inférieur à 100 000 000 DH pendant trois "
        "exercices consécutifs"
    )
    reference = "https://www.tax.gov.ma"  # CGI, article 19-I-B


class exclusion_taux_35(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    default_value = False
    label = (
        "Société exclue du taux de 35 % (Casablanca Finance City, zone "
        "d'accélération industrielle ou convention d'investissement)"
    )
    reference = "https://www.tax.gov.ma"  # CGI, article 19-I-B


class exonere_cotisation_minimale(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    default_value = False
    label = (
        "Société exonérée de cotisation minimale au titre des 36 premiers "
        "mois d'exploitation (dans la limite de 60 mois depuis la constitution)"
    )
    reference = "https://www.tax.gov.ma"  # CGI, article 144-I-C


class resultat_courant_hors_amortissement_negatif_deux_exercices(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    default_value = False
    label = (
        "Résultat courant hors amortissement déclaré négatif au titre de deux "
        "exercices consécutifs au-delà de la période d'exonération ; porte le "
        "taux normal de CM à 0,60 % pour les exercices 2020 à 2022"
    )
    reference = (
        "https://www.sgg.gov.ma/BO/bo_fr/2019/BO_6838-bis_Fr.pdf#page=17"
        # LF n° 70-19 pour 2020, CGI art. 144-I-D
    )


class resultat_courant_hors_amortissement_positif(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    default_value = False
    label = (
        "Résultat courant hors amortissement déclaré positif ; porte le taux "
        "normal de CM à 0,40 % pour l'exercice 2022"
    )
    reference = (
        "https://www.sgg.gov.ma/BO/bo_fr/2021/BO_7049-bis_Fr.pdf#page=16"
        # LF n° 76-21 pour 2022, CGI art. 144-I-D
    )


class credit_impot(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Crédits d'impôt imputables sur l'IS"
    reference = "https://www.tax.gov.ma"  # CGI, articles 19 et 144


class benefice_atteint_100m(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    label = (
        "Le bénéfice net atteint 100 000 000 DH (seuil propre au régime de "
        "convergence 2023+ ; faux avant 2023) ; la comparaison par défaut suit "
        "la valeur stockée en float32 et peut être déclarée par l'appelant"
    )
    reference = "https://www.tax.gov.ma"  # CGI, article 19-I-B

    def formula(company, period, parameters):
        if period.start.year < DEBUT_IMPOT_SOCIETES:
            raise ValueError("The corporate tax module is only modelled from 2007.")
        benefice = company("benefice_fiscal", period)
        if period.start.year < DEBUT_REFORME_IS_2023:
            return zeros_like(benefice, dtype=bool)
        return benefice >= parameters(period).impot_societes.taux.seuil_taux_eleve


class taux_is_applique(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "/1"
    label = "Taux d'IS appliqué au bénéfice fiscal"
    reference = "https://www.tax.gov.ma"  # CGI, article 19

    def formula(company, period, parameters):
        annee = period.start.year
        if annee < DEBUT_IMPOT_SOCIETES:
            raise ValueError("The corporate tax module is only modelled from 2007.")
        params = parameters(period).impot_societes.taux
        benefice = company("benefice_fiscal", period)
        est_financier = company("est_etablissement_financier", period)

        if annee < DEBUT_TAUX_REDUIT_CA:
            # 2007–2010 : taux plats droit commun (35 %, 30 %) et financiers
            # (39,6 %, 37 %).
            return where(est_financier, params.taux_financier, params.taux_normal)

        if annee < DEBUT_TAUX_REDUIT_BENEFICE:
            # 2011–2012 : taux réduit de 15 % si CA <= 3 000 000 DH HT.
            ca = company("chiffre_affaires_annuel", period)
            taux_non_financier = where(
                ca <= params.seuil_chiffre_affaires_taux_reduit,
                params.taux_reduit_chiffre_affaires_3m,
                params.taux_normal,
            )
            return where(est_financier, params.taux_financier, taux_non_financier)

        if annee < DEBUT_IS_BAREME_TRANCHES:
            # 2013–2015 : taux réduit de 10 % si bénéfice <= 300 000 DH.
            taux_non_financier = where(
                benefice <= params.seuil_tranche_1,
                params.taux_reduit_benefice_300k,
                params.taux_normal,
            )
            return where(est_financier, params.taux_financier, taux_non_financier)

        if annee < DEBUT_IS_TAUX_PROGRESSIFS:
            # 2016–2017 : barème proportionnel à quatre tranches.
            taux_non_financier = where(
                benefice <= params.seuil_tranche_1,
                params.taux_normal_tranche_1,
                where(
                    benefice <= params.seuil_tranche_2,
                    params.taux_normal,
                    where(
                        benefice <= params.seuil_tranche_3,
                        params.taux_normal_tranche_3,
                        params.taux_tranche_4,
                    ),
                ),
            )
            return where(est_financier, params.taux_financier, taux_non_financier)

        if annee < DEBUT_IS_TAUX_PROPORTIONNELS_2022:
            # 2018–2021 : barème progressif par tranches ; le taux exposé est
            # le taux effectif moyen pour conserver
            # is_theorique = bénéfice * taux_is_applique.
            return where(
                est_financier,
                params.taux_financier,
                _taux_moyen_progressif(benefice, params),
            )

        if annee < DEBUT_REFORME_IS_2023:
            # 2022 : retour au barème proportionnel à trois tranches.
            taux_non_financier = _taux_proportionnel(benefice, params)
            return where(est_financier, params.taux_financier, taux_non_financier)

        # 2023+ : régime de convergence (seuil de 100 000 000 DH).
        au_dessus = company("benefice_atteint_100m", period)
        taux_eleve = (au_dessus | ~company("benefice_sous_seuil_trois_ans", period)) & (
            ~company("exclusion_taux_35", period)
        )
        taux_normal_applique = _taux_proportionnel(benefice, params)
        exclu_financier = company(
            "exclusion_taux_financier_microfinance", period
        ) & bool(params.exclusion_microfinance_en_vigueur)
        return where(
            est_financier & (~exclu_financier),
            params.taux_financier,
            where(taux_eleve, params.taux_eleve, taux_normal_applique),
        )


class is_theorique(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Impôt sur les sociétés théorique sur le bénéfice fiscal"
    reference = "https://www.tax.gov.ma"  # CGI, article 19

    def formula(company, period, parameters):
        annee = period.start.year
        if annee < DEBUT_IMPOT_SOCIETES:
            raise ValueError("The corporate tax module is only modelled from 2007.")
        benefice = company("benefice_fiscal", period)
        if DEBUT_IS_TAUX_PROGRESSIFS <= annee < DEBUT_IS_TAUX_PROPORTIONNELS_2022:
            params = parameters(period).impot_societes.taux
            est_financier = company("est_etablissement_financier", period)
            return where(
                est_financier,
                max_(benefice, 0) * params.taux_financier,
                _impot_progressif(benefice, params),
            )
        return max_(benefice, 0) * company("taux_is_applique", period)


class base_cotisation_minimale(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Base de la cotisation minimale (chiffre d'affaires et autres produits)"
    reference = "https://www.tax.gov.ma"  # CGI, article 144-I-B

    def formula(company, period, parameters):
        return max_(company("chiffre_affaires_annuel", period), 0) + max_(
            company("produits_accessoires_financiers", period), 0
        )


class cotisation_minimale(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Cotisation minimale due par la société"
    reference = "https://www.tax.gov.ma"  # CGI, article 144

    def formula(company, period, parameters):
        annee = period.start.year
        if annee < DEBUT_COTISATION_MINIMALE_IS:
            raise ValueError(
                "The cotisation minimale module is only modelled from 2007."
            )
        params = parameters(period).impot_societes.cotisation_minimale
        ca = max_(company("chiffre_affaires_annuel", period), 0)
        produits = max_(company("produits_accessoires_financiers", period), 0)
        reduit = clip(company("chiffre_affaires_produits_taux_reduit", period), 0, ca)
        if DEBUT_CM_TAUX_MAJORE <= annee < DEBUT_REFORME_IS_2023:
            negatif = company(
                "resultat_courant_hors_amortissement_negatif_deux_exercices",
                period,
            )
            if annee >= DEBUT_CM_TAUX_REDUIT_RESULTAT_POSITIF:
                positif = company("resultat_courant_hors_amortissement_positif", period)
                # Les deux indicateurs sont supposés exclusifs ; le malus de
                # 0,60 % prime en cas de double saisie.
                taux_normal = where(
                    negatif,
                    params.taux_majore,
                    where(
                        positif,
                        params.taux_reduit_resultat_positif,
                        params.taux_normal,
                    ),
                )
            else:
                taux_normal = where(negatif, params.taux_majore, params.taux_normal)
        else:
            taux_normal = params.taux_normal
        cm = (
            reduit * params.taux_produits_reduits
            + (ca + produits - reduit) * taux_normal
        )
        return where(
            company("exonere_cotisation_minimale", period),
            0.0,
            max_(cm, params.minimum_societe),
        )


class is_du_brut(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = "IS dû avant imputation des crédits (maximum de l'IS et de la CM)"
    reference = "https://www.tax.gov.ma"  # CGI, articles 19 et 144

    def formula(company, period, parameters):
        return max_(
            company("is_theorique", period),
            company("cotisation_minimale", period),
        )


class is_net_a_payer(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = "IS net à payer après imputation des crédits d'impôt"
    reference = "https://www.tax.gov.ma"  # CGI, articles 19 et 144

    def formula(company, period, parameters):
        return max_(
            company("is_du_brut", period) - max_(company("credit_impot", period), 0),
            0,
        )
