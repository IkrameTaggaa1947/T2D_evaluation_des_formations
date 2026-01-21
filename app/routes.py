"""
API Routes pour les évaluations
Routes API REST pour les opérations avancées
"""
from app.backend.analytics import (
    get_scores_distribution,
    get_correlations_matrix,
    get_performance_by_type
)
from app.backend.comments_analysis import (
    get_comments_with_sentiment,
    get_sentiment_stats,
    extract_keywords,
    get_comments_by_criteria
)
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response
from typing import Optional
from datetime import date
from app.backend.loader import load_data
import pandas as pd
import logging

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Evaluations API"])

# ============================================
# ROUTES DE DONNÉES
# ============================================


@router.get("/evaluations")
async def get_evaluations(
        skip: int = Query(0, ge=0),
        limit: int = Query(100, le=1000),
        type_formation: Optional[str] = None,
        date_debut: Optional[date] = None,
        date_fin: Optional[date] = None,
        formateur: Optional[str] = None
):
    """
    Récupère la liste des évaluations avec filtres et pagination
    """
    try:
        df = load_data()

        # Appliquer les filtres
        if type_formation and 'Type de Formation' in df.columns:
            df = df[df['Type de Formation'] == type_formation]

        if date_debut and 'Date' in df.columns:
            df = df[df['Date'] >= pd.to_datetime(date_debut)]

        if date_fin and 'Date' in df.columns:
            df = df[df['Date'] <= pd.to_datetime(date_fin)]

        if formateur and 'ID Formateur' in df.columns:
            df = df[df['ID Formateur'] == formateur]

        # Pagination
        total = len(df)
        df = df.iloc[skip:skip + limit]

        # Convertir en JSON
        records = df.to_dict(orient='records')

        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "count": len(records),
            "data": records
        }

    except Exception as e:
        logger.error(f"❌ Erreur get_evaluations: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/evaluations/{evaluation_id}")
async def get_evaluation(evaluation_id: str):
    """
    Récupère une évaluation spécifique par ID
    """
    try:
        df = load_data()

        # Filtrer par ID
        if 'evaluation_id' in df.columns:
            eval_data = df[df['evaluation_id'] == evaluation_id]
        elif 'ID Formation' in df.columns:
            eval_data = df[df['ID Formation'] == evaluation_id]
        else:
            raise HTTPException(
                status_code=404, detail="Colonne ID non trouvée")

        if eval_data.empty:
            raise HTTPException(
                status_code=404, detail="Évaluation non trouvée")

        return eval_data.iloc[0].to_dict()

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Erreur get_evaluation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# ROUTES D'ANALYTICS
# ============================================

@router.get("/analytics/summary")
async def get_summary_stats():
    """
    Statistiques résumées globales
    """
    try:
        df = load_data()
        from app.backend.analytics import calculate_summary_stats
        stats = calculate_summary_stats(df)
        return stats
    except Exception as e:
        logger.error(f"❌ Erreur summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/temporal")
async def get_temporal_analysis(
        granularity: str = Query(
            "monthly", regex="^(daily|weekly|monthly|quarterly|yearly)$")
):
    """
    Analyse temporelle avec granularité configurable
    """
    try:
        df = load_data()

        try:
            from app.backend.temporal_analysis import analyze_temporal
            temporal_data = analyze_temporal(df, granularity=granularity)
        except ImportError:
            from app.backend.analytics import get_temporal_analysis
            temporal_data = get_temporal_analysis(df)

        return temporal_data
    except Exception as e:
        logger.error(f"❌ Erreur temporal: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/completion")
async def get_completion_analysis():
    """
    Analyse des taux de complétion
    """
    try:
        df = load_data()
        from app.backend.analytics import get_completion_rates
        completion_data = get_completion_rates(df)
        return completion_data
    except Exception as e:
        logger.error(f"❌ Erreur completion: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/scores")
async def get_scores_analysis():
    """
    Analyse détaillée des scores
    """
    try:
        df = load_data()

        # Calculer les distributions
        result = {
            "satisfaction": df['Satisfaction'].value_counts().to_dict() if 'Satisfaction' in df.columns else {},
            "contenu": df['Contenu'].value_counts().to_dict() if 'Contenu' in df.columns else {},
            "logistique": df['Logistique'].value_counts().to_dict() if 'Logistique' in df.columns else {},
            "applicabilite": df['Applicabilité'].value_counts().to_dict() if 'Applicabilité' in df.columns else {},
        }

        return result
    except Exception as e:
        logger.error(f"❌ Erreur scores: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/formations")
async def get_formations_ranking():
    """
    Ranking des formations par performance
    """
    try:
        df = load_data()

        if 'Type de Formation' not in df.columns or 'Note_Moyenne' not in df.columns:
            return {"error": "Colonnes nécessaires manquantes"}

        ranking = df.groupby('Type de Formation').agg({
            'Note_Moyenne': 'mean',
            'evaluation_id': 'count'
        }).reset_index()

        ranking.columns = ['formation', 'score_moyen', 'nombre_evaluations']
        ranking = ranking.sort_values('score_moyen', ascending=False)

        return ranking.to_dict(orient='records')
    except Exception as e:
        logger.error(f"❌ Erreur formations ranking: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/formateurs")
