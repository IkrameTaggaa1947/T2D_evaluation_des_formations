"""
DAG Airflow pour le refresh quotidien des données LMS
À placer dans: airflow/dags/daily_lms_refresh.py
"""
import pandas as pd
from datetime import datetime, timedelta
from airflow.operators.python import PythonOperator
from airflow import DAG
import logging
from pathlib import Path
import shutil
import os
import sys
sys.path.append('/opt/airflow/app/backend')

# Configuration des endpoints
LMS_API_URL = "http://lms-simulator:5001/api/v1/evaluations/export"
LMS_HEALTH_URL = "http://lms-simulator:5001/api/v1/health"
RAW_DATA_PATH = "/opt/airflow/data/raw"
STAGING_PATH = "/opt/airflow/data/staging"
ARCHIVE_PATH = "/opt/airflow/data/archive"
APP_DATABASE_PATH = "/opt/airflow/app/database"
CSV_FILENAME = "evaluation_formation_francais.csv"

default_args = {
    'owner': 'data-team',
    'depends_on_past': False,
    'email_on_failure': True,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(seconds=30),
    'execution_timeout': timedelta(minutes=15),
    'retry_exponential_backoff': True,
    'max_retry_delay': timedelta(minutes=2)
}

# Configuration du logger
logger = logging.getLogger(__name__)


def wait_for_lms(**context):
    """
    Task 0: Vérification simplifiée du LMS - sans blocage
    """
    logger.info("🔍 Vérification LMS (mode développement)")

    try:
        # Test rapide sans timeout long
        response = requests.get(LMS_HEALTH_URL, timeout=2)
        if response.status_code == 200:
            logger.info("✅ LMS disponible")
            return True
    except Exception as e:
        logger.warning(
            f"⚠️  LMS inaccessible: {str(e)[:50]}... continuation en mode développement")

    logger.info("✅ Continuation en mode développement (données mock)")
    return True


def extract_from_lms(**context):
    """
    Task 1: Extraction des données(version simplifiée)
    """
    execution_date = context['ds']  # Format: YYYY-MM-DD
    yesterday = (datetime.strptime(execution_date, '%Y-%m-%d') -
                 timedelta(days=1)).strftime('%Y-%m-%d')

    logger.info(f"🔍 Extraction des données pour la date: {yesterday}")

    # Création du dossier raw si nécessaire
    os.makedirs(RAW_DATA_PATH, exist_ok=True)

    # Essai d'extraction depuis le LMS
    try:
        response = requests.get(
            LMS_API_URL,
            params={'date': yesterday, 'count': 50},
            timeout=5
        )

        if response.status_code == 200:
            content = response.text.strip()
            if content:
                raw_file_path = f"{RAW_DATA_PATH}/evaluations_{yesterday}.csv"
                with open(raw_file_path, 'w', encoding='utf-8') as f:
                    f.write(content)

                logger.info(f"✅ Données extraites du LMS: {raw_file_path}")

                context['ti'].xcom_push(
                    key='raw_file_path', value=raw_file_path)
                context['ti'].xcom_push(key='extraction_date', value=yesterday)
                context['ti'].xcom_push(key='is_mock_data', value=False)

                return raw_file_path
    except Exception as e:
        logger.warning(f"⚠️  Erreur extraction LMS: {str(e)[:50]}")

    # Si échec, créer des données mock
    return create_mock_data_direct(yesterday, context)


def create_mock_data_direct(date_str, context):
    """Crée des données mock directement"""
    import random

    raw_file_path = f"{RAW_DATA_PATH}/evaluations_mock_{date_str}.csv"

    # Création des données
    data = []
    for i in range(1, 51):
        row = {
            'evaluation_id': i,
            'formation_id': f"FORM{(i % 10) + 1:03d}",
            'type_formation': ["Présentiel", "E-learning", "Hybride"][i % 3],
            'formateur_id': f"FORMATEUR_{(i % 20) + 1:03d}",
            'satisfaction': 3 + (i % 3),
            'contenu': round(3.5 + (i % 15) / 10, 1),
            'logistique': round(3.0 + (i % 20) / 10, 1),
            'applicabilite': round(3.5 + (i % 10) / 10, 1),
            'commentaire': f"Commentaire test {i}",
            'langue': 'Français',
            'date': date_str
        }
        data.append(row)

    df = pd.DataFrame(data)
    df.to_csv(raw_file_path, index=False, encoding='utf-8')

    logger.info(f"📝 Données mock créées: {raw_file_path} ({len(df)} lignes)")

    context['ti'].xcom_push(key='raw_file_path', value=raw_file_path)
    context['ti'].xcom_push(key='extraction_date', value=date_str)
    context['ti'].xcom_push(key='is_mock_data', value=True)

    return raw_file_path


