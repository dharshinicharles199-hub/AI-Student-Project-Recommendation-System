"""Content-based recommendation: TF-IDF + cosine similarity."""
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

LEVELS = ["Beginner", "Intermediate", "Advanced"]


def recommend(student, projects, top_n=6):
    if not projects:
        return []
    df = pd.DataFrame(projects)
    # Skills and domain are repeated so they carry more weight
    docs = df.apply(lambda p: " ".join([p.skills, p.skills, p.domain, p.domain, p.technologies,
                                         p.title, p.description]), axis=1)
    wanted = " ".join([student["skills"], student["skills"], student["domain"],
                       student["domain"], student["interests"]])
    vec = TfidfVectorizer(token_pattern=r"[a-z0-9+#]+", stop_words="english", ngram_range=(1, 2))
    matrix = vec.fit_transform(docs)
    similarity = cosine_similarity(vec.transform([wanted]), matrix)[0]

    dept = df.departments.apply(lambda d: 1.0 if d == "All" or student["department"] in d.split(",") else 0.0)
    gap = lambda level: df.difficulty.apply(lambda d: 1 - abs(LEVELS.index(d) - LEVELS.index(level)) / 2)
    # 70% content match, 10% department, 10% experience, 10% chosen difficulty
    df["score"] = np.round(100 * (0.7 * similarity + 0.1 * dept
                                  + 0.1 * gap(student["experience"]) + 0.1 * gap(student["difficulty"])), 1)
    df["similarity"] = similarity
    mine = {s.strip().lower() for s in student["skills"].split(",")}
    df["matched"] = df.skills.apply(lambda s: ", ".join(x.strip() for x in s.split(",") if x.strip().lower() in mine))
    # Keep only projects that share something with the student's skills or interests
    df = df[df.similarity > 0].sort_values(["score", "id"], ascending=[False, True])
    return df.head(top_n).to_dict("records")
