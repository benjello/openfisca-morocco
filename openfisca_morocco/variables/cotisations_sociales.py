"""Cotisations sociales obligatoires (CNSS, AMO) et charges patronales.

Pipeline encodé à partir des textes officiels (Bulletin officiel)
et des textes législatifs et réglementaires suivants :
- Dahir portant loi n° 1-72-184 du 27 juillet 1972 relatif au régime de sécurité sociale
  (prestations familiales, court terme, long terme)
- Décret n° 2-01-2723 du 12 mars 2002 (BO n° 4988) fixant le plafond des rémunérations soumises
  à cotisation CNSS à 6 000 DH par mois
- Loi n° 03-14 et Décret n° 2-14-14 relatifs à l'indemnité pour perte d'emploi (IPE)
- Loi n° 30-97 relative à la taxe de formation professionnelle (TFP, 1,60 % patronale)
- Loi n° 65-00 portant Code de la Couverture Médicale de Base (art. 106, 107,
  113 et 147 : assiette, taux fixé par décret, charge patronale exclusive et
  entrée en vigueur)
- Décret n° 2-05-734 du 18 juillet 2005, modifié par Décret n° 2-07-233 du
  28 juin 2007 et Décret n° 2-14-707 du 10 novembre 2014 (AMO : cotisation de
  base de 4 % répartie à parts égales en 2006 puis 4,52 % à compter de 2016 ;
  participation patronale de solidarité de 1 % en 2006, 1,5 % du 1er août 2007
  au 31 décembre 2015 et 1,85 % à compter du 1er janvier 2016)

Toutes les cotisations sociales sont calculées pour des périodes MENSUELLES (MONTH),
conformément à la périodicité de paie et de déclaration légale au Maroc.
"""

from numpy import clip, minimum as min_, where
from openfisca_core.holders import set_input_divide_by_period
from openfisca_core.periods import MONTH
from openfisca_core.variables import Variable

from openfisca_morocco.entities import Person


