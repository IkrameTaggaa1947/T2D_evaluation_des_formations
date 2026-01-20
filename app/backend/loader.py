"""
Chargement et préparation des données
"""
import pandas as pd
import numpy as np
from datetime import datetime
from pathlib import Path
import logging
import sys
import os

# Configurer le logger
logger = logging.getLogger(__name__)

# Import des configurations
try:
    # Essayer d'importer depuis app.config
    from app.config import settings
    logger.info("Configuration chargée depuis app.config.settings")
except ImportError:
    try:
        # Essayer d'importer depuis app.config.settings
        from app.config.settings import (
            DATA_PATH,
            COLUMNS,
            EVALUATION_CRITERIA,
            CHART_COLORS
        )
        logger.info("Configuration chargée depuis app.config.settings")

        # Créer un objet settings pour la compatibilité
        class Settings:
            DATA_PATH = DATA_PATH
            COLUMNS = COLUMNS
            EVALUATION_CRITERIA = EVALUATION_CRITERIA
            CHART_COLORS = CHART_COLORS
            API_PORT = 8000  # Valeur par défaut

        settings = Settings()

    except ImportError:
        logger.warning("Configuration non trouvée, utilisation des valeurs par défaut")

        # Configuration par défaut
        class Settings:
            DATA_PATH = "data/evaluation_formation_francais.csv"
            COLUMNS = {
                'formation_id': 'ID Formation',
                'type_formation': 'Type de Formation',
                'formateur_id': 'ID Formateur',
                'satisfaction': 'Satisfaction',
                'contenu': 'Contenu',
                'logistique': 'Logistique',
                'applicabilite': 'Applicabilité',
                'commentaire': 'Commentaire',
                'langue': 'Langue',
                'date': 'Date'
            }
            EVALUATION_CRITERIA = ['satisfaction', 'contenu', 'logistique', 'applicabilite']
            CHART_COLORS = {
                'primary': '#1f77b4',
                'secondary': '#ff7f0e',
                'success': '#2ca02c',
                'warning': '#d62728',
                'info': '#9467bd'
            }
            API_PORT = 8000

        settings = Settings()


def find_data_file():
    """Trouve le fichier de données en essayant plusieurs chemins"""
    possible_paths = [
        Path(settings.DATA_PATH),  # Chemin configuré
        Path(__file__).parent / "evaluation_formation_francais.csv",  # backend/
        Path(__file__).parent.parent / "database" / "evaluation_formation_francais.csv",  # app/database/
        Path("evaluation_formation_francais.csv"),  # Racine du projet
        Path("data/evaluation_formation_francais.csv"),  # dossier data/
        Path("app/backend/evaluation_formation_francais.csv"),  # depuis racine
        Path("app/database/evaluation_formation_francais.csv"),  # depuis racine
    ]

    for path in possible_paths:
        if path.exists():
            logger.info(f"✅ Fichier de données trouvé : {path.absolute()}")
            return path

    logger.warning("❌ Aucun fichier de données trouvé")
    return None