async def get_formateurs_stats():
    """
    Statistiques par formateur
    """
    try:
        df = load_data()

        if 'ID Formateur' not in df.columns or 'Note_Moyenne' not in df.columns:
            return {"error": "Colonnes nécessaires manquantes"}

        stats = df.groupby('ID Formateur').agg({
            'Note_Moyenne': ['mean', 'count'],
            'Satisfaction': 'mean'
        }).reset_index()

        stats.columns = ['_'.join(col).strip('_') if col[1] else col[0]
                         for col in stats.columns.values]

        stats = stats.rename(columns={
            'ID Formateur': 'formateur_id',
            'Note_Moyenne_mean': 'score_moyen',
            'Note_Moyenne_count': 'nombre_formations',
            'Satisfaction_mean': 'satisfaction_moyenne'
        })

        stats = stats.sort_values('score_moyen', ascending=False)

        return stats.to_dict(orient='records')
    except Exception as e:
        logger.error(f"❌ Erreur formateurs stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# ROUTES COMMENTAIRES
# ============================================


@router.get("/commentaires")
async def get_commentaires(
    langue: Optional[str] = None,
    sentiment: Optional[str] = None,
    limit: int = Query(50, le=500)
):
    """
    Récupère les commentaires avec filtres et extrait les topics
    """
    try:
        df = load_data()

        if 'Commentaire' not in df.columns:
            return {"comments": [], "total": 0, "topics": []}

        # Filtrer les commentaires non vides
        df_comments = df[df['Commentaire'].notna()].copy()

        # Filtrer par langue
        if langue and 'Langue' in df_comments.columns:
            df_comments = df_comments[df_comments['Langue'] == langue]

        # Limiter le nombre
        df_comments = df_comments.head(limit)

        comments = []
        for _, row in df_comments.iterrows():
            comments.append({
                "text": row.get('Commentaire', ''),
                "langue": row.get('Langue', 'FR'),
                "date": str(row.get('Date', '')),
                "formation": row.get('Type de Formation', ''),
                "score": float(row.get('Note_Moyenne', 0)) if 'Note_Moyenne' in row else None
            })

        # Extract topics/keywords from comments
        topics = extract_keywords(comments, top_n=10)

        return {
            "comments": comments,
            "total": len(df_comments),
            "limit": limit,
            "topics": topics
        }
    except Exception as e:
        logger.error(f"❌ Erreur commentaires: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# ROUTES D'EXPORT
# ============================================

@router.get("/export/csv")
async def export_csv():
    """
    Exporte toutes les données en CSV
    """
    try:
        df = load_data()
        csv_data = df.to_csv(index=False, encoding='utf-8-sig')

        return Response(
            content=csv_data,
            media_type="text/csv",
            headers={
                "Content-Disposition": "attachment; filename=evaluations_export.csv"
            }
        )
    except Exception as e:
        logger.error(f"❌ Erreur export CSV: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# ROUTES UTILITAIRES
# ============================================

@router.get("/types-formation")
async def get_formation_types():
    """
    Liste des types de formation disponibles
    """
    try:
        df = load_data()
        if 'Type de Formation' in df.columns:
            types = df['Type de Formation'].unique().tolist()
            return {"types": types, "count": len(types)}
        return {"types": [], "count": 0}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/formateurs")
async def get_formateurs():
    """
    Liste des formateurs
    """
    try:
        df = load_data()
        if 'ID Formateur' in df.columns:
            formateurs = df['ID Formateur'].unique().tolist()
            return {"formateurs": formateurs, "count": len(formateurs)}
        return {"formateurs": [], "count": 0}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/metadata")
async def get_metadata():
    """
    Métadonnées sur le dataset
    """
    try:
        df = load_data()

        metadata = {
            "total_records": len(df),
            "columns": list(df.columns),
            "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        }

        # Ajouter les plages de dates
        if 'Date' in df.columns:
            metadata["date_range"] = {
                "min": str(df['Date'].min()),
                "max": str(df['Date'].max())
            }

        # Ajouter les comptes uniques
        unique_counts = {}
        for col in ['Type de Formation', 'ID Formateur']:
            if col in df.columns:
                unique_counts[col] = int(df[col].nunique())

        metadata["unique_counts"] = unique_counts

        return metadata
    except Exception as e:
        logger.error(f"❌ Erreur metadata: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/comments/sentiment")
async def get_comments_sentiment():
    """
    Analyse de sentiment des commentaires
    """
    try:
        df = load_data()
        comments = get_comments_with_sentiment(df, limit=100)
        sentiment_stats = get_sentiment_stats(comments)

        return {
            "comments": comments[:30],  # Limiter pour la réponse
            "stats": sentiment_stats,
            "total": len(comments)
        }
    except Exception as e:
        logger.error(f"❌ Erreur sentiment: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/comments/wordcloud")
async def get_wordcloud_data(langue: str = None, top_n: int = 50):
    """
    Données pour le word cloud
    """
    try:
        df = load_data()
        comments = get_comments_with_sentiment(df, limit=200)

        # Filtrer par langue si spécifié
        if langue:
            comments = [c for c in comments if c['langue'] == langue]

        keywords = extract_keywords(comments, top_n=top_n)

        return {
            "keywords": keywords,
            "total_comments": len(comments)
        }
    except Exception as e:
        logger.error(f"❌ Erreur wordcloud: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/correlations")
async def get_correlations():
    """
    Matrice de corrélation entre critères
    """
    try:
        df = load_data()
        correlations = get_correlations_matrix(df)
        return correlations
    except Exception as e:
        logger.error(f"❌ Erreur correlations: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/scores/distribution")
async def get_scores_dist(criterion: str = None):
    """
    Distribution des scores par critère
    """
    try:
        df = load_data()
        distribution = get_scores_distribution(df, criterion=criterion)
        return distribution
    except Exception as e:
        logger.error(f"❌ Erreur distribution: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/performance-by-type")
async def get_perf_by_type():
    """
    Performance par type de formation
    """
    try:
        df = load_data()
        performance = get_performance_by_type(df)
        return performance
    except Exception as e:
        logger.error(f"❌ Erreur performance: {e}")
        raise HTTPException(status_code=500, detail=str(e))
