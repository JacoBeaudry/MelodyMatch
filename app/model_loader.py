
import joblib
from pathlib import Path


def charger_modele():

    dossier_app = Path(__file__).resolve().parent
    chemin_modele = dossier_app / "models" / "knn_user_user_k50.joblib"

    if not chemin_modele.exists():
        raise FileNotFoundError(
            f"Modèle introuvable : {chemin_modele}"
        )

    artefact = joblib.load(chemin_modele)



    print("Modèle KNN User-User chargé avec succès.")

    return artefact
