"""
Script de test pour valider le pipeline LMS
Usage: python test_pipeline.py
"""
import requests
import pandas as pd
import time
from datetime import datetime, timedelta


class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'


def print_success(msg):
    print(f"{Colors.GREEN}✅ {msg}{Colors.END}")


def print_error(msg):
    print(f"{Colors.RED}❌ {msg}{Colors.END}")


def print_info(msg):
    print(f"{Colors.BLUE}ℹ️  {msg}{Colors.END}")


def print_warning(msg):
    print(f"{Colors.YELLOW}⚠️  {msg}{Colors.END}")


def test_lms_health():
    """Test 1: Vérifier que l'API LMS est accessible"""
    print_info("Test 1: Health check de l'API LMS...")
    try:
        response = requests.get("http://localhost:5001/api/v1/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print_success(f"API LMS accessible - Status: {data['status']}")
            return True
        else:
            print_error(f"API LMS retourne code {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Impossible de contacter l'API LMS: {e}")
        return False


def test_lms_data_extraction():
    """Test 2: Extraire des données de test"""
    print_info("Test 2: Extraction de données de test...")
    try:
        yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        response = requests.get(
            "http://localhost:5001/api/v1/evaluations",
            params={'date': yesterday, 'count': 10},
            timeout=10
        )

        if response.status_code == 200:
            data = response.json()
            evaluations = data['data']
            print_success(f"Données extraites: {len(evaluations)} évaluations")

            # Vérifier la structure
            if len(evaluations) > 0:
                required_fields = ['evaluation_id', 'formation_id', 'type_formation',
                                   'formateur_id', 'satisfaction', 'contenu',
                                   'logistique', 'applicabilite', 'commentaire',
                                   'langue', 'date']

                first_eval = evaluations[0]
                missing_fields = [f for f in required_fields if f not in first_eval]

                if not missing_fields:
                    print_success("Structure des données conforme")
                    return True
                else:
                    print_error(f"Champs manquants: {missing_fields}")
                    return False
            return True
        else:
            print_error(f"Échec extraction: code {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Erreur lors de l'extraction: {e}")
        return False


def test_csv_export():
    """Test 3: Export CSV"""
    print_info("Test 3: Export CSV...")
    try:
        yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        response = requests.get(
            "http://localhost:5001/api/v1/evaluations/export",
            params={'date': yesterday, 'count': 20},
            timeout=10
        )

        if response.status_code == 200:
            # Sauvegarder temporairement
            with open('test_export.csv', 'wb') as f:
                f.write(response.content)

            # Valider avec pandas
            df = pd.read_csv('test_export.csv')
            print_success(f"CSV exporté: {len(df)} lignes, {len(df.columns)} colonnes")

            # Vérifier les colonnes
            expected_cols = ['evaluation_id', 'formation_id', 'type_formation',
                             'formateur_id', 'satisfaction', 'contenu',
                             'logistique', 'applicabilite', 'commentaire',
                             'langue', 'date']

            if all(col in df.columns for col in expected_cols):
                print_success("Colonnes CSV conformes")
                return True
            else:
                missing = [c for c in expected_cols if c not in df.columns]
                print_error(f"Colonnes manquantes: {missing}")
                return False
        else:
            print_error(f"Échec export CSV: code {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Erreur lors de l'export CSV: {e}")
        return False


def test_data_quality():
    """Test 4: Qualité des données"""
    print_info("Test 4: Validation qualité des données...")
    try:
        df = pd.read_csv('test_export.csv')

        checks = {
            "Pas de doublons evaluation_id": df['evaluation_id'].nunique() == len(df),
            "Satisfaction entre 1-5": df['satisfaction'].between(1, 5).all(),
            "Contenu entre 1-5": df['contenu'].between(1.0, 5.0).all(),
            "Logistique entre 1-5": df['logistique'].between(1.0, 5.0).all(),
            "Applicabilité entre 1-5": df['applicabilite'].between(1.0, 5.0).all(),
            "Pas de valeurs nulles critiques": not df[['evaluation_id', 'formation_id', 'date']].isnull().any().any(),
            "Langue = Français": (df['langue'] == 'Français').all()
        }

        all_passed = True
        for check_name, result in checks.items():
            if result:
                print_success(check_name)
            else:
                print_error(check_name)
                all_passed = False

        return all_passed
    except Exception as e:
        print_error(f"Erreur validation qualité: {e}")
        return False


def test_airflow_connection():
    """Test 5: Connexion à Airflow"""
    print_info("Test 5: Vérification Airflow...")
    try:
        response = requests.get("http://localhost:8080/health", timeout=5)
        if response.status_code == 200:
            print_success("Airflow Webserver accessible")
            return True
        else:
            print_warning(f"Airflow retourne code {response.status_code}")
            return False
    except Exception as e:
        print_warning(f"Airflow non accessible (peut-être pas encore démarré): {e}")
        return False


def test_statistics():
    """Test 6: Statistiques"""
    print_info("Test 6: Récupération des statistiques...")
    try:
        yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        response = requests.get(
            "http://localhost:5001/api/v1/statistics",
            params={'date': yesterday},
            timeout=10
        )

        if response.status_code == 200:
            stats = response.json()
            print_success("Statistiques disponibles:")
            print(f"  📊 Total évaluations: {stats['total_evaluations']}")
            print(f"  ⭐ Satisfaction moyenne: {stats['avg_satisfaction']:.2f}/5")
            print(f"  📚 Contenu moyen: {stats['avg_contenu']:.2f}/5")
            print(f"  🏢 Logistique moyenne: {stats['avg_logistique']:.2f}/5")
            print(f"  💼 Applicabilité moyenne: {stats['avg_applicabilite']:.2f}/5")
            return True
        else:
            print_error(f"Échec récupération stats: code {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Erreur lors de la récupération des stats: {e}")
        return False


def main():
    """Exécuter tous les tests"""
    print("\n" + "=" * 60)
    print("🧪 TEST SUITE - PIPELINE LMS AIRFLOW")
    print("=" * 60 + "\n")

    tests = [
        ("API LMS Health Check", test_lms_health),
        ("Extraction de données", test_lms_data_extraction),
        ("Export CSV", test_csv_export),
        ("Qualité des données", test_data_quality),
        ("Connexion Airflow", test_airflow_connection),
        ("Statistiques", test_statistics)
    ]

    results = []

    for test_name, test_func in tests:
        print(f"\n{'=' * 60}")
        result = test_func()
        results.append((test_name, result))
        time.sleep(1)

    # Résumé
    print("\n" + "=" * 60)
    print("📊 RÉSUMÉ DES TESTS")
    print("=" * 60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")

    print(f"\n{'=' * 60}")
    print(f"Score: {passed}/{total} tests réussis ({(passed / total) * 100:.1f}%)")
    print("=" * 60 + "\n")

    if passed == total:
        print_success("🎉 Tous les tests sont passés!")
        print_info("Vous pouvez maintenant:")
        print("  1. Activer le DAG dans Airflow (http://localhost:8080)")
        print("  2. Déclencher une exécution manuelle")
        print("  3. Vérifier les logs et le CSV généré")
    else:
        print_warning("⚠️  Certains tests ont échoué")
        print_info("Vérifiez:")
        print("  1. Que Docker Compose est lancé: docker-compose ps")
        print("  2. Les logs: docker-compose logs")
        print("  3. Que tous les services sont healthy")


if __name__ == "__main__":
    main()