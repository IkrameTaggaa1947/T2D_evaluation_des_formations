"""
Simulateur d'API LMS pour générer des données de formation réalistes
À placer dans: lms_simulator/app.py
"""
from flask import Flask, jsonify, request
from datetime import datetime, timedelta
import random
import pandas as pd

app = Flask(__name__)

# Données de référence
FORMATIONS = [
    "FORM001", "FORM002", "FORM003", "FORM004", "FORM005",
    "FORM006", "FORM007", "FORM008", "FORM009", "FORM010"
]

TYPES_FORMATION = [
    "Présentiel", "E-learning", "Hybride", "Webinaire", "Atelier pratique"
]

FORMATEURS = [f"FORMATEUR_{i:03d}" for i in range(1, 21)]

COMMENTAIRES = [
    "Formation très enrichissante et bien structurée",
    "Excellent contenu, formateur compétent",
    "Bonne formation mais pourrait être plus interactive",
    "Très satisfait de cette formation",
    "Formation intéressante mais trop courte",
    "Contenu pertinent et applicable immédiatement",
    "Formateur passionné, très bonne dynamique",
    "Formation complète avec de bons exemples pratiques",
    "Aurait besoin de plus d'exercices pratiques",
    "Parfaitement adapté à mes besoins professionnels"
]


def generate_evaluations(date_str, count=50):
    """Génère des évaluations pour une date donnée"""
    evaluations = []

    # ID de départ basé sur la date pour éviter les doublons
    date_obj = datetime.strptime(date_str, "%Y-%m-%d")
    base_id = int(date_obj.timestamp()) % 100000

    for i in range(count):
        eval_data = {
            "evaluation_id": base_id + i,
            "formation_id": random.choice(FORMATIONS),
            "type_formation": random.choice(TYPES_FORMATION),
            "formateur_id": random.choice(FORMATEURS),
            "satisfaction": random.randint(3, 5),
            "contenu": round(random.uniform(3.5, 5.0), 1),
            "logistique": round(random.uniform(3.0, 5.0), 1),
            "applicabilite": round(random.uniform(3.5, 5.0), 1),
            "commentaire": random.choice(COMMENTAIRES),
            "langue": "Français",
            "date": date_str
        }
        evaluations.append(eval_data)

    return evaluations

# Dans lms_simulator/app.py, ajoute cette fonction AVANT les autres routes :

@app.route('/')
def home():
    """Page d'accueil du LMS simulator"""
    return jsonify({
        "service": "LMS API Simulator",
        "version": "1.0.0",
        "status": "running",
        "timestamp": datetime.now().isoformat(),
        "documentation": {
            "health": "/api/v1/health",
            "evaluations": "/api/v1/evaluations",
            "export": "/api/v1/evaluations/export",
            "statistics": "/api/v1/statistics"
        }
    })

# Tu peux aussi ajouter un endpoint /favicon.ico pour éviter les 404
@app.route('/favicon.ico')
def favicon():
    return '', 204  # No Content
@app.route('/api/v1/health', methods=['GET'])
def health_check():
    """Endpoint de santé de l'API"""
    return jsonify({
        "status": "healthy",
        "service": "LMS API Simulator",
        "timestamp": datetime.now().isoformat()
    }), 200


@app.route('/api/v1/evaluations', methods=['GET'])
def get_evaluations():
    """
    Récupère les évaluations pour une date donnée
    Query params:
    - date: YYYY-MM-DD (défaut: J-1)
    - count: nombre d'évaluations (défaut: 50)
    """
    # Paramètres
    date_param = request.args.get('date')
    count = int(request.args.get('count', 50))

    # Si pas de date, on prend J-1
    if not date_param:
        target_date = datetime.now() - timedelta(days=1)
        date_str = target_date.strftime("%Y-%m-%d")
    else:
        date_str = date_param

    # Génération des données
    evaluations = generate_evaluations(date_str, count)

    return jsonify({
        "status": "success",
        "date": date_str,
        "count": len(evaluations),
        "data": evaluations
    }), 200


@app.route('/api/v1/evaluations/export', methods=['GET'])
def export_evaluations_csv():
    """
    Exporte les évaluations en CSV
    Query params identiques à /evaluations
    """
    date_param = request.args.get('date')
    count = int(request.args.get('count', 50))

    if not date_param:
        target_date = datetime.now() - timedelta(days=1)
        date_str = target_date.strftime("%Y-%m-%d")
    else:
        date_str = date_param

    evaluations = generate_evaluations(date_str, count)
    df = pd.DataFrame(evaluations)

    # Convertir en CSV
    csv_data = df.to_csv(index=False, encoding='utf-8')

    return csv_data, 200, {
        'Content-Type': 'text/csv',
        'Content-Disposition': f'attachment; filename=evaluations_{date_str}.csv'
    }


@app.route('/api/v1/statistics', methods=['GET'])
def get_statistics():
    """Statistiques globales (optionnel)"""
    date_param = request.args.get('date')

    if not date_param:
        target_date = datetime.now() - timedelta(days=1)
        date_str = target_date.strftime("%Y-%m-%d")
    else:
        date_str = date_param

    evaluations = generate_evaluations(date_str, 50)
    df = pd.DataFrame(evaluations)

    return jsonify({
        "date": date_str,
        "total_evaluations": len(evaluations),
        "avg_satisfaction": float(df['satisfaction'].mean()),
        "avg_contenu": float(df['contenu'].mean()),
        "avg_logistique": float(df['logistique'].mean()),
        "avg_applicabilite": float(df['applicabilite'].mean())
    }), 200


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)