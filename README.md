# Lumea AI — Career Guidance Prototype

A simple French-language Streamlit prototype with three screens:
1. **Accueil** — welcome page.
2. **Questions** — MBTI type, favorite school subject, and hobby.
3. **Résultats** — one suggested career, an explanation of the matching signals, and a yes/no feedback question.

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy on Streamlit Community Cloud

1. Create a GitHub repository.
2. Upload the contents of this folder (not the ZIP itself).
3. In Streamlit Community Cloud, create an app from that repository.
4. Set the main file path to `app.py`.

## Data files

- `data/careers_seed.csv`: starter career dataset.
- `data/user_feedback.csv`: created automatically when a user submits feedback.
- `data/validated_user_careers.csv`: created when a submitted career matches a career already present in the curated dataset.

## Important limitations

- The included career data is a **starter prototype**, not a complete or professionally validated career database.
- The matching method is a transparent rule-based baseline, not a trained machine-learning model yet.
- Favorite subject and hobby carry most of the matching weight. MBTI is only a light exploratory tie-breaker and should not be treated as a scientifically reliable predictor.
- A user-submitted career is only marked as validated when it matches an existing career name in the curated dataset. Unmatched entries are saved as suggestions for later review, not automatically trusted.
- New feedback is stored in local CSV files. On Streamlit Community Cloud, local files may not be durable across app rebuilds/redeployments. For a public app, connect a persistent database (e.g. Supabase or managed PostgreSQL) before collecting real user data.
- The app does **not** automatically retrain its model. Future improvement requires reviewing feedback, updating the dataset, evaluating recommendations, and deliberately retraining or updating the matching logic.
- Add a privacy notice and obtain appropriate consent before collecting or using personal data.

## Official career-data references

- ESCO (European Commission): https://esco.ec.europa.eu/en/use-esco/download
- O*NET database: https://www.onetcenter.org/database.html
