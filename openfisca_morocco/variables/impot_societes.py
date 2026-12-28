"""Impôt sur les sociétés (IS) et cotisation minimale (CM).

Sources : Code Général des Impôts, articles 9, 16, 19 et 144, lus dans les
Bulletins officiels des lois de finances 2007 à 2026 (références datées portées
par les paramètres et les variables).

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
  (LF n° 50-25 pour 2026, art. 7-I et IV-4, BO n° 7465 bis pp. 3832 et 3841) ;
- option forfaitaire de l'article 16 (art. 19-III-A) : 8 % du montant hors TVA
  des marchés de travaux, de construction ou de montage, prioritaire sur tous
  les barèmes ; ces sociétés sont exclues de la cotisation minimale
  (art. 144-I-A) ;
- `benefice_atteint_100m` est faux avant 2023 : le seuil de 100 000 000 DH est
  propre au régime de convergence.

CM (article 144) : assise sur le chiffre d'affaires hors taxes et les autres
produits d'exploitation et financiers. Taux normal 0,50 % (2007–2018), 0,75 %
(2019), 0,50 % (2020–2022, avec modulation 0,60 % en cas de résultat courant
hors amortissement négatif sur deux exercices consécutifs et 0,40 % en 2022 si
ce résultat est positif), 0,25 % depuis 2023 ; taux réduit 0,25 % de 2007 à
2022 puis 0,15 % pour les ventes des produits listés (médicaments ajoutés en
2019) ; minimum de 1 500 DH de 2007 à 2013 puis 3 000 DH depuis 2014 pour les
sociétés. L'exonération de démarrage (art. 144-I-C-1°) est calculée à partir
des dates de constitution et de début d'exploitation, hors concessionnaires de
service public ; elle reste surchargeable. La cessation temporaire
(art. 144-I-C-3° et 150 bis) écarte seulement le minimum. Le taux de 6 %
(4 % depuis 2023) des professions des articles 89-I-12° et 91-VI-1° vise les
contribuables soumis à l'IR ; il ne s'applique pas à l'entité `Company`.

Limites : le modèle ne reconstitue pas le bénéfice fiscal à partir de la
comptabilité (`benefice_fiscal` est une entrée). La condition des trois
exercices et le franchissement du seuil de 100 000 000 DH par les produits de
cession d'immobilisations (indicateur dérivé, effet de taux non câblé) restent
des affirmations ou indicateurs séparés. Les excédents de crédit d'impôt sont
exposés comme résidu arithmétique, sans droit au report ou au remboursement.
Les modulations de CM 2020–2022 supposent des indicateurs explicitement fournis
par l'appelant.
"""

from datetime import date

from numpy import (
    clip,
    datetime64,
    maximum as max_,
    minimum as min_,
    where,
    zeros_like,
)
from openfisca_core.periods import ETERNITY, YEAR
from openfisca_core.variables import Variable

from openfisca_morocco.debuts_modelisation import (
    DEBUT_CESSATION_TEMPORAIRE_CM,
    DEBUT_CM_TAUX_MAJORE,
    DEBUT_CM_TAUX_REDUIT_RESULTAT_POSITIF,
    DEBUT_COTISATION_MINIMALE_IS,
    DEBUT_DEROGATION_SEUIL_CESSION_IMMOBILISATIONS,
    DEBUT_IMPOT_SOCIETES,
    DEBUT_IS_BAREME_TRANCHES,
    DEBUT_IS_TAUX_PROGRESSIFS,
    DEBUT_IS_TAUX_PROPORTIONNELS_2022,
    DEBUT_REFORME_IS_2023,
    DEBUT_TAUX_REDUIT_BENEFICE,
    DEBUT_TAUX_REDUIT_CA,
)
from openfisca_morocco.entities import Company

# Date technique par défaut des entrées de date de société : aucune exonération
# de démarrage et aucune fenêtre microfinance ne s'ouvre tant que l'appelant ne
# fournit pas une date réelle.
DATE_SENTINELLE = date(1970, 1, 1)
EPOQUE_DATETIME64 = 1970


