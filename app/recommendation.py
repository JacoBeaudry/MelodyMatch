
import re
import unicodedata

import numpy as np
from rapidfuzz import fuzz, process
from scipy.sparse import csr_matrix


def normaliser_texte(texte):
    texte = str(texte).casefold().strip()

    texte = unicodedata.normalize("NFKD", texte)
    texte = "".join(
        caractere
        for caractere in texte
        if not unicodedata.combining(caractere)
    )

    texte = re.sub(r"[^a-z0-9]", " ", texte)
    texte = re.sub(r"\s+", " ", texte)

    return texte.strip()


def trouver_correspondance(titre, artiste, catalogue):

    titre_normalise = normaliser_texte(titre)
    artiste_normalise = normaliser_texte(artiste)

    # Vérifier d'abord une correspondance exacte normalisée
    cle = (titre_normalise, artiste_normalise)

    if cle in catalogue["correspondances_exactes"]:
        return catalogue["correspondances_exactes"][cle]

    # Trouver les artistes les plus proches
    resultats_artistes = process.extract(
        artiste_normalise,
        catalogue["artistes"],
        scorer=fuzz.ratio,
        limit=2,
        score_cutoff=86
    )

    if not resultats_artistes:
        return None

    meilleur_artiste, score_artiste, _ = resultats_artistes[0]

    # Refuser les correspondances ambiguës
    if (
        len(resultats_artistes) > 1
        and score_artiste - resultats_artistes[1][1] < 4
    ):
        return None

    # Chercher le titre uniquement chez cet artiste
    titres = catalogue["titres_par_artiste"][meilleur_artiste]

    resultats_titres = process.extract(
        titre_normalise,
        list(titres.keys()),
        scorer=fuzz.ratio,
        limit=2,
        score_cutoff=86
    )

    if not resultats_titres:
        return None

    meilleur_titre, score_titre, _ = resultats_titres[0]

    # Refuser les titres trop similaires entre eux
    if (
        len(resultats_titres) > 1
        and score_titre - resultats_titres[1][1] < 4
    ):
        return None

    return titres[meilleur_titre]


def generer_recommandations(artefact, profil_utilisateur, nombre=10):

    # Valider les données reçues
    if not isinstance(profil_utilisateur, list) or not profil_utilisateur:
        raise ValueError(
            "Le profil doit contenir une liste de chansons non vide."
        )

    if not all(isinstance(chanson, str) for chanson in profil_utilisateur):
        raise ValueError(
            "Chaque chanson doit être représentée par du texte."
        )

    if not isinstance(nombre, int) or isinstance(nombre, bool) or nombre < 1:
        raise ValueError(
            "Le nombre de recommandations doit être supérieur à zéro."
        )

    # Récupérer les données du modèle
    knn = artefact["modele"]
    song_names = artefact["song_names"]
    user_ids = artefact["user_ids"]
    chansons_par_utilisateur = artefact["chansons_par_utilisateur"]

    # Préparer le catalogue pour la recherche
    catalogue = {
        "correspondances_exactes": {},
        "artistes": [],
        "titres_par_artiste": {}
    }

    for nom in song_names:

        parties = str(nom).split(" — ", 1)

        if len(parties) != 2:
            continue

        titre_catalogue, artiste_catalogue = parties

        titre_normalise = normaliser_texte(titre_catalogue)
        artiste_normalise = normaliser_texte(artiste_catalogue)

        cle = (titre_normalise, artiste_normalise)

        catalogue["correspondances_exactes"].setdefault(cle, nom)

        if artiste_normalise not in catalogue["titres_par_artiste"]:
            catalogue["titres_par_artiste"][artiste_normalise] = {}

        catalogue["titres_par_artiste"][artiste_normalise].setdefault(
            titre_normalise, nom
        )

    catalogue["artistes"] = list(
        catalogue["titres_par_artiste"].keys()
    )

    # Trouver les chansons du profil dans le catalogue
    chansons_disponibles = []
    chansons_introuvables = []

    for chanson in profil_utilisateur:

        # Accepter les tirets normaux, moyens et longs
        parties = re.split(
            r"\s+[—–-]\s+",
            chanson.strip(),
            maxsplit=1
        )

        if len(parties) != 2:
            chansons_introuvables.append(chanson)
            continue

        titre, artiste = parties

        nom_trouve = trouver_correspondance(
            titre,
            artiste,
            catalogue
        )

        if nom_trouve is not None:
            if nom_trouve not in chansons_disponibles:
                chansons_disponibles.append(nom_trouve)
        else:
            chansons_introuvables.append(chanson)

    # Vérifier qu'au moins une chanson est reconnue
    if not chansons_disponibles:
        raise ValueError("Aucune chanson du profil n'a été reconnue.")

    # Créer le vecteur du profil
    indices_chansons = [
        song_names.get_loc(chanson)
        for chanson in chansons_disponibles
    ]

    profil_vector = csr_matrix(
        (
            np.full(len(indices_chansons), np.log1p(1)),
            (np.zeros(len(indices_chansons)), indices_chansons)
        ),
        shape=(1, len(song_names))
    )

    # Trouver les utilisateurs similaires
    nombre_voisins = min(
        artefact["k"],
        artefact["matrice"].shape[0]
    )

    distances, indices = knn.kneighbors(
        profil_vector,
        n_neighbors=nombre_voisins
    )

    utilisateurs_similaires = []

    for distance, index in zip(distances[0], indices[0]):

        utilisateurs_similaires.append({
            "user_id": user_ids[index],
            "similarite": 1 - distance
        })

    # Générer les recommandations
    scores_recommandations = {}

    for utilisateur in utilisateurs_similaires:

        user_id = utilisateur["user_id"]
        similarite = utilisateur["similarite"]

        chansons_voisin = chansons_par_utilisateur[user_id]

        for chanson, playcount in chansons_voisin.items():

            if chanson in chansons_disponibles:
                continue

            score = similarite * np.log1p(playcount)

            scores_recommandations[chanson] = (
                scores_recommandations.get(chanson, 0) + score
            )

    # Trier les recommandations par score
    recommandations_triees = sorted(
        scores_recommandations.items(),
        key=lambda x: x[1],
        reverse=True
    )

    # Limiter à 2 chansons par artiste
    recommandations_finales = []
    artistes_comptes = {}

    for chanson, score in recommandations_triees:

        artiste = re.split(
            r"\s+[-–—]\s+",
            chanson
        )[-1].strip()

        if artistes_comptes.get(artiste, 0) < 2:

            recommandations_finales.append((chanson, score))

            artistes_comptes[artiste] = (
                artistes_comptes.get(artiste, 0) + 1
            )

        if len(recommandations_finales) == nombre:
            break

    return {
        "recommandations": recommandations_finales,
        "chansons_reconnues": chansons_disponibles,
        "chansons_introuvables": chansons_introuvables
    }
