
import unittest

from app.main import app


class TestAPIRecommandation(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()

    def test_accueil(self):
        reponse = self.client.get("/")

        self.assertEqual(reponse.status_code, 200)
        self.assertIn("text/html", reponse.content_type)
        self.assertIn(b"MelodyMatch", reponse.data)

    def test_profil_valide(self):
        donnees = {
            "chansons": [
                "Baby — Justin Bieber",
                "Gasolina — Daddy Yankee",
                "Danza Kuduro — Don Omar",
                "Tití Me Preguntó — Bad Bunny"
            ]
        }

        reponse = self.client.post("/recommander", json=donnees)
        resultat = reponse.get_json()

        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(len(resultat["recommandations"]), 10)
        self.assertEqual(len(resultat["chansons_reconnues"]), 4)

    def test_profil_avec_chansons_introuvables(self):
        donnees = {
            "chansons": [
                "Baby — Justin Bieber",
                "Chanson inexistante — Artiste inconnu"
            ]
        }

        reponse = self.client.post("/recommander", json=donnees)
        resultat = reponse.get_json()

        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(len(resultat["chansons_reconnues"]), 1)
        self.assertEqual(len(resultat["chansons_introuvables"]), 1)

    def test_profil_entierement_inconnu(self):
        donnees = {
            "chansons": [
                "Chanson inconnue 1 — Artiste inconnu",
                "Chanson inconnue 2 — Artiste inconnu"
            ]
        }

        reponse = self.client.post("/recommander", json=donnees)

        self.assertEqual(reponse.status_code, 400)
        self.assertIn("erreur", reponse.get_json())

    def test_liste_vide(self):
        donnees = {"chansons": []}

        reponse = self.client.post("/recommander", json=donnees)

        self.assertEqual(reponse.status_code, 400)
        self.assertIn("erreur", reponse.get_json())


if __name__ == "__main__":
    unittest.main()