def load_data(csv_path=None):
    """Charge les données depuis le fichier CSV"""
    try:
        # Déterminer le chemin du fichier
        if csv_path is None:
            csv_path = find_data_file()

        if csv_path is None:
            logger.warning("Aucun fichier CSV trouvé, création de données d'exemple")
            return create_sample_data()

        # Déterminer l'encodage
        encodings = ['utf-8-sig', 'utf-8', 'latin-1', 'iso-8859-1']

        for encoding in encodings:
            try:
                df = pd.read_csv(csv_path, encoding=encoding)
                logger.info(f"✅ Fichier chargé avec encodage {encoding}")
                break
            except UnicodeDecodeError:
                continue
        else:
            df = pd.read_csv(csv_path, encoding='utf-8-sig', errors='ignore')
            logger.warning("⚠️ Encodage forcé avec erreurs ignorées")

        logger.info(f"✅ Données brutes chargées: {df.shape}")
        logger.debug(f"Colonnes brutes: {list(df.columns)}")

        # Nettoyer les noms de colonnes
        df.columns = df.columns.str.strip()

        # Renommer les colonnes selon la configuration
        renamed_count = 0
        for old_name, new_name in settings.COLUMNS.items():
            if old_name in df.columns:
                df = df.rename(columns={old_name: new_name})
                renamed_count += 1
                logger.debug(f"Renommé: {old_name} -> {new_name}")

        logger.info(f"✅ {renamed_count} colonnes renommées selon la configuration")

        # Nettoyage des dates
        date_columns = ['Date', 'date', 'DATE']
        for date_col in date_columns:
            if date_col in df.columns:
                df['Date'] = pd.to_datetime(df[date_col], errors='coerce')
                logger.info(f"Colonne de date utilisée: {date_col}")
                break

        if 'Date' not in df.columns:
            logger.warning("⚠️ Aucune colonne de date trouvée")
            df['Date'] = pd.Timestamp.now()

        # Supprimer les dates invalides
        initial_count = len(df)
        df = df.dropna(subset=['Date'])
        removed_count = initial_count - len(df)
        if removed_count > 0:
            logger.warning(f"⚠️ {removed_count} lignes supprimées (dates invalides)")

        # Ajouter des colonnes dérivées
        df = add_derived_columns(df)

        logger.info(f"✅ Données préparées: {df.shape}")
        logger.info(f"Colonnes finales: {list(df.columns)}")
        logger.info(f"Période: {df['Date'].min().date()} - {df['Date'].max().date()}")

        return df

    except FileNotFoundError as e:
        logger.error(f"❌ Fichier non trouvé: {e}")
        return create_sample_data()
    except Exception as e:
        logger.error(f"❌ Erreur lors du chargement: {e}", exc_info=True)
        return create_sample_data()


def add_derived_columns(df):
    """Ajoute des colonnes dérivées pour l'analyse"""

    if df is None or df.empty:
        logger.warning("DataFrame vide, pas de colonnes dérivées ajoutées")
        return df

    # Colonne de complétion basée sur les critères d'évaluation
    evaluation_cols = []
    for critere in settings.EVALUATION_CRITERIA:
        # Chercher la colonne dans différentes versions
        possible_names = [
            critere,
            critere.capitalize(),
            settings.COLUMNS.get(critere, critere)
        ]

        for name in possible_names:
            if name in df.columns:
                evaluation_cols.append(name)
                break

    logger.info(f"Colonnes d'évaluation identifiées: {evaluation_cols}")

    if evaluation_cols:
        df['Évaluation_Complète'] = df[evaluation_cols].notna().all(axis=1)
        df['Note_Moyenne'] = df[evaluation_cols].mean(axis=1, skipna=True).round(2)

        complete_count = df['Évaluation_Complète'].sum()
        logger.info(f"Évaluations complètes: {complete_count}/{len(df)} ({complete_count/len(df)*100:.1f}%)")

    # Colonnes temporelles
    if 'Date' in df.columns and df['Date'].notna().any():
        df['Année'] = df['Date'].dt.year
        df['Mois'] = df['Date'].dt.month
        df['Mois_Nom'] = df['Date'].dt.month_name()
        df['Semaine'] = df['Date'].dt.isocalendar().week
        df['Jour_Semaine'] = df['Date'].dt.day_name()
        df['Trimestre'] = df['Date'].dt.quarter
        df['Jour'] = df['Date'].dt.day
        df['Année_Mois'] = df['Date'].dt.strftime('%Y-%m')

    # Durée depuis l'évaluation
    if 'Date' in df.columns and df['Date'].notna().any():
        df['Jours_Depuis_Evaluation'] = (datetime.now() - df['Date']).dt.days

    # Score Global si non présent
    if 'Score Global' not in df.columns and 'Note_Moyenne' in df.columns:
        df['Score Global'] = df['Note_Moyenne']

    # ID unique pour chaque évaluation
    if 'ID' not in df.columns:
        df['ID'] = range(1, len(df) + 1)

    # Type de formation standardisé
    if 'Type de Formation' in df.columns:
        df['Type_Formation_Normalisé'] = df['Type de Formation'].str.strip().str.title()

    logger.debug(f"Colonnes dérivées ajoutées")

    return df


