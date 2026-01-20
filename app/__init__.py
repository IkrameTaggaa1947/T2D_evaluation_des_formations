"""
Package principal de l'application Training Evaluations
Ce fichier rend le dossier 'app' un package Python
"""

__version__ = "1.0.0"
__author__ = "Safran SED"

# Imports conditionnels pour éviter les erreurs au démarrage
__all__ = []

# Importer le router uniquement si nécessaire
try:
    from app.routes import router, get_evaluation

    __all__.extend(['router', 'get_evaluation'])
except ImportError as e:
    import logging

    logging.warning(f"Impossible d'importer les routes: {e}")
    router = None
    get_evaluation = None

# Importer les summary cards de manière optionnelle
try:
    from app.backend.summary_cards import display_summary_cards, display_trend_indicator

    __all__.extend(['display_summary_cards', 'display_trend_indicator'])
except ImportError:
    # Fonctions de secours si le module n'existe pas
    def display_summary_cards(df=None):
        """Fonction de secours pour display_summary_cards"""
        return {
            "note": "Module summary_cards non disponible",
            "total_evaluations": 0,
            "moyenne_generale": 0
        }


    def display_trend_indicator(df=None):
        """Fonction de secours pour display_trend_indicator"""
        return {
            "note": "Module summary_cards non disponible",
            "trend": "stable"
        }