class salaire_brut(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    set_input = set_input_divide_by_period
    unit = "currency-MAD"
    label = (
        "Rémunération brute mensuelle soumise à cotisations sociales, y compris "
        "indemnités, primes et avantages en argent ou en nature"
    )
    reference = (
        "https://www.sgg.gov.ma/BO/bo_fr/2002/bo_4988_fr.pdf"  # Dahir 1-72-184, art. 19
    )

    # Entrée : l'article 19 assied les cotisations sur l'ensemble des
    # rémunérations, y compris les indemnités, primes, gratifications et tous
    # autres avantages en argent ou en nature. Contrairement à l'IR, aucune
    # indemnité de frais n'est écartée de cette assiette ; l'appelant y agrège
    # donc le brut complet, plafond appliqué ensuite par les formules.


class cotisation_cnss_salarie(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = (
        "Cotisation CNSS salariale mensuelle plafonnée (court terme, long terme, IPE)"
    )
    reference = "https://www.sgg.gov.ma/BO/bo_fr/2002/bo_4988_fr.pdf"  # Dahir 1-72-184, art. 19 ; Décret 2-01-2723 ; Loi 03-14

    def formula(person, period, parameters):
        base = person("salaire_brut", period)
        plafond = parameters(
            period
        ).prestations_sociales.cotisations.cnss.plafond_mensuel
        base_plafonnee = min_(base, plafond)
        taux = (
            parameters(period).prestations_sociales.cotisations.cnss.court_terme.salarie
            + parameters(
                period
            ).prestations_sociales.cotisations.cnss.long_terme.salarie
            + parameters(
                period
            ).prestations_sociales.cotisations.cnss.indemnite_perte_emploi.salarie
        )
        return base_plafonnee * taux


class cotisation_amo_salarie(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Cotisation AMO salariale mensuelle sans plafond"
    reference = "https://www.sgg.gov.ma/BO/bo_fr/2002/bo_5058_fr.pdf#page=19"  # Loi 65-00, art. 106, 107 et 147 ; Décrets 2-05-734, 2-07-233 et 2-14-707

    def formula(person, period, parameters):
        base = person("salaire_brut", period)
        taux = parameters(period).prestations_sociales.cotisations.amo.base.salarie
        return base * taux


class cotisations_sociales_salarie(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Total des cotisations sociales salariales mensuelles (CNSS + AMO)"
    reference = "https://www.sgg.gov.ma/BO/bo_fr/2002/bo_4988_fr.pdf"

    def formula(person, period, parameters):
        return person("cotisation_cnss_salarie", period) + person(
            "cotisation_amo_salarie", period
        )


class cotisation_cnss_employeur(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Cotisation CNSS patronale mensuelle (prestations familiales, court et long terme, TFP, IPE)"
    reference = "https://www.sgg.gov.ma/BO/bo_fr/2002/bo_4988_fr.pdf"  # Dahir 1-72-184 ; Décret 2-01-2723 ; Décret 2-08-359 (6,40 %) ; Décret 2-73-633 / 2-86-820 ; Loi 03-14

    def formula(person, period, parameters):
        base = person("salaire_brut", period)
        plafond = parameters(
            period
        ).prestations_sociales.cotisations.cnss.plafond_mensuel
        base_plafonnee = min_(base, plafond)
        taux_plafonne = (
            parameters(
                period
            ).prestations_sociales.cotisations.cnss.court_terme.employeur
            + parameters(
                period
            ).prestations_sociales.cotisations.cnss.long_terme.employeur
            + parameters(
                period
            ).prestations_sociales.cotisations.cnss.indemnite_perte_emploi.employeur
        )
        taux_deplafonne = (
            parameters(
                period
            ).prestations_sociales.cotisations.cnss.prestations_familiales.employeur
            + parameters(
                period
            ).prestations_sociales.cotisations.cnss.taxe_formation_professionnelle.employeur
        )
        return base_plafonnee * taux_plafonne + base * taux_deplafonne


class cotisation_amo_employeur(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Cotisation AMO patronale mensuelle sans plafond (base + solidarité)"
    reference = "https://www.sgg.gov.ma/BO/bo_fr/2002/bo_5058_fr.pdf#page=19"  # Loi 65-00, art. 106, 107, 113 et 147 ; Décrets 2-05-734, 2-07-233 et 2-14-707

    def formula(person, period, parameters):
        base = person("salaire_brut", period)
        taux = (
            parameters(period).prestations_sociales.cotisations.amo.base.employeur
            + parameters(
                period
            ).prestations_sociales.cotisations.amo.solidarite.employeur
        )
        return base * taux


class cotisations_sociales_employeur(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Total des cotisations et contributions sociales patronales mensuelles"
    reference = "https://www.sgg.gov.ma/BO/bo_fr/2002/bo_4988_fr.pdf"

    def formula(person, period, parameters):
        return person("cotisation_cnss_employeur", period) + person(
            "cotisation_amo_employeur", period
        )


class cout_employeur(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Coût global employeur mensuel (salaire brut + cotisations patronales)"
    reference = "https://www.sgg.gov.ma/BO/bo_fr/2002/bo_4988_fr.pdf"

    def formula(person, period, parameters):
        return person("salaire_brut", period) + person(
            "cotisations_sociales_employeur", period
        )


class cotisation_amo_pension_cnss(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Cotisation AMO mensuelle prélevée sur les pensions CNSS (à la charge du pensionné)"
    reference = "https://www.sgg.gov.ma/BO/bo_fr/2005/bo_5344_fr.pdf#page=6"  # Décret 2-05-734, art. 3 ; Décret 2-14-707 ; Loi 65-00, art. 107 et 112

    # Taux × montant global des pensions de base CNSS (vieillesse, invalidité,
    # survivants), sans plancher ni plafond, due seulement si ce montant atteint
    # le seuil mensuel. Le seuil agricole (910 DH) s'applique si
    # secteur_agricole est vrai pour le mois, variable définie pour les salariés
    # et réutilisée ici comme secteur de la carrière du pensionné.
    def formula(person, period, parameters):
        params = parameters(
            period
        ).prestations_sociales.cotisations.amo.pensions.secteur_prive
        pensions = (
            person("pension_vieillesse_cnss", period)
            + person("pension_invalidite_cnss", period)
            + person("pension_survivants_cnss", period)
        )
        seuil = where(
            person("secteur_agricole", period),
            params.seuil_mensuel_agricole,
            params.seuil_mensuel,
        )
        return where(pensions >= seuil, params.taux * pensions, 0.0)


class cotisation_amo_pension_rcar(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Cotisation AMO mensuelle prélevée sur la pension RCAR (à la charge du pensionné)"
    reference = "https://www.sgg.gov.ma/BO/bo_fr/2005/bo_5344_fr.pdf#page=7"  # Décret 2-05-735, art. 2 ; Loi 65-00, art. 107 et 112

    # 2,5 % de la pension, bornée à 70 DH minimum et 400 DH maximum par mois.
    # Les pensions de la CMR ne sont pas modélisées : seule la pension RCAR
    # entre dans l'assiette.
    def formula(person, period, parameters):
        params = parameters(
            period
        ).prestations_sociales.cotisations.amo.pensions.secteur_public
        pension = person("pension_retraite_rcar", period)
        cotisation = clip(
            params.taux * pension, params.minimum_mensuel, params.plafond_mensuel
        )
        return where(pension > 0, cotisation, 0.0)


class cotisation_amo_pensions(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Cotisation AMO mensuelle totale prélevée sur les pensions (CNSS et RCAR)"
    reference = "https://www.sgg.gov.ma/BO/bo_fr/2005/bo_5344_fr.pdf#page=6"  # Décrets 2-05-734 (art. 3) et 2-05-735 (art. 2)

    def formula(person, period, parameters):
        return person("cotisation_amo_pension_cnss", period) + person(
            "cotisation_amo_pension_rcar", period
        )
