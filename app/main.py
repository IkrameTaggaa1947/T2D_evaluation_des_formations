"""
FastAPI Application - Évaluations Formations
Version complète avec toutes les routes
"""
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Créer l'application FastAPI
app = FastAPI(
    title="Évaluations Formations - Safran SED",
    description="Application de gestion et analyse des évaluations de formations",
    version="2.0.0"
)

# Note: Pour changer le port, lancez Uvicorn avec --port 8001

# Chemins
BASE_DIR = Path(__file__).parent.parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"

logger.info(f"📁 BASE_DIR: {BASE_DIR}")
logger.info(f"📁 STATIC: {STATIC_DIR}")
logger.info(f"📁 TEMPLATES: {TEMPLATES_DIR}")

# Créer les dossiers si nécessaire
STATIC_DIR.mkdir(parents=True, exist_ok=True)
TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)

# Monter les fichiers statiques
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# Templates
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# Importer les modules backend
try:
    from .backend.loader import load_data
    from .backend.analytics import (
        calculate_summary_stats,
        get_temporal_analysis,
        get_completion_rates
    )
    logger.info("✅ Modules backend importés avec succès")
except ImportError as e:
    logger.warning(f"⚠️ Certains modules backend ne sont pas disponibles: {e}")
    # Fonctions de fallback

    def load_data():
        import pandas as pd
        return pd.DataFrame()

    def calculate_summary_stats(df):
        return {
            "total_evaluations": 0,
            "moyenne_generale": 0,
            "taux_completion": 0
        }

    def get_temporal_analysis(df):
        return []

    def get_completion_rates(df):
        return {"completion_rate": 0}

# Inclure les routes API
try:
    from .routes import router as api_router
    app.include_router(api_router, prefix="/api/v1")
    logger.info("✅ Routes API incluses")
except ImportError as e:
    logger.warning(f"⚠️ Routes API non disponibles: {e}")


# ============================================
# ROUTES FRONTEND (Pages HTML)
# ============================================

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    """
    Page Dashboard - Vue d'ensemble
    """
    try:
        df = load_data()
        stats = calculate_summary_stats(df)

        return templates.TemplateResponse(
            "dashboard.html",
            {
                "request": request,
                "stats": stats
            }
        )
    except Exception as e:
        logger.error(f"❌ Erreur dashboard: {e}", exc_info=True)
        return JSONResponse(
            content={
                "error": str(e),
                "message": "Erreur lors du chargement du dashboard"
            },
            status_code=500
        )


@app.get("/reponses", response_class=HTMLResponse)
async def reponses(request: Request):
    """
    Page Réponses - Résumé et Individuelles (onglets) avec filtres
    """
    try:
        df = load_data()
        # Récupérer les filtres depuis la requête
        params = request.query_params
        date_debut = params.get('date_debut')
        date_fin = params.get('date_fin')
        formations = params.getlist('formation') if hasattr(params, 'getlist') else params.get(
            'formation', '').split(',') if params.get('formation') else []
        langues = params.getlist('langue') if hasattr(params, 'getlist') else params.get(
            'langue', '').split(',') if params.get('langue') else []

        # Appliquer les filtres si présents
        if date_debut and 'Date' in df.columns:
            df = df[df['Date'] >= date_debut]
        if date_fin and 'Date' in df.columns:
            df = df[df['Date'] <= date_fin]
            if formations and ('Type de Formation' in df.columns or 'formation' in df.columns):
                if 'Type de Formation' in df.columns:
                    df = df[df['Type de Formation'].str.lower().isin(
                        [f.lower() for f in formations])]
                elif 'formation' in df.columns:
                    df = df[df['formation'].str.lower().isin([f.lower()
                                                              for f in formations])]
            if langues and 'Langue' in df.columns:
                df = df[df['Langue'].str.lower().isin([l.lower()
                                                       for l in langues])]

        stats = calculate_summary_stats(df)
        # Limiter à 20 évaluations pour la performance
        evaluations_data = df.head(20).to_dict(
            orient='records') if not df.empty else []

        return templates.TemplateResponse(
            "reponses.html",
            {
                "request": request,
                "stats": stats,
                "evaluations": evaluations_data,
                "total_count": len(df)
            }
        )
    except Exception as e:
        logger.error(f"❌ Erreur page réponses: {e}", exc_info=True)
        return JSONResponse(
            content={"error": str(e)},
            status_code=500
        )


@app.get("/analytics", response_class=HTMLResponse)
async def analytics(request: Request):
    """
    Page Analytics - 5 onglets (Global, Formations, Formateurs, Temporel, Corrélations)
    """
    try:
        df = load_data()
        stats = calculate_summary_stats(df)

        # Données pour les onglets
        temporal_data = get_temporal_analysis(df)
        completion_data = get_completion_rates(df)

        # Top formations (si colonnes disponibles)
        top_formations = []
        if not df.empty and 'Type de Formation' in df.columns and 'Note_Moyenne' in df.columns:
            top_formations = df.groupby('Type de Formation').agg({
                'Note_Moyenne': 'mean',
                'evaluation_id': 'count'
            }).sort_values('Note_Moyenne', ascending=False).head(10).to_dict(orient='index')

        return templates.TemplateResponse(
            "analytics.html",
            {
                "request": request,
                "stats": stats,
                "temporal_data": temporal_data,
                "completion_data": completion_data,
                "top_formations": top_formations
            }
        )
    except Exception as e:
        logger.error(f"❌ Erreur page analytics: {e}", exc_info=True)
        return JSONResponse(
            content={"error": str(e)},
            status_code=500
        )


