# MelodyMatch — Music Recommendation System

A machine learning application that recommends songs based on a user's listening preferences. Enter songs and artists through the web interface or REST API to receive up to 10 personalized recommendations.

This academic project at Collège La Cité covers the full development process, from data preparation and model evaluation to application development, testing and local deployment with Docker.

**Tech stack:** Python · scikit-learn · Pandas · NumPy · SciPy · Flask · MLflow · Docker · Gunicorn · RapidFuzz

## My contribution

I led and implemented the technical work, including data exploration and preprocessing, model development and evaluation, MLflow experiment tracking, API and web interface development, Docker containerization and testing. The project was presented as a team.

## How it works

MelodyMatch uses user-based collaborative filtering with a K-Nearest Neighbors (KNN) model configured with 50 neighbors and cosine distance.

1. Match the submitted song titles and artists against the model's catalog using normalized text and fuzzy matching.
2. Build a sparse user profile from the recognized songs.
3. Find similar listeners in the training data.
4. Rank unseen songs by similarity-weighted listening frequency.
5. Return up to 10 recommendations, limited to two songs per artist.

Unrecognized songs are reported separately. Recommendation scores are ranking values, not probabilities.

## Model development and evaluation

The training notebook constructs a sparse user–song matrix from listening counts and reserves a portion of each user's listening history for evaluation. Different neighborhood sizes were explored using Precision@10 and Recall@10.

- [Modeling notebook](notebook/jalon2_VF.ipynb)
- [KNN comparison results](notebook/comparaison_knn.csv)
- [MLflow / DagsHub experiment setup](https://github.com/JacoBeaudry/projet-musical-IA-mlflow)

The final application loads a serialized model at startup; it does not need to retrain the model for each request.

## Run locally with Docker

Requires Docker and Git. The application and serialized model are included in the repository; the raw training datasets are not.

```bash
git clone https://github.com/JacoBeaudry/projet-musical-IA.git
cd projet-musical-IA
docker build -t melodymatch .
docker run --rm -p 127.0.0.1:5000:5000 melodymatch
```

Open [http://localhost:5000](http://localhost:5000) to use the web interface.

The Docker image uses Python 3.12 and serves Flask through Gunicorn. This project was deployed locally in Docker, not to a public cloud service.

## API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/` | Web interface |
| GET | `/health` | Application health check |
| POST | `/recommander` | Generate recommendations from a song list |

Example request to `POST /recommander`:

```json
{
  "chansons": [
    "Baby — Justin Bieber",
    "Gasolina — Daddy Yankee",
    "Danza Kuduro — Don Omar",
    "Tití Me Preguntó — Bad Bunny"
  ]
}
```

Example response structure (illustrative):

```json
{
  "chansons_reconnues": [
    "Baby — Justin Bieber",
    "Gasolina — Daddy Yankee",
    "Danza Kuduro — Don Omar",
    "Tití Me Preguntó — Bad Bunny"
  ],
  "chansons_introuvables": [],
  "recommandations": [
    {
      "chanson": "Moscow Mule — Bad Bunny",
      "score": 1.4823
    }
  ]
}
```

The actual response returns up to 10 recommendations and identifies recognized and unrecognized input songs. Invalid or entirely unrecognized profiles return HTTP 400.

## Testing

The automated tests cover the home page, valid recommendation requests, partially recognized profiles, unknown songs and empty input. API requests were also tested with Postman.

To run the tests in the image:

```bash
docker run --rm -v "${PWD}/tests:/app/tests" --entrypoint python melodymatch -m unittest discover -s tests -v
```

Alternatively, install the dependencies in a Python environment and run `python -m unittest discover -s tests -v` from the repository root.

## Repository structure

```text
app/
  main.py                  Flask routes
  recommendation.py        Song matching and ranking
  model_loader.py          Serialized model loading
  models/                  Trained model artifact
  templates/               Web interface
  static/                  Stylesheet
notebook/                  Data exploration and model experiments
tests/                     Automated API tests
Dockerfile                 Container configuration
requirements.txt           Application dependencies
```

## Limitations

- Recommendations depend on the songs and listening histories represented in the training catalog.
- Unseen or ambiguous song titles may not be recognized.
- The model is static; new listening data requires retraining.
- Reproducing training requires the original dataset, which is not included. The local MLflow database and machine-specific paths used in the notebook are also not distributed.
- The web interface and API field names are in French.
