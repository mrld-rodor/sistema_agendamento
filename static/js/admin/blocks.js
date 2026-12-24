/**
 * blocks.js – Admin: gerenciar bloqueios de qualquer profissional.
 * Inclui: listar, criar (4 tipos), editar (3 tipos), excluir (3 tipos).
 */

let _blocksCache = null;

document.addEventListener('DOMContentLoaded', function() {
    carregarProfissionais();
    document.getElementById('profissionalSelect').addEventListener('change', carregarBloqueios);

    // Handlers dos forms de criação
    document.getElementById('blockDayForm').addEventListener('submit', criarDia);
    document.getElementById('blockTimeForm').addEventListener('submit', criarHorario);
    document.getElementById('periodBlockForm').addEventListener('submit', criarPeriodo);
    document.getElementById('recurringBlockForm').addEventListener('submit', criarRecorrente);
});

function fecharModal(id) {
    document.getElementById(id).classList.add('hidden');
}

function _profIdSelecionado() {
    const profId = document.getElementById('profissionalSelect').value;
    if (!profId) {
        showToast('Selecione um profissional primeiro', 'error');
        return null;
    }
    return parseInt(profId);
}

async function carregarProfissionais() {
    try {
        const profissionais = await apiFetch('/profissionais');
        const select = document.getElementById('profissionalSelect');
        select.innerHTML = '<option value="">Selecione um profissional...</option>';
        profissionais.forEach(p => {
            select.innerHTML += `<option value="${p.id}">${escapeHtml(p.nome)} (${escapeHtml(p.especialidade)})</option>`;
        });
    } catch (err) {
        showToast('Erro ao carregar profissionais: ' + err.message, 'error');
    }
}

async function carregarBloqueios() {
    const profissionalId = document.getElementById('profissionalSelect').value;
    if (!profissionalId) return;

    try {
        const dados = await apiFetch(`/profissionais/${profissionalId}/bloqueios`);
        _blocksCache = dados;
        const container = document.getElementById('blocksContainer');
        let html = '<h3 class="text-lg font-bold mb-2">Bloqueios</h3>';

        // Dias
        if (dados.dias && dados.dias.length > 0) {
            html += '<h4 class="font-semibold mt-2">Dias inteiros:</h4><ul class="list-disc pl-5">';
            dados.dias.forEach(d => {
                html += `<li>${escapeHtml(d.data)} – ${escapeHtml(d.motivo || 'sem motivo')}
                    <button onclick="abrirEditDia(${d.id})" class="text-blue-500 hover:text-blue-700 ml-2">Editar</button>
                    <button onclick="excluirBloqueio('dia', ${d.id})" class="text-red-500 hover:text-red-700 ml-2">Excluir</button>
                </li>`;
            });
            html += '</ul>';
        }

        // Horários
        if (dados.horarios && dados.horarios.length > 0) {
            html += '<h4 class="font-semibold mt-2">Horários:</h4><ul class="list-disc pl-5">';
            dados.horarios.forEach(h => {
                html += `<li>${escapeHtml(h.data)} ${escapeHtml(h.hora_inicio)} às ${escapeHtml(h.hora_fim)} – ${escapeHtml(h.motivo || 'sem motivo')}
                    <button onclick="abrirEditHorario(${h.id})" class="text-blue-500 hover:text-blue-700 ml-2">Editar</button>
                    <button onclick="excluirBloqueio('horario', ${h.id})" class="text-red-500 hover:text-red-700 ml-2">Excluir</button>
                </li>`;
            });
            html += '</ul>';
        }

        // Recorrentes
        if (dados.recorrentes && dados.recorrentes.length > 0) {
            html += '<h4 class="font-semibold mt-2">Recorrentes:</h4><ul class="list-disc pl-5">';
            const diasSemana = ['Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado', 'Domingo'];
            dados.recorrentes.forEach(r => {
                const dia = diasSemana[r.dia_semana] || r.dia_semana;
                let periodo = '';
                if (r.data_inicio && r.data_fim) periodo = ` (${escapeHtml(r.data_inicio)} a ${escapeHtml(r.data_fim)})`;
                else if (r.data_inicio) periodo = ` (a partir de ${escapeHtml(r.data_inicio)})`;
                else if (r.data_fim) periodo = ` (até ${escapeHtml(r.data_fim)})`;
                html += `<li>${escapeHtml(dia)}, ${escapeHtml(r.hora_inicio)} às ${escapeHtml(r.hora_fim)} – ${escapeHtml(r.motivo || 'sem motivo')}${periodo}
                    <button onclick="abrirEditRecorrente(${r.id})" class="text-blue-500 hover:text-blue-700 ml-2">Editar</button>
                    <button onclick="excluirBloqueio('recorrente', ${r.id})" class="text-red-500 hover:text-red-700 ml-2">Excluir</button>
                </li>`;
            });
            html += '</ul>';
        }

        if (!dados.dias?.length && !dados.horarios?.length && !dados.recorrentes?.length) {
            html += '<p class="text-gray-500 mt-2">Nenhum bloqueio cadastrado.</p>';
        }

        container.innerHTML = html;
    } catch (err) {
        showToast('Erro ao carregar bloqueios: ' + err.message, 'error');
    }
}