@app.get("/commentaires", response_class=HTMLResponse)
async def commentaires(request: Request):
    """
    Page Commentaires - Word Cloud + Sentiments + Liste
    """
    try:
        df = load_data()

        # Extraire les commentaires
        comments = []
        if not df.empty and 'Commentaire' in df.columns:
            comments_df = df[df['Commentaire'].notna()].copy()

            # Simulation de sentiment (à remplacer par vraie analyse)
            import random
            sentiments = ['positif', 'neutre', 'negatif']

            for _, row in comments_df.head(30).iterrows():
                comments.append({
                    "text": row.get('Commentaire', ''),
                    "sentiment": random.choice(sentiments),
                    "langue": row.get('Langue', 'FR'),
                    "date": row.get('Date', '2024-01-01')
                })

        # Stats sentiments
        sentiment_stats = {
            "positif": sum(1 for c in comments if c['sentiment'] == 'positif'),
            "neutre": sum(1 for c in comments if c['sentiment'] == 'neutre'),
            "negatif": sum(1 for c in comments if c['sentiment'] == 'negatif')
        }

        # Extraction des topics/keywords
        from app.backend.comments_analysis import extract_keywords
        topics = extract_keywords(comments, top_n=10)

        return templates.TemplateResponse(
            "commentaires.html",
            {
                "request": request,
                "comments": comments,
                "sentiment_stats": sentiment_stats,
                "total_comments": len(comments),
                "topics": topics
            }
        )
    except Exception as e:
        logger.error(f"❌ Erreur page commentaires: {e}", exc_info=True)
        return JSONResponse(
            content={"error": str(e)},
            status_code=500
        )


# ============================================
# ROUTES API (pour AJAX)
# ============================================

@app.get("/api/summary")
async def api_summary():
    """
    API pour récupérer les statistiques résumées
    """
    try:
        df = load_data()
        stats = calculate_summary_stats(df)
        return stats
    except Exception as e:
        logger.error(f"❌ Erreur API summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/temporal")
async def api_temporal(granularity: str = "monthly"):
    """
    API pour l'analyse temporelle
    """
    try:
        df = load_data()

        try:
            from app.backend.temporal_analysis import analyze_temporal
            temporal_data = analyze_temporal(df, granularity=granularity)
        except ImportError:
            temporal_data = get_temporal_analysis(df)

        return temporal_data
    except Exception as e:
        logger.error(f"❌ Erreur API temporal: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/evaluations")
async def api_evaluations(
    skip: int = 0,
    limit: int = 20,
    formation: str = None,
    formateur: str = None
):
    """
    API pour récupérer les évaluations avec pagination et filtres
    """
    try:
        df = load_data()

        # Appliquer les filtres
        if formation and 'Type de Formation' in df.columns:
            df = df[df['Type de Formation'] == formation]

        if formateur and 'ID Formateur' in df.columns:
            df = df[df['ID Formateur'] == formateur]

        # Pagination
        total = len(df)
        df_page = df.iloc[skip:skip + limit]

        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "data": df_page.to_dict(orient='records')
        }
    except Exception as e:
        logger.error(f"❌ Erreur API evaluations: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# HEALTH CHECK & METADATA
# ============================================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        df = load_data()
        data_loaded = not df.empty
    except:
        data_loaded = False

    return {
        "status": "healthy",
        "version": "2.0.0",
        "static_exists": STATIC_DIR.exists(),
        "templates_exists": TEMPLATES_DIR.exists(),
        "data_loaded": data_loaded
    }


@app.get("/ready")
async def readiness_check():
    """Readiness check"""
    try:
        df = load_data()
        return {
            "status": "ready",
            "data_loaded": True,
            "records": len(df)
        }
    except Exception as e:
        logger.error(f"❌ Readiness check failed: {e}")
        raise HTTPException(
            status_code=503,
            detail=f"Service not ready: {str(e)}"
        )


# ============================================
# GESTION DES ERREURS
# ============================================

@app.exception_handler(404)
async def not_found_handler(request: Request, exc: HTTPException):
    """Gestionnaire 404"""
    return JSONResponse(
        status_code=404,
        content={
            "error": "Page non trouvée",
            "path": str(request.url.path)
        }
    )


@app.exception_handler(500)
async def internal_error_handler(request: Request, exc: Exception):
    """Gestionnaire 500"""
    logger.error(f"❌ Erreur 500: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Erreur interne du serveur",
            "message": str(exc)
        }
    )


# ============================================
# MAIN
# ============================================

if __name__ == "__main__":
    import uvicorn
    logger.info("🚀 Démarrage de l'application...")
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8001,
        reload=True
    )