def validate_data(**context):
    """
    Task 2: Validation de la qualité des données(simplifiée)
    """
    ti = context['ti']
    raw_file_path = ti.xcom_pull(
        key='raw_file_path', task_ids='extract_from_lms')
    is_mock_data = ti.xcom_pull(
        key='is_mock_data', task_ids='extract_from_lms', default=False)

    logger.info(f"🔍 Validation des données: {raw_file_path}")

    # Lecture du CSV
    try:
        df = pd.read_csv(raw_file_path, encoding='utf-8')
    except Exception as e:
        logger.error(f"❌ Erreur lecture CSV: {str(e)}")
        raise

    # Validations minimales
    if len(df) == 0:
        raise ValueError("Fichier vide")

    if 'evaluation_id' not in df.columns:
        raise ValueError("Colonne evaluation_id manquante")

    if 'formation_id' not in df.columns:
        raise ValueError("Colonne formation_id manquante")

    logger.info(
        f"✅ Validation réussie: {len(df)} lignes, {len(df.columns)} colonnes")
    return True


def transform_data(**context):
    """
    Task 3: Transformation des données
    """
    ti = context['ti']
    raw_file_path = ti.xcom_pull(
        key='raw_file_path', task_ids='extract_from_lms')
    is_mock_data = ti.xcom_pull(
        key='is_mock_data', task_ids='extract_from_lms', default=False)

    logger.info(
        f"🔧 Transformation des données {'(mock)' if is_mock_data else ''}")

    # Lecture du CSV
    df = pd.read_csv(raw_file_path, encoding='utf-8')

    # Nettoyage simple
    for col in df.select_dtypes(include=['object']).columns:
        df[col] = df[col].astype(str).str.strip()

    # Ajouter métadonnées
    df['processed_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    df['data_source'] = 'mock' if is_mock_data else 'lms_api'

    # Extraction des topics à partir des commentaires
    comments = []
    if 'commentaire' in df.columns:
        for _, row in df.iterrows():
            comments.append({"text": row['commentaire']})
        import importlib.util
        import sys
        spec = importlib.util.spec_from_file_location(
            "comments_analysis", "/opt/airflow/app/backend/comments_analysis.py")
        comments_analysis = importlib.util.module_from_spec(spec)
        sys.modules["comments_analysis"] = comments_analysis
        spec.loader.exec_module(comments_analysis)
        topics = comments_analysis.extract_keywords(comments, top_n=10)
        # Ajout d'une colonne 'topics_extraits' avec les mots-clés séparés par des virgules
        topic_words = ','.join([t['word'] for t in topics])
        df['topics_extraits'] = topic_words
    else:
        df['topics_extraits'] = ''

    # Sauvegarde
    os.makedirs(STAGING_PATH, exist_ok=True)
    staging_file_path = f"{STAGING_PATH}/{CSV_FILENAME}"
    df.to_csv(staging_file_path, index=False, encoding='utf-8')

    logger.info(
        f"✅ Données transformées: {staging_file_path} ({len(df)} lignes)")

    ti.xcom_push(key='staging_file_path', value=staging_file_path)
    return staging_file_path


def backup_old_csv(**context):
    """
    Task 4: Archivage de l'ancien CSV
    """
    current_csv_path = f"{APP_DATABASE_PATH}/{CSV_FILENAME}"

    if os.path.exists(current_csv_path):
        os.makedirs(ARCHIVE_PATH, exist_ok=True)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        archive_file_path = f"{ARCHIVE_PATH}/{CSV_FILENAME.replace('.csv', '')}_{timestamp}.csv"
        shutil.copyfile(current_csv_path, archive_file_path)
        logger.info(f"✅ Ancien CSV archivé: {archive_file_path}")
    else:
        logger.info("ℹ️  Aucun CSV existant à archiver")

    return True


def deploy_new_csv(**context):
    """
    Task 5: Déploiement du nouveau CSV
    """
    ti = context['ti']
    staging_file_path = ti.xcom_pull(
        key='staging_file_path', task_ids='transform_data')
    is_mock_data = ti.xcom_pull(
        key='is_mock_data', task_ids='extract_from_lms', default=False)

    os.makedirs(APP_DATABASE_PATH, exist_ok=True)
    destination_path = f"{APP_DATABASE_PATH}/{CSV_FILENAME}"
    shutil.copyfile(staging_file_path, destination_path)

    # Statistiques
    df = pd.read_csv(destination_path, encoding='utf-8')
    logger.info(f"📊 CSV déployé: {destination_path}")
    logger.info(f"  • Lignes: {len(df)}")
    logger.info(f"  • Colonnes: {len(df.columns)}")

    if is_mock_data:
        logger.warning("⚠️  DONNÉES MOCK - Pour développement uniquement")

    return destination_path


def send_notification(**context):
    """
    Task 6: Notification finale
    """
    ti = context['ti']
    extraction_date = ti.xcom_pull(
        key='extraction_date', task_ids='extract_from_lms')
    is_mock_data = ti.xcom_pull(
        key='is_mock_data', task_ids='extract_from_lms', default=False)

    final_csv_path = f"{APP_DATABASE_PATH}/{CSV_FILENAME}"
    df = pd.read_csv(final_csv_path, encoding='utf-8')

    if is_mock_data:
        message = f"✅ DAG COMPLET (MOCK) - {len(df)} lignes - {extraction_date}"
    else:
        message = f"✅ DAG COMPLET (LMS) - {len(df)} lignes - {extraction_date}"

    logger.info(message)
    return True


def cleanup_temporary_files(**context):
    """
    Task 7: Nettoyage
    """
    ti = context['ti']
    raw_file_path = ti.xcom_pull(
        key='raw_file_path', task_ids='extract_from_lms', default=None)
    staging_file_path = ti.xcom_pull(
        key='staging_file_path', task_ids='transform_data', default=None)

    for file_path in [raw_file_path, staging_file_path]:
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
                logger.info(f"🗑️  Supprimé: {os.path.basename(file_path)}")
            except Exception as e:
                logger.warning(f"⚠️  Erreur suppression: {str(e)[:50]}")

    return True


# Définition du DAG
with DAG(
        'daily_lms_refresh',
        default_args=default_args,
        description='Refresh quotidien des données LMS à J-1',
        schedule_interval='0 2 * * *',  # Tous les jours à 2h
        start_date=datetime(2025, 1, 1),
        catchup=False,
        tags=['lms', 'refresh'],
        doc_md=__doc__,
) as dag:

    # Tâches
    wait_for_lms_task = PythonOperator(
        task_id='wait_for_lms',
        python_callable=wait_for_lms,
        provide_context=True,
    )

    extract_task = PythonOperator(
        task_id='extract_from_lms',
        python_callable=extract_from_lms,
        provide_context=True,
    )

    validate_task = PythonOperator(
        task_id='validate_data',
        python_callable=validate_data,
        provide_context=True,
    )

    transform_task = PythonOperator(
        task_id='transform_data',
        python_callable=transform_data,
        provide_context=True,
    )

    backup_task = PythonOperator(
        task_id='backup_old_csv',
        python_callable=backup_old_csv,
        provide_context=True,
    )

    deploy_task = PythonOperator(
        task_id='deploy_new_csv',
        python_callable=deploy_new_csv,
        provide_context=True,
    )

    notify_task = PythonOperator(
        task_id='send_notification',
        python_callable=send_notification,
        provide_context=True,
    )

    cleanup_task = PythonOperator(
        task_id='cleanup_temporary_files',
        python_callable=cleanup_temporary_files,
        provide_context=True,
    )

    # Workflow
    wait_for_lms_task >> extract_task >> validate_task >> transform_task >> backup_task >> deploy_task >> notify_task >> cleanup_task
