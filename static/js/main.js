// ================================================
// Main JavaScript - Safran SED
// ================================================

console.log(' Application chargée');

// ============================================
// GESTION DES ONGLETS
// ============================================

function initTabs() {
    const tabs = document.querySelectorAll('.tab');
    const tabContents = document.querySelectorAll('.tab-content');

    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            // Retirer la classe active de tous les onglets
            tabs.forEach(t => t.classList.remove('active'));
            tabContents.forEach(tc => tc.classList.remove('active'));

            // Ajouter la classe active à l'onglet cliqué
            tab.classList.add('active');
            const targetId = tab.getAttribute('data-tab');
            const targetContent = document.getElementById(targetId);
            if (targetContent) {
                targetContent.classList.add('active');
            }
        });
    });
}

// ============================================
// INITIALISATION
// ============================================

document.addEventListener('DOMContentLoaded', () => {
    console.log('✅ DOM chargé, initialisation des composants...');
    initTabs();
    console.log('✅ Tous les composants sont initialisés');

    // Filtres Réponses page
    const applyBtn = document.querySelector('.filters .btn-primary');
    if (applyBtn) {
        applyBtn.addEventListener('click', async function (e) {
            e.preventDefault();
            // Get filter values
            const dateDebut = document.getElementById('filter-date-debut').value;
            const dateFin = document.getElementById('filter-date-fin').value;
            const formationSelect = document.getElementById('filter-formation');
            const formation = Array.from(formationSelect.selectedOptions).map(opt => opt.value).filter(v => v).join(',');
            const langueSelect = document.getElementById('filter-langue');
            const langue = Array.from(langueSelect.selectedOptions).map(opt => opt.value).filter(v => v).join(',');

            // Build query string
            let params = [];
            if (dateDebut) params.push(`date_debut=${dateDebut}`);
            if (dateFin) params.push(`date_fin=${dateFin}`);
            if (formation) params.push(`type_formation=${encodeURIComponent(formation)}`);
            if (langue) params.push(`langue=${encodeURIComponent(langue)}`);
            const query = params.length ? '?' + params.join('&') : '';

            // Fetch filtered evaluations
            try {
                const res = await fetch(`/evaluations${query}`);
                const data = await res.json();
                if (data && data.data) {
                    updateEvaluationsTab(data.data);
                }
            } catch (err) {
                console.error('Erreur lors du filtrage:', err);
            }
        });
    }
});

// Update the Réponses Individuelles tab with filtered evaluations
function updateEvaluationsTab(evaluations) {
    const tab = document.getElementById('tab-individuelles');
    if (!tab) return;
    if (!evaluations || evaluations.length === 0) {
        tab.innerHTML = '<div class="empty-state">Aucune réponse trouvée pour ces filtres.</div>';
        return;
    }
    let html = '<div class="space-y-4">';
    evaluations.forEach(eval => {
        // Helper to render stars
        function renderStars(val) {
            val = parseInt(val) || 0;
            let stars = '';
            for (let i = 0; i < 5; i++) {
                if (i < val) {
                    stars += '<i class="fas fa-star text-yellow-400 text-sm"></i>';
                } else {
                    stars += '<i class="far fa-star text-gray-300 text-sm"></i>';
                }
            }
            return stars + `<span class="text-xs ml-1 font-bold text-gray-700">${val}/5</span>`;
        }

        // Badge
        let badge = '';
        if (eval['Évaluation_Complète'] === false) {
            badge = '<span class="badge badge-success"><i class="fas fa-exclamation-circle mr-1"></i>Partielle</span>';
        } else {
            badge = '<span class="badge badge-success"><i class="fas fa-check-circle mr-1"></i>Complète</span>';
        }

        html += `<div class="card searchable-item">
            <div class="card-body">
                <div class="flex justify-between items-start mb-4">
                    <div>
                        <h3 class="text-lg font-bold text-gray-800">${eval['Type de Formation'] || eval['formation'] || 'Formation N/A'}</h3>
                        <p class="text-sm text-gray-600"><i class="fas fa-calendar mr-1"></i> ${eval['Date'] || 'N/A'}${eval['ID Formation'] ? ` | <i class='fas fa-hashtag ml-2 mr-1'></i>${eval['ID Formation']}` : ''}</p>
                    </div>
                    ${badge}
                </div>
                <div class="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
                    <div><p class="text-xs text-gray-600 mb-1 font-semibold">Satisfaction</p><div class="flex items-center gap-1">${renderStars(eval['Satisfaction'])}</div></div>
                    <div><p class="text-xs text-gray-600 mb-1 font-semibold">Contenu</p><div class="flex items-center gap-1">${renderStars(eval['Contenu'])}</div></div>
                    <div><p class="text-xs text-gray-600 mb-1 font-semibold">Logistique</p><div class="flex items-center gap-1">${renderStars(eval['Logistique'])}</div></div>
                    <div><p class="text-xs text-gray-600 mb-1 font-semibold">Applicabilité</p><div class="flex items-center gap-1">${renderStars(eval['Applicabilité'])}</div></div>
                </div>
                <div class="mt-2"><span class="text-xs text-gray-500">${eval['Commentaire'] ? `<i class='fas fa-comment-dots mr-1'></i>${eval['Commentaire']}` : ''}</span></div>
            </div>
        </div>`;
    });
    html += '</div>';
    tab.innerHTML = html;
}
});