// ==========================================================
// CRIAR (POST)
// ==========================================================

async function criarDia(e) {
    e.preventDefault();
    const profId = _profIdSelecionado();
    if (!profId) return;
    const payload = {
        profissional_id: profId,
        data: document.getElementById('blockDayDate').value,
        motivo: document.getElementById('blockDayReason').value || null
    };
    try {
        await apiFetch('/bloqueios/bloquear-dia', { method: 'POST', body: JSON.stringify(payload) });
        showToast('Dia bloqueado!', 'success');
        document.getElementById('blockDayForm').reset();
        carregarBloqueios();
    } catch (err) {
        showToast('Erro: ' + err.message, 'error');
    }
}

async function criarHorario(e) {
    e.preventDefault();
    const profId = _profIdSelecionado();
    if (!profId) return;
    const payload = {
        profissional_id: profId,
        data: document.getElementById('blockTimeDate').value,
        hora_inicio: document.getElementById('blockTimeStart').value,
        hora_fim: document.getElementById('blockTimeEnd').value,
        motivo: document.getElementById('blockTimeReason').value || null
    };
    try {
        await apiFetch('/bloqueios/bloquear-horario', { method: 'POST', body: JSON.stringify(payload) });
        showToast('Horário bloqueado!', 'success');
        document.getElementById('blockTimeForm').reset();
        carregarBloqueios();
    } catch (err) {
        showToast('Erro: ' + err.message, 'error');
    }
}

async function criarPeriodo(e) {
    e.preventDefault();
    const profId = _profIdSelecionado();
    if (!profId) return;
    const payload = {
        profissional_id: profId,
        data_inicio: document.getElementById('periodStart').value,
        data_fim: document.getElementById('periodEnd').value,
        motivo: document.getElementById('periodReason').value || null
    };
    try {
        await apiFetch('/bloqueios/bloquear-periodo', { method: 'POST', body: JSON.stringify(payload) });
        showToast('Período bloqueado!', 'success');
        document.getElementById('periodBlockForm').reset();
        carregarBloqueios();
    } catch (err) {
        showToast('Erro: ' + err.message, 'error');
    }
}

async function criarRecorrente(e) {
    e.preventDefault();
    const profId = _profIdSelecionado();
    if (!profId) return;
    const payload = {
        profissional_id: profId,
        dia_semana: parseInt(document.getElementById('recurringDay').value),
        hora_inicio: document.getElementById('recurringStart').value,
        hora_fim: document.getElementById('recurringEnd').value,
        data_inicio: document.getElementById('recurringStartDate').value || null,
        data_fim: document.getElementById('recurringEndDate').value || null,
        motivo: document.getElementById('recurringReason').value || null
    };
    try {
        await apiFetch('/bloqueios/recorrente', { method: 'POST', body: JSON.stringify(payload) });
        showToast('Bloqueio recorrente criado!', 'success');
        document.getElementById('recurringBlockForm').reset();
        carregarBloqueios();
    } catch (err) {
        showToast('Erro: ' + err.message, 'error');
    }
}

// ==========================================================
// EDITAR (PUT)
// ==========================================================

window.abrirEditDia = function(id) {
    const b = _blocksCache?.dias?.find(x => x.id === id);
    if (!b) return;
    document.getElementById('editDiaId').value = id;
    document.getElementById('editDiaData').value = b.data;
    document.getElementById('editDiaMotivo').value = b.motivo || '';
    document.getElementById('editDiaModal').classList.remove('hidden');
};