def _mois_ecoules(date_evenement, period):
    """Nombre de mois calendaires entre une date d'entrée et le début de période."""
    debut_mois = date_evenement.astype("datetime64[M]")
    periode_mois = datetime64(period.start.date, "M")
    return (periode_mois - debut_mois).astype(int)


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


class option_imposition_forfaitaire_art_16(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    default_value = False
    label = (
        "Société non résidente attributaire de marchés de travaux, de "
        "construction ou de montage ayant opté pour l'imposition forfaitaire "
        "de l'article 16"
    )
    reference = (
        "https://www.sgg.gov.ma/BO/bo_fr/2007/bo_5487-bis_fr.pdf#page=19"
        # LF n° 43-06 pour 2007, CGI art. 16
    )


class montant_marches_art_16_ht(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    default_value = 0.0
    label = (
        "Montant hors TVA des marchés de travaux, de construction ou de "
        "montage visés à l'article 16 (matériaux et équipements incorporés "
        "inclus pour les marchés clés en main)"
    )
    reference = (
        "https://www.sgg.gov.ma/BO/bo_fr/2007/bo_5487-bis_fr.pdf#page=19"
        # LF n° 43-06 pour 2007, CGI art. 16
    )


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


class date_constitution_societe(Variable):
    value_type = date
    entity = Company
    definition_period = ETERNITY
    default_value = DATE_SENTINELLE
    label = (
        "Date de constitution de la société (point de départ du plafond de "
        "60 mois de l'exonération de cotisation minimale)"
    )
    reference = (
        "https://www.sgg.gov.ma/BO/bo_fr/2007/bo_5487-bis_fr.pdf#page=69"
        # LF n° 43-06 pour 2007, CGI art. 144-I-C-1°
    )


class date_debut_exploitation(Variable):
    value_type = date
    entity = Company
    definition_period = ETERNITY
    default_value = DATE_SENTINELLE
    label = (
        "Date de début d'exploitation (départ des 36 mois d'exonération de "
        "cotisation minimale et des cinq exercices d'exclusion microfinance)"
    )
    reference = (
        "https://www.sgg.gov.ma/BO/bo_fr/2007/bo_5487-bis_fr.pdf#page=69"
        # LF n° 43-06 pour 2007, CGI art. 144-I-C-1°
    )


class est_concessionnaire_service_public(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    default_value = False
    label = (
        "Société concessionnaire d'un service public, exclue de l'exonération "
        "de cotisation minimale des 36 premiers mois"
    )
    reference = (
        "https://www.sgg.gov.ma/BO/bo_fr/2007/bo_5487-bis_fr.pdf#page=69"
        # LF n° 43-06 pour 2007, CGI art. 144-I-C-1°
    )


class declaration_cessation_temporaire_art_150_bis(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    default_value = False
    label = (
        "Déclaration de cessation temporaire valable au titre de l'exercice "
        "(art. 150 bis, à compter des exercices ouverts en 2018) : exonère du "
        "minimum de la cotisation minimale, la cotisation calculée sur le "
        "chiffre d'affaires restant due"
    )
    reference = (
        "https://www.sgg.gov.ma/BO/bo_fr/2017/BO_6633-bis_Fr.pdf#page=20"
        # LF n° 68-17 pour 2018, CGI art. 144-I-C-3° (p. 1472) et art. 150 bis
        # (pp. 1482–1483, #page=30 et #page=31), effet #page=33
    )


class est_institution_microfinance_sa_apport(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    default_value = False
    label = (
        "Institution de microfinance constituée en société anonyme ayant "
        "bénéficié de l'apport des éléments d'actif et du passif "
        "d'associations de microfinance"
    )
    reference = (
        "https://www.sgg.gov.ma/BO/FR/2873/2025/BO_7465-bis_fr.pdf#page=24"
        # LF n° 50-25 pour 2026, art. 7-I (CGI art. 19-I-C al. 2)
    )


class exclusion_taux_financier_microfinance(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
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

    def formula(company, period, parameters):
        microfinance = company("est_institution_microfinance_sa_apport", period)
        if period.start.year < DEBUT_REFORME_IS_2023:
            return zeros_like(microfinance, dtype=bool)
        params = parameters(period).impot_societes.taux
        if not bool(params.exclusion_microfinance_en_vigueur):
            return zeros_like(microfinance, dtype=bool)
        date_debut = company("date_debut_exploitation", period)
        debut_renseigne = date_debut != datetime64(DATE_SENTINELLE)
        premier_exercice = (
            date_debut.astype("datetime64[Y]").astype(int) + EPOQUE_DATETIME64
        )
        annee = period.start.year
        dans_fenetre = (
            debut_renseigne
            & (annee >= premier_exercice)
            & (annee < premier_exercice + params.duree_exclusion_microfinance)
        )
        return microfinance & dans_fenetre


class benefice_sous_seuil_trois_ans(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    default_value = True
    label = (
        "Affirmation de l'appelant : le bénéfice est resté inférieur à "
        "100 000 000 DH pendant trois exercices consécutifs"
    )
    reference = "https://www.sgg.gov.ma/BO/FR/2873/2022/BO_7154-bis_Fr.pdf#page=27"
    # LF n° 50-22 pour 2023, CGI art. 19-I-B, p. 2153


class exclusion_taux_35_cfc_service(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    default_value = False
    label = (
        "Société de services titulaire du statut Casablanca Finance City "
        "(art. 6), exclue du taux de 35 %"
    )
    reference = "https://www.sgg.gov.ma/BO/FR/2873/2022/BO_7154-bis_Fr.pdf#page=27"
    # LF n° 50-22 pour 2023, CGI art. 19-I-B-1°, p. 2153


class exclusion_taux_35_zone_acceleration_industrielle(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    default_value = False
    label = (
        "Société exerçant ses activités dans une zone d'accélération "
        "industrielle (art. 6-II-B-8°), exclue du taux de 35 %"
    )
    reference = "https://www.sgg.gov.ma/BO/FR/2873/2022/BO_7154-bis_Fr.pdf#page=27"
    # LF n° 50-22 pour 2023, CGI art. 19-I-B-2°, p. 2153


class exclusion_taux_35_convention_investissement(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    default_value = False
    label = (
        "Société constituée à compter du 1er janvier 2023 liée à l'État par "
        "une convention d'investissement d'au moins 1 500 000 000 DH sur cinq "
        "ans, portant sur des immobilisations corporelles conservées dix ans, "
        "exclue du taux de 35 % (affirmation de l'appelant)"
    )
    reference = "https://www.sgg.gov.ma/BO/FR/2873/2022/BO_7154-bis_Fr.pdf#page=27"
    # LF n° 50-22 pour 2023, CGI art. 19-I-B-3°, p. 2153 (conditions : ≥ 1,5
    # milliard DH sur 5 ans depuis la signature, immobilisations corporelles,
    # conservation 10 ans, état annuel, copie de la convention joint à la
    # première déclaration ; établissements publics et filiales exclus).


class exclusion_taux_35(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    label = (
        "Société exclue du taux de 35 % (Casablanca Finance City, zone "
        "d'accélération industrielle ou convention d'investissement)"
    )
    reference = "https://www.sgg.gov.ma/BO/FR/2873/2022/BO_7154-bis_Fr.pdf#page=27"
    # LF n° 50-22 pour 2023, CGI art. 19-I-B, p. 2153

    def formula(company, period, parameters):
        return (
            company("exclusion_taux_35_cfc_service", period)
            | company("exclusion_taux_35_zone_acceleration_industrielle", period)
            | company("exclusion_taux_35_convention_investissement", period)
        )


class exonere_cotisation_minimale(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    label = (
        "Société exonérée de cotisation minimale au titre des 36 premiers "
        "mois d'exploitation (dans la limite de 60 mois depuis la constitution)"
    )
    reference = (
        "https://www.sgg.gov.ma/BO/bo_fr/2007/bo_5487-bis_fr.pdf#page=69"
        # LF n° 43-06 pour 2007, CGI art. 144-I-C-1°
    )

    def formula(company, period, parameters):
        if period.start.year < DEBUT_COTISATION_MINIMALE_IS:
            raise ValueError(
                "The cotisation minimale module is only modelled from 2007."
            )
        params = parameters(period).impot_societes.cotisation_minimale
        date_debut = company("date_debut_exploitation", period)
        date_constitution = company("date_constitution_societe", period)
        mois_exploitation = _mois_ecoules(date_debut, period)
        mois_constitution = _mois_ecoules(date_constitution, period)
        return (
            ~company("est_concessionnaire_service_public", period)
            & (date_debut != datetime64(DATE_SENTINELLE))
            & (date_constitution != datetime64(DATE_SENTINELLE))
            & (mois_exploitation >= 0)
            & (mois_exploitation < params.duree_exoneration_debut_exploitation_mois)
            & (mois_constitution >= 0)
            & (mois_constitution < params.plafond_exoneration_depuis_constitution_mois)
        )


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


class produits_non_courants_cession_immobilisations_art_9_ic1(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    default_value = 0.0
    label = (
        "Produits non courants de cession ou de retrait d'immobilisations "
        "compris dans le bénéfice fiscal (art. 9-I-C-1°, après abattements de "
        "l'art. 161 et hors opérations de pension de la loi n° 24-01)"
    )
    reference = (
        "https://www.sgg.gov.ma/BO/bo_fr/2007/bo_5487-bis_fr.pdf#page=12"
        # LF n° 43-06 pour 2007, CGI art. 9-I-C-1°
    )


class franchissement_seuil_100m_par_produits_cession_non_courants(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    label = (
        "Le bénéfice franchit le seuil de 100 000 000 DH du fait des produits "
        "non courants de cession d'immobilisations de l'art. 9-I-C-1° "
        "(indicateur arithmétique à compter de 2024 ; l'effet de taux de la "
        "LF 2024 n'est pas câblé)"
    )
    reference = (
        "https://www.sgg.gov.ma/BO/FR/2873/2023/BO_7259-bis_Fr.pdf#page=18"
        # LF n° 55-23 pour 2024, art. 1-I, CGI art. 19-I-B, p. 2928
    )

    def formula(company, period, parameters):
        if period.start.year < DEBUT_IMPOT_SOCIETES:
            raise ValueError("The corporate tax module is only modelled from 2007.")
        benefice = company("benefice_fiscal", period)
        if period.start.year < DEBUT_DEROGATION_SEUIL_CESSION_IMMOBILISATIONS:
            return zeros_like(benefice, dtype=bool)
        seuil = parameters(period).impot_societes.taux.seuil_taux_eleve
        produits = company(
            "produits_non_courants_cession_immobilisations_art_9_ic1", period
        )
        return (
            (benefice >= seuil)
            & (produits > 0)
            & ((benefice - max_(produits, 0)) < seuil)
        )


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
            taux = where(est_financier, params.taux_financier, params.taux_normal)
        elif annee < DEBUT_TAUX_REDUIT_BENEFICE:
            # 2011–2012 : taux réduit de 15 % si CA <= 3 000 000 DH HT.
            ca = company("chiffre_affaires_annuel", period)
            taux_non_financier = where(
                ca <= params.seuil_chiffre_affaires_taux_reduit,
                params.taux_reduit_chiffre_affaires_3m,
                params.taux_normal,
            )
            taux = where(est_financier, params.taux_financier, taux_non_financier)
        elif annee < DEBUT_IS_BAREME_TRANCHES:
            # 2013–2015 : taux réduit de 10 % si bénéfice <= 300 000 DH.
            taux_non_financier = where(
                benefice <= params.seuil_tranche_1,
                params.taux_reduit_benefice_300k,
                params.taux_normal,
            )
            taux = where(est_financier, params.taux_financier, taux_non_financier)
        elif annee < DEBUT_IS_TAUX_PROGRESSIFS:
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
            taux = where(est_financier, params.taux_financier, taux_non_financier)
        elif annee < DEBUT_IS_TAUX_PROPORTIONNELS_2022:
            # 2018–2021 : barème progressif par tranches ; le taux exposé est
            # le taux effectif moyen pour conserver
            # is_theorique = bénéfice * taux_is_applique.
            taux = where(
                est_financier,
                params.taux_financier,
                _taux_moyen_progressif(benefice, params),
            )
        elif annee < DEBUT_REFORME_IS_2023:
            # 2022 : retour au barème proportionnel à trois tranches.
            taux_non_financier = _taux_proportionnel(benefice, params)
            taux = where(est_financier, params.taux_financier, taux_non_financier)
        else:
            # 2023+ : régime de convergence (seuil de 100 000 000 DH).
            au_dessus = company("benefice_atteint_100m", period)
            taux_eleve = (
                au_dessus | ~company("benefice_sous_seuil_trois_ans", period)
            ) & ~company("exclusion_taux_35", period)
            taux_normal_applique = _taux_proportionnel(benefice, params)
            exclu_financier = company(
                "exclusion_taux_financier_microfinance", period
            ) & bool(params.exclusion_microfinance_en_vigueur)
            taux = where(
                est_financier & (~exclu_financier),
                params.taux_financier,
                where(taux_eleve, params.taux_eleve, taux_normal_applique),
            )

        # L'option de l'article 16 prime sur tous les barèmes.
        return where(
            company("option_imposition_forfaitaire_art_16", period),
            params.taux_forfaitaire_art_16,
            taux,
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
        params = parameters(period).impot_societes.taux
        benefice = company("benefice_fiscal", period)
        if DEBUT_IS_TAUX_PROGRESSIFS <= annee < DEBUT_IS_TAUX_PROPORTIONNELS_2022:
            est_financier = company("est_etablissement_financier", period)
            impot_ordinaire = where(
                est_financier,
                max_(benefice, 0) * params.taux_financier,
                _impot_progressif(benefice, params),
            )
        else:
            impot_ordinaire = max_(benefice, 0) * company("taux_is_applique", period)
        montant_marches = max_(company("montant_marches_art_16_ht", period), 0)
        impot_forfaitaire = montant_marches * params.taux_forfaitaire_art_16
        return where(
            company("option_imposition_forfaitaire_art_16", period),
            impot_forfaitaire,
            impot_ordinaire,
        )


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
        exonere = company("exonere_cotisation_minimale", period)
        cessation = company("declaration_cessation_temporaire_art_150_bis", period) & (
            annee >= DEBUT_CESSATION_TEMPORAIRE_CM
        )
        forfait = company("option_imposition_forfaitaire_art_16", period)
        # La cessation temporaire (art. 144-I-C-3°) écarte seulement le
        # minimum ; l'IS forfaitaire (art. 144-I-A) et l'exonération de
        # démarrage écartent toute la cotisation.
        cm_avec_minimum = where(cessation, cm, max_(cm, params.minimum_societe))
        return where(forfait | exonere, 0.0, cm_avec_minimum)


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


class credit_impot_impute(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Crédit d'impôt effectivement imputé sur l'IS dû (plafonné à l'IS du brut)"
    reference = "https://www.tax.gov.ma"  # CGI, articles 19 et 144

    def formula(company, period, parameters):
        credit = max_(company("credit_impot", period), 0)
        return min_(credit, company("is_du_brut", period))


class credit_impot_non_impute(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Excédent arithmétique de crédit d'impôt non imputé (résidu de "
        "calcul, sans préjuger d'un droit au remboursement ou au report)"
    )
    reference = "https://www.tax.gov.ma"  # CGI, articles 19 et 144

    def formula(company, period, parameters):
        credit = max_(company("credit_impot", period), 0)
        return max_(credit - company("is_du_brut", period), 0)


class is_net_a_payer(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = "IS net à payer après imputation des crédits d'impôt"
    reference = "https://www.tax.gov.ma"  # CGI, articles 19 et 144

    def formula(company, period, parameters):
        return company("is_du_brut", period) - company("credit_impot_impute", period)
