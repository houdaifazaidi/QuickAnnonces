# 

# =======================================
#  Script : sync_logs_to_mongo.py
#  Rôle   : Envoie logs.json vers MongoDB Atlas (sans doublons)
#  Auteur : NTIC Work
# =======================================
from pymongo import MongoClient
import os, json, pandas as pd
import hashlib

# URI de connexion (injectée depuis le .yml)
MONGO_URI = os.getenv("MONGO_URI")

if not MONGO_URI:
    raise ValueError("MONGO_URI manquante !")

client = MongoClient(MONGO_URI)
db = client["logs_db"]
col = db["logs"]

# --- Lecture du fichier logs.json ---
if not os.path.exists("logs.json"):
    print("Aucun fichier logs.json trouvé.")
    exit()

with open("logs.json", "r", encoding="utf-8") as f:
    data = json.load(f)

if not data:
    print("Aucun log à insérer.")
    exit()

# S'assurer que data est une liste
if not isinstance(data, list):
    data = [data]

# --- Insertion dans MongoDB SANS DOUBLONS ---
nb_inserts = 0

for log in data:
    # On génère un identifiant unique basé sur le contenu du log
    # (tri des clés pour que l'ordre n'influe pas sur le hash)
    raw = json.dumps(log, sort_keys=True, ensure_ascii=False)
    uid = hashlib.md5(raw.encode("utf-8")).hexdigest()

    # On utilise cet identifiant comme _id
    log_with_id = {**log, "_id": uid}

    # upsert=True => insère si n'existe pas, sinon ne fait rien
    result = col.update_one(
        {"_id": uid},
        {"$setOnInsert": log_with_id},
        upsert=True
    )

    if result.upserted_id is not None:
        nb_inserts += 1

print(f"{nb_inserts} nouveaux logs insérés dans MongoDB Atlas (sans doublons).")

# --- Analyse (comptage des actions) ---
pipeline = [
    {"$group": {"_id": "$action", "total": {"$sum": 1}}},
    {"$sort": {"total": -1}}
]
stats = list(col.aggregate(pipeline))

# --- Export CSV ---
if stats:
    df = pd.DataFrame(stats).rename(columns={"_id": "action"})
    df.to_csv("stats_actions.csv", index=False)
    print("Rapport d'analyse généré : stats_actions.csv")
else:
    print("Aucune donnée pour générer le rapport stats_actions.csv.")