def create_sample_data():
    """Crée des données d'exemple si le fichier n'existe pas"""
    logger.info("⚠️ Création de données d'exemple...")

    np.random.seed(42)
    n_samples = 200

    # Utiliser les critères de la configuration
    evaluation_criteria = settings.EVALUATION_CRITERIA
    french_names = {
        'satisfaction': 'Satisfaction',
        'contenu': 'Contenu',
        'logistique': 'Logistique',
        'applicabilite': 'Applicabilité'
    }

    data = {
        'ID Formation': [f'F{i:03d}' for i in range(n_samples)],
        'Type de Formation': np.random.choice([
            'Présentiel', 'Distanciel', 'Hybride', 'E-learning',
            'Management', 'Technique', 'Sécurité', 'Qualité'
        ], n_samples),
        'ID Formateur': [f'FORM{np.random.randint(1, 11):03d}' for _ in range(n_samples)],
        'ID Evaluateur': [f'EVAL{np.random.randint(1, 21):03d}' for _ in range(n_samples)],
        'Commentaire': ['Formation ' + ['excellente', 'très bonne', 'bonne', 'moyenne', 'à améliorer'][np.random.randint(0, 5)]
                       for _ in range(n_samples)],
        'Langue': np.random.choice(['FR', 'EN', 'ES'], n_samples),
        'Date': pd.date_range(start='2023-01-01', periods=n_samples, freq='D')
    }

    # Ajouter les critères d'évaluation
    for critere in evaluation_criteria:
        french_name = french_names.get(critere, critere.capitalize())
        data[french_name] = np.random.randint(1, 6, n_samples).astype(float)

    # Calculer le score global
    score_cols = [french_names.get(critere, critere.capitalize()) for critere in evaluation_criteria]
    data['Score Global'] = pd.DataFrame(data)[score_cols].mean(axis=1).round(1)

    # Ajouter des valeurs manquantes (10%)
    for col in score_cols:
        mask = np.random.random(n_samples) < 0.1
        data[col] = np.where(mask, np.nan, data[col])

    df = pd.DataFrame(data)
    df = add_derived_columns(df)

    logger.info(f"✅ Données d'exemple créées: {df.shape}")
    logger.info(f"Critères d'évaluation: {evaluation_criteria}")

    return df


def get_data_info(df=None):
    """Retourne des informations sur les données"""
    if df is None:
        df = load_data()

    info = {
        'shape': df.shape,
        'columns': list(df.columns),
        'dtypes': df.dtypes.astype(str).to_dict(),
        'missing_values': df.isnull().sum().to_dict(),
        'date_range': None,
        'unique_counts': {},
        'config_source': 'app.config.settings' if 'settings' in sys.modules else 'default'
    }

    if 'Date' in df.columns and not df.empty:
        info['date_range'] = {
            'min': df['Date'].min().strftime('%Y-%m-%d'),
            'max': df['Date'].max().strftime('%Y-%m-%d')
        }

    # Compter les valeurs uniques pour certaines colonnes
    categorical_cols = ['Type de Formation', 'ID Formateur', 'Langue', 'Type_Formation_Normalisé']
    for col in categorical_cols:
        if col in df.columns:
            info['unique_counts'][col] = int(df[col].nunique())

    # Statistiques des scores
    score_cols = [col for col in df.columns if any(critere.lower() in col.lower() for critere in settings.EVALUATION_CRITERIA)]
    if score_cols:
        info['score_stats'] = {
            col: {
                'mean': float(df[col].mean()),
                'median': float(df[col].median()),
                'std': float(df[col].std()),
                'min': float(df[col].min()),
                'max': float(df[col].max())
            }
            for col in score_cols if pd.api.types.is_numeric_dtype(df[col])
        }

    return info


# Fonction utilitaire pour tester
def test_loader():
    """Teste le chargement des données"""
    print("=== Test du loader ===")
    print(f"Configuration utilisée: {settings.__class__.__name__}")
    print(f"Chemin de données configuré: {settings.DATA_PATH}")

    df = load_data()
    print(f"\nShape: {df.shape}")
    print(f"Colonnes: {list(df.columns)}")

    if not df.empty:
        print(f"\nPériode: {df['Date'].min().date()} - {df['Date'].max().date()}")
        print(f"Types de formation uniques: {df['Type de Formation'].nunique()}")
        print(f"Nombre de formateurs: {df['ID Formateur'].nunique()}")

    # Afficher les informations de configuration
    info = get_data_info(df)
    print(f"\nSource de configuration: {info['config_source']}")

    return df


if __name__ == "__main__":
    # Configurer le logging pour la console
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    test_loader()