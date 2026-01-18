"""
Module d'analytics pour l'application d'évaluation des formations
Contient toutes les fonctions d'analyse statistique principales
"""
import pandas as pd
import numpy as np
import logging
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)


def calculate_summary_stats(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Calcule les statistiques de résumé principales pour le dashboard

    Args:
        df: DataFrame contenant les données d'évaluation

    Returns:
        Dictionnaire contenant les statistiques principales
    """
    try:
        if df.empty:
            return {
                "total_evaluations": 0,
                "evaluations_completes": 0,
                "taux_completion": 0,
                "moyenne_generale": 0,
                "moyenne_satisfaction": 0,
                "moyenne_contenu": 0,
                "moyenne_logistique": 0,
                "moyenne_applicabilite": 0,
            }

        stats = {
            "total_evaluations": len(df),
        }

        # Évaluations complètes
        if 'Évaluation_Complète' in df.columns:
            stats["evaluations_completes"] = int(df['Évaluation_Complète'].sum())
            stats["taux_completion"] = round(
                (stats["evaluations_completes"] / stats["total_evaluations"] * 100), 2
            ) if stats["total_evaluations"] > 0 else 0
        else:
            stats["evaluations_completes"] = stats["total_evaluations"]
            stats["taux_completion"] = 100.0

        # Moyennes par critère
        stats["moyenne_satisfaction"] = round(df['Satisfaction'].mean(), 2) if 'Satisfaction' in df.columns else 0
        stats["moyenne_contenu"] = round(df['Contenu'].mean(), 2) if 'Contenu' in df.columns else 0
        stats["moyenne_logistique"] = round(df['Logistique'].mean(), 2) if 'Logistique' in df.columns else 0
        stats["moyenne_applicabilite"] = round(df['Applicabilité'].mean(), 2) if 'Applicabilité' in df.columns else 0

        # Moyenne générale
        if 'Note_Moyenne' in df.columns:
            stats["moyenne_generale"] = round(df['Note_Moyenne'].mean(), 2)
        else:
            # Calculer la moyenne si pas de colonne Note_Moyenne
            criteres = ['Satisfaction', 'Contenu', 'Logistique', 'Applicabilité']
            moyennes = [stats[f"moyenne_{c.lower()}"] for c in criteres if f"moyenne_{c.lower()}" in stats]
            stats["moyenne_generale"] = round(np.mean(moyennes), 2) if moyennes else 0

        logger.info(f"✅ Statistiques calculées: {stats['total_evaluations']} évaluations")
        return stats

    except Exception as e:
        logger.error(f"❌ Erreur dans calculate_summary_stats: {e}", exc_info=True)
        return {
            "error": str(e),
            "total_evaluations": 0,
            "moyenne_generale": 0
        }


def get_temporal_analysis(df: pd.DataFrame, granularity: str = 'monthly') -> List[Dict[str, Any]]:
    """
    Analyse temporelle des évaluations

    Args:
        df: DataFrame contenant les données d'évaluation
        granularity: Granularité ('daily', 'weekly', 'monthly', 'quarterly', 'yearly')

    Returns:
        Liste de dictionnaires contenant les données temporelles
    """
    try:
        if df.empty:
            return []

        # Mapping des granularités
        granularity_map = {
            'daily': 'Date',
            'weekly': 'Semaine',
            'monthly': 'Année_Mois',
            'quarterly': 'Trimestre',
            'yearly': 'Année'
        }

        group_col = granularity_map.get(granularity, 'Année_Mois')

        # Créer une copie pour éviter les modifications sur le DataFrame original
        df_temp = df.copy()

        # Vérifier que la colonne existe, sinon la créer
        if group_col not in df_temp.columns:
            logger.warning(f"⚠️ Colonne {group_col} non trouvée, création depuis Date")

            if 'Date' in df_temp.columns:
                # Convertir la date en datetime
                df_temp['Date'] = pd.to_datetime(df_temp['Date'])

                if granularity == 'monthly':
                    # Créer Année_Mois au format string 'YYYY-MM'
                    df_temp['Année_Mois'] = df_temp['Date'].dt.strftime('%Y-%m')
                    group_col = 'Année_Mois'
                elif granularity == 'yearly':
                    df_temp['Année'] = df_temp['Date'].dt.year.astype(str)
                    group_col = 'Année'
                elif granularity == 'quarterly':
                    df_temp['Trimestre'] = df_temp['Date'].dt.to_period('Q').astype(str)
                    group_col = 'Trimestre'
                elif granularity == 'weekly':
                    df_temp['Semaine'] = df_temp['Date'].dt.isocalendar().year.astype(str) + '-W' + df_temp[
                        'Date'].dt.isocalendar().week.astype(str).str.zfill(2)
                    group_col = 'Semaine'
                elif granularity == 'daily':
                    # Garder Date telle quelle
                    group_col = 'Date'
                    df_temp['Date'] = df_temp['Date'].dt.strftime('%Y-%m-%d')
            else:
                logger.error("❌ Colonne Date non trouvée pour l'analyse temporelle")
                return []

        # Vérifier à nouveau que la colonne existe
        if group_col not in df_temp.columns:
            logger.error(f"❌ Impossible de créer la colonne {group_col}")
            return []

        # Agrégation des données
        agg_dict = {}

        if 'Note_Moyenne' in df_temp.columns:
            agg_dict['Note_Moyenne'] = ['mean', 'count']

        for col in ['Satisfaction', 'Contenu', 'Logistique', 'Applicabilité']:
            if col in df_temp.columns:
                agg_dict[col] = 'mean'

        if not agg_dict:
            return []

        # Grouper par la colonne appropriée
        df_grouped = df_temp.groupby(group_col, as_index=False).agg(agg_dict)

        # Aplatir les colonnes multi-index
        if isinstance(df_grouped.columns, pd.MultiIndex):
            df_grouped.columns = ['_'.join(col).strip('_') for col in df_grouped.columns.values]
        else:
            # Pour les colonnes simples, s'assurer que la colonne de groupage a un nom
            if df_grouped.columns[0] == group_col:
                # Garder le nom original
                pass
            else:
                # Renommer la première colonne
                df_grouped = df_grouped.rename(columns={df_grouped.columns[0]: group_col})

        # Renommer les colonnes
        rename_map = {}

        # D'abord renommer la colonne de période
        rename_map[group_col] = 'periode'

        # Puis les colonnes d'aggrégation
        if 'Note_Moyenne_mean' in df_grouped.columns:
            rename_map['Note_Moyenne_mean'] = 'note_moyenne'
        elif 'Note_Moyenne' in df_grouped.columns and len(agg_dict) == 1:
            # Cas où on n'a qu'une seule agrégation
            rename_map['Note_Moyenne'] = 'note_moyenne'

        if 'Note_Moyenne_count' in df_grouped.columns:
            rename_map['Note_Moyenne_count'] = 'nombre_evaluations'
        elif 'count' in df_grouped.columns:
            rename_map['count'] = 'nombre_evaluations'

        for col in ['Satisfaction', 'Contenu', 'Logistique', 'Applicabilité']:
            col_key = f'{col}_mean' if f'{col}_mean' in df_grouped.columns else col
            if col_key in df_grouped.columns:
                rename_map[col_key] = f'{col.lower()}_moyenne'

        # Appliquer le renommage
        df_grouped = df_grouped.rename(columns=rename_map)

        # S'assurer que 'periode' existe avant de trier
        if 'periode' not in df_grouped.columns:
            # Si le renommage n'a pas fonctionné, utiliser la première colonne
            df_grouped = df_grouped.rename(columns={df_grouped.columns[0]: 'periode'})

        # Trier par période - s'assurer que c'est bien triable
        try:
            # Si les périodes sont des dates au format string, convertir pour un tri correct
            if granularity == 'monthly' and all(isinstance(p, str) and '-' in p for p in df_grouped['periode']):
                # Créer une colonne temporaire pour trier
                df_grouped['sort_key'] = pd.to_datetime(df_grouped['periode'] + '-01')
                df_grouped = df_grouped.sort_values('sort_key')
                df_grouped = df_grouped.drop('sort_key', axis=1)
            else:
                # Trier normalement
                df_grouped = df_grouped.sort_values('periode')
        except Exception as sort_error:
            logger.warning(f"⚠️ Impossible de trier par période: {sort_error}, tri alphabétique")
            df_grouped = df_grouped.sort_values('periode', na_position='last')

        # Convertir en liste de dictionnaires
        result = df_grouped.to_dict(orient='records')

        # Arrondir les valeurs numériques
        for item in result:
            for key, value in item.items():
                if isinstance(value, (int, float)) and key != 'periode':
                    if key == 'nombre_evaluations':
                        item[key] = int(value)
                    else:
                        item[key] = round(value, 2)

        logger.info(f"✅ Analyse temporelle: {len(result)} périodes ({granularity})")
        return result

    except Exception as e:
        logger.error(f"❌ Erreur dans get_temporal_analysis: {e}", exc_info=True)
        return []

def get_completion_rates(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Calcule les taux de complétion des évaluations

    Args:
        df: DataFrame contenant les données d'évaluation

    Returns:
        Dictionnaire contenant les taux de complétion
    """
    try:
        if df.empty:
            return {
                "total": 0,
                "completed": 0,
                "incomplete": 0,
                "completion_rate": 0
            }

        total = len(df)

        if 'Évaluation_Complète' in df.columns:
            completed = int(df['Évaluation_Complète'].sum())
            incomplete = total - completed
            completion_rate = round((completed / total * 100), 2) if total > 0 else 0
        else:
            completed = total
            incomplete = 0
            completion_rate = 100.0

        result = {
            "total": total,
            "completed": completed,
            "incomplete": incomplete,
            "completion_rate": completion_rate
        }

        # Analyse par type de formation
        if 'Type de Formation' in df.columns and 'Évaluation_Complète' in df.columns:
            completion_by_type = {}
            for formation_type in df['Type de Formation'].unique():
                df_type = df[df['Type de Formation'] == formation_type]
                total_type = len(df_type)
                completed_type = int(df_type['Évaluation_Complète'].sum())
                completion_by_type[formation_type] = {
                    "total": total_type,
                    "completed": completed_type,
                    "rate": round((completed_type / total_type * 100), 2) if total_type > 0 else 0
                }
            result["completion_by_type"] = completion_by_type

        logger.info(f"✅ Taux de complétion: {completion_rate}%")
        return result

    except Exception as e:
        logger.error(f"❌ Erreur dans get_completion_rates: {e}", exc_info=True)
        return {
            "error": str(e),
            "total": 0,
            "completion_rate": 0
        }


def get_scores_distribution(df: pd.DataFrame, criterion: Optional[str] = None) -> Dict[str, Any]:
    """
    Distribution des scores par critère

    Args:
        df: DataFrame contenant les données
        criterion: Critère spécifique (Satisfaction, Contenu, etc.) ou None pour tous

    Returns:
        Distribution des scores
    """
    try:
        if df.empty:
            return {"error": "Données vides"}

        criteria = ['Satisfaction', 'Contenu', 'Logistique', 'Applicabilité']

        if criterion and criterion in df.columns:
            # Distribution pour un seul critère
            distribution = df[criterion].value_counts().sort_index().to_dict()
            return {
                "criterion": criterion,
                "distribution": {int(k): int(v) for k, v in distribution.items()},
                "moyenne": round(df[criterion].mean(), 2),
                "mediane": round(df[criterion].median(), 2)
            }
        else:
            # Distribution pour tous les critères
            result = {}
            for crit in criteria:
                if crit in df.columns:
                    distribution = df[crit].value_counts().sort_index().to_dict()
                    result[crit] = {
                        "distribution": {int(k): int(v) for k, v in distribution.items()},
                        "moyenne": round(df[crit].mean(), 2),
                        "mediane": round(df[crit].median(), 2)
                    }
            return result

    except Exception as e:
        logger.error(f"❌ Erreur dans get_scores_distribution: {e}")
        return {"error": str(e)}


def get_formations_ranking(df: pd.DataFrame, top_n: int = 10) -> List[Dict[str, Any]]:
    """
    Ranking des formations par performance

    Args:
        df: DataFrame contenant les données
        top_n: Nombre de formations à retourner

    Returns:
        Liste des meilleures formations
    """
    try:
        if df.empty or 'Type de Formation' not in df.columns:
            return []

        # Grouper par formation
        formations = df.groupby('Type de Formation').agg({
            'Note_Moyenne': 'mean' if 'Note_Moyenne' in df.columns else 'count',
            'evaluation_id': 'count',
            'Satisfaction': 'mean' if 'Satisfaction' in df.columns else 'count'
        }).reset_index()

        formations.columns = ['formation', 'score_moyen', 'nombre_evaluations', 'satisfaction_moyenne']
        formations = formations.sort_values('score_moyen', ascending=False).head(top_n)

        result = []
        for idx, row in formations.iterrows():
            result.append({
                "rang": len(result) + 1,
                "formation": row['formation'],
                "score_moyen": round(row['score_moyen'], 2),
                "nombre_evaluations": int(row['nombre_evaluations']),
                "satisfaction_moyenne": round(row['satisfaction_moyenne'], 2)
            })

        logger.info(f"✅ Ranking formations: {len(result)} formations")
        return result

    except Exception as e:
        logger.error(f"❌ Erreur dans get_formations_ranking: {e}")
        return []


def get_formateurs_stats(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """
    Statistiques par formateur

    Args:
        df: DataFrame contenant les données

    Returns:
        Liste des statistiques par formateur
    """
    try:
        if df.empty or 'ID Formateur' not in df.columns:
            return []

        # Grouper par formateur
        formateurs = df.groupby('ID Formateur').agg({
            'Note_Moyenne': ['mean', 'count'] if 'Note_Moyenne' in df.columns else ['count'],
            'Satisfaction': 'mean' if 'Satisfaction' in df.columns else 'count'
        }).reset_index()

        # Aplatir colonnes
        formateurs.columns = ['_'.join(str(col)).strip('_') for col in formateurs.columns.values]
        formateurs = formateurs.rename(columns={
            'ID Formateur': 'formateur_id',
            'Note_Moyenne_mean': 'score_moyen',
            'Note_Moyenne_count': 'nombre_formations',
            'Satisfaction_mean': 'satisfaction_moyenne'
        })

        # Filtrer minimum 3 évaluations
        formateurs = formateurs[formateurs['nombre_formations'] >= 3]
        formateurs = formateurs.sort_values('score_moyen', ascending=False)

        result = formateurs.to_dict(orient='records')

        # Arrondir
        for item in result:
            if 'score_moyen' in item:
                item['score_moyen'] = round(item['score_moyen'], 2)
            if 'satisfaction_moyenne' in item:
                item['satisfaction_moyenne'] = round(item['satisfaction_moyenne'], 2)
            if 'nombre_formations' in item:
                item['nombre_formations'] = int(item['nombre_formations'])

        logger.info(f"✅ Stats formateurs: {len(result)} formateurs")
        return result

    except Exception as e:
        logger.error(f"❌ Erreur dans get_formateurs_stats: {e}")
        return []


def get_correlations_matrix(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Matrice de corrélation entre critères

    Args:
        df: DataFrame contenant les données

    Returns:
        Matrice de corrélation
    """
    try:
        criteria = ['Satisfaction', 'Contenu', 'Logistique', 'Applicabilité']
        available_criteria = [c for c in criteria if c in df.columns]

        if len(available_criteria) < 2:
            return {"error": "Pas assez de critères pour calculer les corrélations"}

        # Calculer la matrice de corrélation
        corr_matrix = df[available_criteria].corr().round(2)

        # Convertir en format JSON-friendly
        result = {
            "criteria": available_criteria,
            "matrix": corr_matrix.to_dict(),
            "pairs": []
        }

        # Extraire les paires les plus corrélées
        for i in range(len(available_criteria)):
            for j in range(i + 1, len(available_criteria)):
                corr_value = corr_matrix.iloc[i, j]
                result["pairs"].append({
                    "critere1": available_criteria[i],
                    "critere2": available_criteria[j],
                    "correlation": float(corr_value),
                    "force": "Forte" if abs(corr_value) > 0.7 else "Modérée" if abs(corr_value) > 0.4 else "Faible"
                })

        # Trier par corrélation absolue
        result["pairs"] = sorted(result["pairs"], key=lambda x: abs(x["correlation"]), reverse=True)

        logger.info(f"✅ Matrice de corrélation calculée")
        return result

    except Exception as e:
        logger.error(f"❌ Erreur dans get_correlations_matrix: {e}")
        return {"error": str(e)}


def get_performance_by_type(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """
    Performance par type de formation

    Args:
        df: DataFrame contenant les données

    Returns:
        Liste des performances par type
    """
    try:
        if df.empty or 'Type de Formation' not in df.columns:
            return []

        types_performance = df.groupby('Type de Formation').agg({
            'Note_Moyenne': 'mean' if 'Note_Moyenne' in df.columns else 'count',
            'Satisfaction': 'mean' if 'Satisfaction' in df.columns else 'count',
            'Évaluation_Complète': 'mean' if 'Évaluation_Complète' in df.columns else 'count',
            'evaluation_id': 'count'
        }).reset_index()

        types_performance.columns = [
            'type_formation', 'score_moyen', 'satisfaction_moyenne',
            'taux_completion', 'nombre_evaluations'
        ]

        if 'Évaluation_Complète' in df.columns:
            types_performance['taux_completion'] = types_performance['taux_completion'] * 100
        else:
            types_performance['taux_completion'] = 100.0

        result = types_performance.to_dict(orient='records')

        # Arrondir
        for item in result:
            item['score_moyen'] = round(item['score_moyen'], 2)
            item['satisfaction_moyenne'] = round(item['satisfaction_moyenne'], 2)
            item['taux_completion'] = round(item['taux_completion'], 2)
            item['nombre_evaluations'] = int(item['nombre_evaluations'])

        logger.info(f"✅ Performance par type: {len(result)} types")
        return result

    except Exception as e:
        logger.error(f"❌ Erreur dans get_performance_by_type: {e}")
        return []