window.salvarEditDia = async function() {
    const id = document.getElementById('editDiaId').value;
    const payload = {
        data: document.getElementById('editDiaData').value,
        motivo: document.getElementById('editDiaMotivo').value || null
    };
    try {
        await apiFetch(`/bloqueios/dia/${id}`, { method: 'PUT', body: JSON.stringify(payload) });
        showToast('Bloqueio atualizado!', 'success');
        fecharModal('editDiaModal');
        carregarBloqueios();
    } catch (err) {
        showToast('Erro: ' + err.message, 'error');
    }
};

window.abrirEditHorario = function(id) {
    const b = _blocksCache?.horarios?.find(x => x.id === id);
    if (!b) return;
    document.getElementById('editHorarioId').value = id;
    document.getElementById('editHorarioData').value = b.data;
    document.getElementById('editHorarioStart').value = b.hora_inicio;
    document.getElementById('editHorarioEnd').value = b.hora_fim;
    document.getElementById('editHorarioMotivo').value = b.motivo || '';
    document.getElementById('editHorarioModal').classList.remove('hidden');
};

window.salvarEditHorario = async function() {
    const id = document.getElementById('editHorarioId').value;
    const payload = {
        data: document.getElementById('editHorarioData').value,
        hora_inicio: document.getElementById('editHorarioStart').value,
        hora_fim: document.getElementById('editHorarioEnd').value,
        motivo: document.getElementById('editHorarioMotivo').value || null
    };
    try {
        await apiFetch(`/bloqueios/horario/${id}`, { method: 'PUT', body: JSON.stringify(payload) });
        showToast('Bloqueio atualizado!', 'success');
        fecharModal('editHorarioModal');
        carregarBloqueios();
    } catch (err) {
        showToast('Erro: ' + err.message, 'error');
    }
};

window.abrirEditRecorrente = function(id) {
    const b = _blocksCache?.recorrentes?.find(x => x.id === id);
    if (!b) return;
    document.getElementById('editRecorrenteId').value = id;
    document.getElementById('editRecorrenteDia').value = b.dia_semana;
    document.getElementById('editRecorrenteStart').value = b.hora_inicio;
    document.getElementById('editRecorrenteEnd').value = b.hora_fim;
    document.getElementById('editRecorrenteStartDate').value = b.data_inicio || '';
    document.getElementById('editRecorrenteEndDate').value = b.data_fim || '';
    document.getElementById('editRecorrenteMotivo').value = b.motivo || '';
    document.getElementById('editRecorrenteModal').classList.remove('hidden');
};

window.salvarEditRecorrente = async function() {
    const id = document.getElementById('editRecorrenteId').value;
    const payload = {
        dia_semana: parseInt(document.getElementById('editRecorrenteDia').value),
        hora_inicio: document.getElementById('editRecorrenteStart').value,
        hora_fim: document.getElementById('editRecorrenteEnd').value,
        data_inicio: document.getElementById('editRecorrenteStartDate').value || null,
        data_fim: document.getElementById('editRecorrenteEndDate').value || null,
        motivo: document.getElementById('editRecorrenteMotivo').value || null
    };
    try {
        await apiFetch(`/bloqueios/recorrente/${id}`, { method: 'PUT', body: JSON.stringify(payload) });
        showToast('Bloqueio atualizado!', 'success');
        fecharModal('editRecorrenteModal');
        carregarBloqueios();
    } catch (err) {
        showToast('Erro: ' + err.message, 'error');
    }
};

// ==========================================================
// EXCLUIR (DELETE)
// ==========================================================

window.excluirBloqueio = async function(tipo, id) {
    if (!confirm('Tem certeza que deseja excluir este bloqueio?')) return;

    let endpoint = '';
    if (tipo === 'dia') endpoint = `/bloqueios/apagar-dia/${id}`;
    else if (tipo === 'horario') endpoint = `/bloqueios/apagar-horario/${id}`;
    else if (tipo === 'recorrente') endpoint = `/bloqueios/recorrente/${id}`;
    else return;

    try {
        await apiFetch(endpoint, { method: 'DELETE' });
        showToast('Bloqueio excluído!', 'success');
        carregarBloqueios();
    } catch (err) {
        showToast('Erro ao excluir: ' + err.message, 'error');
    }
};