"""
Module d'analyse des commentaires
"""
import pandas as pd
import logging
from typing import Dict, List, Any
from collections import Counter
import re

logger = logging.getLogger(__name__)


def get_comments_with_sentiment(df: pd.DataFrame, limit: int = 50) -> List[Dict[str, Any]]:
    """
    Récupère les commentaires avec analyse de sentiment

    Args:
        df: DataFrame contenant les données
        limit: Nombre maximum de commentaires

    Returns:
        Liste des commentaires avec sentiment
    """
    try:
        if df.empty or 'Commentaire' not in df.columns:
            return []

        # Filtrer les commentaires non vides
        df_comments = df[df['Commentaire'].notna()].copy()
        df_comments = df_comments.head(limit)

        comments = []
        for _, row in df_comments.iterrows():
            comment_text = str(row.get('Commentaire', ''))

            # Analyse de sentiment simple (à améliorer avec NLP)
            sentiment = analyze_sentiment_simple(comment_text)

            comments.append({
                "text": comment_text,
                "sentiment": sentiment,
                "langue": row.get('Langue', 'FR'),
                "date": str(row.get('Date', '')),
                "formation": row.get('Type de Formation', ''),
                "score": float(row.get('Note_Moyenne', 0)) if 'Note_Moyenne' in row else None
            })

        logger.info(f"✅ {len(comments)} commentaires extraits")
        return comments

    except Exception as e:
        logger.error(f"❌ Erreur dans get_comments_with_sentiment: {e}")
        return []


def analyze_sentiment_simple(text: str) -> str:
    """
    Analyse de sentiment simple basée sur des mots-clés

    Args:
        text: Texte à analyser

    Returns:
        'positif', 'neutre', ou 'negatif'
    """
    text_lower = text.lower()

    # Mots positifs
    positive_words = [
        'excellent', 'très bien', 'parfait', 'super', 'génial', 'bon', 'intéressant',
        'utile', 'enrichissant', 'satisfait', 'content', 'apprécié', 'merci',
        'recommande', 'formidable', 'agréable', 'clair', 'pratique'
    ]

    # Mots négatifs
    negative_words = [
        'mauvais', 'nul', 'décevant', 'ennuyeux', 'difficile', 'compliqué',
        'manque', 'insuffisant', 'pas assez', 'trop court', 'trop long',
        'problème', 'dommage', 'malheureusement', 'insatisfait'
    ]

    positive_count = sum(1 for word in positive_words if word in text_lower)
    negative_count = sum(1 for word in negative_words if word in text_lower)

    if positive_count > negative_count:
        return 'positif'
    elif negative_count > positive_count:
        return 'negatif'
    else:
        return 'neutre'


def get_sentiment_stats(comments: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Calcule les statistiques de sentiment

    Args:
        comments: Liste des commentaires avec sentiment

    Returns:
        Statistiques de sentiment
    """
    try:
        if not comments:
            return {
                "total": 0,
                "positif": 0,
                "neutre": 0,
                "negatif": 0,
                "positif_pct": 0,
                "neutre_pct": 0,
                "negatif_pct": 0
            }

        sentiments = [c['sentiment'] for c in comments]
        total = len(sentiments)

        positif = sentiments.count('positif')
        neutre = sentiments.count('neutre')
        negatif = sentiments.count('negatif')

        return {
            "total": total,
            "positif": positif,
            "neutre": neutre,
            "negatif": negatif,
            "positif_pct": round((positif / total * 100), 1) if total > 0 else 0,
            "neutre_pct": round((neutre / total * 100), 1) if total > 0 else 0,
            "negatif_pct": round((negatif / total * 100), 1) if total > 0 else 0
        }

    except Exception as e:
        logger.error(f"❌ Erreur dans get_sentiment_stats: {e}")
        return {"error": str(e)}


def extract_keywords(comments: List[Dict[str, Any]], top_n: int = 50) -> List[Dict[str, Any]]:
    """
    Extrait les mots-clés les plus fréquents pour le word cloud

    Args:
        comments: Liste des commentaires
        top_n: Nombre de mots à retourner

    Returns:
        Liste des mots avec fréquence
    """
    try:
        if not comments:
            return []

        # Mots à ignorer (stop words français)
        stop_words = {
            'le', 'la', 'les', 'un', 'une', 'des', 'de', 'du', 'et', 'ou', 'mais',
            'dans', 'pour', 'par', 'sur', 'avec', 'sans', 'est', 'sont', 'était',
            'a', 'à', 'au', 'aux', 'ce', 'cette', 'ces', 'que', 'qui', 'dont',
            'il', 'elle', 'nous', 'vous', 'ils', 'elles', 'son', 'sa', 'ses',
            'mon', 'ma', 'mes', 'ton', 'ta', 'tes', 'très', 'plus', 'moins',
            'bien', 'mal', 'pas', 'ne', 'ni', 'si', 'comme', 'tout', 'tous'
        }

        # Extraire tous les mots
        all_words = []
        for comment in comments:
            text = comment['text'].lower()
            # Nettoyer le texte
            text = re.sub(r'[^\w\s]', ' ', text)
            words = text.split()
            # Filtrer les stop words et mots courts
            words = [w for w in words if w not in stop_words and len(w) > 3]
            all_words.extend(words)

        # Compter les fréquences
        word_counts = Counter(all_words)
        most_common = word_counts.most_common(top_n)

        result = [
            {"word": word, "frequency": count}
            for word, count in most_common
        ]

        logger.info(f"✅ {len(result)} mots-clés extraits")
        return result

    except Exception as e:
        logger.error(f"❌ Erreur dans extract_keywords: {e}")
        return []


def get_comments_by_criteria(df: pd.DataFrame,
                             langue: str = None,
                             sentiment: str = None,
                             limit: int = 50) -> List[Dict[str, Any]]:
    """
    Filtre les commentaires selon des critères

    Args:
        df: DataFrame contenant les données
        langue: Filtre par langue ('FR', 'Darija')
        sentiment: Filtre par sentiment ('positif', 'neutre', 'negatif')
        limit: Nombre maximum de commentaires

    Returns:
        Liste des commentaires filtrés
    """
    try:
        comments = get_comments_with_sentiment(df, limit=limit * 2)  # Obtenir plus pour filtrer

        # Filtrer par langue
        if langue:
            comments = [c for c in comments if c['langue'] == langue]

        # Filtrer par sentiment
        if sentiment:
            comments = [c for c in comments if c['sentiment'] == sentiment]

        # Limiter
        comments = comments[:limit]

        logger.info(f"✅ {len(comments)} commentaires filtrés")
        return comments

    except Exception as e:
        logger.error(f"❌ Erreur dans get_comments_by_criteria: {e}")
        return []