/**
 * appointments.js – Lógica da página de listagem de agendamentos (admin).
 */

document.addEventListener('DOMContentLoaded', function() {
    carregarProfissionais();
    carregarAgendamentos();

    document.getElementById('btnFiltrar').addEventListener('click', () => {
        carregarAgendamentos();
    });

    document.getElementById('btnLimpar').addEventListener('click', () => {
        document.getElementById('filtroProfissional').value = '';
        document.getElementById('filtroData').value = '';
        carregarAgendamentos();
    });

    const modal = document.getElementById('rescheduleModal');
    document.getElementById('btnCancelarModal').addEventListener('click', () => {
        modal.classList.add('hidden');
        modal.classList.remove('flex');
    });

    document.getElementById('btnConfirmarRemarcacao').addEventListener('click', async () => {
        const id = document.getElementById('rescheduleId').value;
        const novaData = document.getElementById('rescheduleDateTime').value;
        if (!novaData) {
            alert('Selecione uma data/hora');
            return;
        }
        try {
            await apiFetch(`/admin/agendamentos/${id}/remarcar`, {
                method: 'PUT',
                body: JSON.stringify({ data_hora: novaData.replace('T', ' ') + ':00' })
            });
            alert('Agendamento remarcado com sucesso!');
            modal.classList.add('hidden');
            modal.classList.remove('flex');
            carregarAgendamentos();
        } catch (err) {
            alert('Erro: ' + err.message);
        }
    });
});

async function carregarProfissionais() {
    try {
        const profissionais = await apiFetch('/profissionais');
        const select = document.getElementById('filtroProfissional');
        profissionais.forEach(p => {
            select.innerHTML += `<option value="${p.id}">${escapeHtml(p.nome)} (${escapeHtml(p.especialidade)})</option>`;
        });
    } catch (err) {
        console.error('Erro ao carregar profissionais:', err);
    }
}

async function carregarAgendamentos() {
    try {
        const profissionalId = document.getElementById('filtroProfissional').value;
        const data = document.getElementById('filtroData').value;

        let url = '/admin/agendamentos';
        const params = new URLSearchParams();
        if (profissionalId) params.append('profissional_id', profissionalId);
        if (data) params.append('data', data);
        if (params.toString()) url += '?' + params.toString();

        const agendamentos = await apiFetch(url);
        const tbody = document.getElementById('appointmentsTableBody');
        if (!tbody) return;

        if (agendamentos.length === 0) {
            tbody.innerHTML = '<tr><td colspan="7" class="px-6 py-4 text-center text-gray-500">Nenhum agendamento encontrado.</td></tr>';
            return;
        }

        let html = '';
        agendamentos.forEach(a => {
            const dataHora = new Date(a.data_hora).toLocaleString('pt-BR');
            html += `
                <tr>
                    <td class="px-6 py-4 whitespace-nowrap">${a.id}</td>
                    <td class="px-6 py-4 whitespace-nowrap">${escapeHtml(a.cliente)}</td>
                    <td class="px-6 py-4 whitespace-nowrap">${escapeHtml(a.profissional)}</td>
                    <td class="px-6 py-4 whitespace-nowrap">${escapeHtml(a.servico)}</td>
                    <td class="px-6 py-4 whitespace-nowrap">${dataHora}</td>
                    <td class="px-6 py-4 whitespace-nowrap">${a.duracao_minutos} min</td>
                    <td class="px-6 py-4 whitespace-nowrap">
                        <button onclick="abrirModalRemarcacao(${a.id})" class="text-blue-600 hover:text-blue-900 mr-2">Remarcar</button>
                        <button onclick="cancelarAgendamento(${a.id})" class="text-red-600 hover:text-red-900">Cancelar</button>
                    </td>
                </tr>
            `;
        });
        tbody.innerHTML = html;
    } catch (err) {
        console.error('Erro ao carregar agendamentos:', err);
        const tbody = document.getElementById('appointmentsTableBody');
        if (tbody) {
            tbody.innerHTML = '<tr><td colspan="7" class="px-6 py-4 text-center text-red-500">Erro ao carregar agendamentos.</td></tr>';
        }
    }
}

window.abrirModalRemarcacao = function(id) {
    document.getElementById('rescheduleId').value = id;
    document.getElementById('rescheduleDateTime').value = '';
    const modal = document.getElementById('rescheduleModal');
    modal.classList.remove('hidden');
    modal.classList.add('flex');
};

window.cancelarAgendamento = async function(id) {
    if (!confirm('Tem certeza que deseja cancelar este agendamento?')) return;
    try {
        await apiFetch(`/admin/agendamentos/${id}`, { method: 'DELETE' });
        alert('Agendamento cancelado com sucesso!');
        carregarAgendamentos();
    } catch (err) {
        alert('Erro: ' + err.message);
    }
};


// ============================================================
// Novo Agendamento (admin) — adicionado no Bloco 2
// ============================================================

let _novoAgHora = null;

document.addEventListener('DOMContentLoaded', function() {
    const btnNovo = document.getElementById('btnNovoAgendamento');
    if (!btnNovo) return;

    btnNovo.addEventListener('click', abrirModalNovoAg);
    document.getElementById('btnCancelarNovoAg').addEventListener('click', fecharModalNovoAg);
    document.getElementById('btnConfirmarNovoAg').addEventListener('click', confirmarNovoAg);

    document.getElementById('newAgProfissional').addEventListener('change', carregarSlotsNovoAg);
    document.getElementById('newAgServico').addEventListener('change', carregarSlotsNovoAg);
    document.getElementById('newAgData').addEventListener('change', carregarSlotsNovoAg);
});

async function abrirModalNovoAg() {
    _novoAgHora = null;
    document.getElementById('newAgCliente').value = '';
    document.getElementById('newAgProfissional').value = '';
    document.getElementById('newAgServico').value = '';
    document.getElementById('newAgData').value = '';
    document.getElementById('newAgHora').value = '';
    document.getElementById('newAgSlots').innerHTML = '<p class="text-gray-500">Selecione profissional, serviço e data para ver os horários.</p>';

    const modal = document.getElementById('newAppointmentModal');
    modal.classList.remove('hidden');
    modal.classList.add('flex');

    try {
        const [clientes, profissionais, servicos] = await Promise.all([
            apiFetch('/admin/api/clientes'),
            apiFetch('/profissionais'),
            apiFetch('/servicos')
        ]);

        const selCliente = document.getElementById('newAgCliente');
        selCliente.innerHTML = '<option value="">Selecione...</option>';
        clientes.forEach(c => {
            selCliente.innerHTML += `<option value="${c.id}">${escapeHtml(c.nome)}</option>`;
        });

        const selProf = document.getElementById('newAgProfissional');
        selProf.innerHTML = '<option value="">Selecione...</option>';
        profissionais.forEach(p => {
            selProf.innerHTML += `<option value="${p.id}">${escapeHtml(p.nome)} (${escapeHtml(p.especialidade)})</option>`;
        });

        const selServ = document.getElementById('newAgServico');
        selServ.innerHTML = '<option value="">Selecione...</option>';
        servicos.forEach(s => {
            selServ.innerHTML += `<option value="${s.id}">${escapeHtml(s.nome)} (${s.duracao_minutos} min)</option>`;
        });
    } catch (err) {
        showToast('Erro ao carregar dados: ' + err.message, 'error');
        fecharModalNovoAg();
    }
}

function fecharModalNovoAg() {
    const modal = document.getElementById('newAppointmentModal');
    modal.classList.add('hidden');
    modal.classList.remove('flex');
    _novoAgHora = null;
}

async function carregarSlotsNovoAg() {
    const profissional_id = document.getElementById('newAgProfissional').value;
    const servico_id = document.getElementById('newAgServico').value;
    const data = document.getElementById('newAgData').value;

    _novoAgHora = null;
    document.getElementById('newAgHora').value = '';
    const slotsDiv = document.getElementById('newAgSlots');

    if (!profissional_id || !servico_id || !data) {
        slotsDiv.innerHTML = '<p class="text-gray-500">Selecione profissional, serviço e data para ver os horários.</p>';
        return;
    }

    slotsDiv.innerHTML = '<p class="text-gray-500">Carregando...</p>';

    try {
        const url = `/agendamentos/horarios-livres?profissional_id=${profissional_id}&servico_id=${servico_id}&data=${data}`;
        const intervals = await apiFetch(url);

        if (!intervals || intervals.length === 0) {
            slotsDiv.innerHTML = '<p class="text-red-500">Nenhum horário disponível nessa data.</p>';
            return;
        }

        const selServ = document.getElementById('newAgServico');
        const optText = selServ.options[selServ.selectedIndex].textContent;
        const m = optText.match(/\((\d+) min\)/);
        const duration = m ? parseInt(m[1]) : 30;

        let html = '<div class="flex flex-wrap gap-2">';
        let totalSlots = 0;
        intervals.forEach(interval => {
            let start = new Date(`1970-01-01T${interval.inicio}:00`);
            let end = new Date(`1970-01-01T${interval.fim}:00`);
            if (end <= start) end = new Date(end.getTime() + 24 * 60 * 60 * 1000);
            let current = new Date(start);
            while (current.getTime() + duration * 60000 <= end.getTime()) {
                const timeStr = current.toTimeString().substring(0, 5);
                html += `<button type="button" data-slot class="bg-green-100 px-3 py-1 rounded hover:bg-green-200 text-sm" onclick="selecionarSlotNovoAg('${timeStr}', this)">${timeStr}</button>`;
                totalSlots++;
                current = new Date(current.getTime() + duration * 60000);
            }
        });
        html += '</div>';

        if (totalSlots === 0) {
            slotsDiv.innerHTML = '<p class="text-red-500">Nenhum horário disponível para a duração do serviço.</p>';
        } else {
            slotsDiv.innerHTML = html;
        }
    } catch (err) {
        console.error('Erro ao buscar slots:', err);
        slotsDiv.innerHTML = '<p class="text-red-500">Erro ao buscar horários.</p>';
    }
}

window.selecionarSlotNovoAg = function(time, btn) {
    _novoAgHora = time;
    document.getElementById('newAgHora').value = time;
    document.querySelectorAll('#newAgSlots [data-slot]').forEach(b => {
        b.classList.remove('bg-green-600', 'text-white');
        b.classList.add('bg-green-100');
    });
    btn.classList.remove('bg-green-100');
    btn.classList.add('bg-green-600', 'text-white');
};

async function confirmarNovoAg() {
    const cliente_id = document.getElementById('newAgCliente').value;
    const profissional_id = document.getElementById('newAgProfissional').value;
    const servico_id = document.getElementById('newAgServico').value;
    const data = document.getElementById('newAgData').value;
    const hora = _novoAgHora;

    if (!cliente_id || !profissional_id || !servico_id || !data) {
        showToast('Preencha cliente, profissional, serviço e data.', 'error');
        return;
    }
    if (!hora) {
        showToast('Selecione um horário disponível.', 'error');
        return;
    }

    const payload = {
        cliente_id: parseInt(cliente_id),
        profissional_id: parseInt(profissional_id),
        servico_id: parseInt(servico_id),
        data_hora: `${data} ${hora}:00`
    };

    try {
        await apiFetch('/agendamentos', {
            method: 'POST',
            body: JSON.stringify(payload)
        });
        showToast('Agendamento criado com sucesso!', 'success');
        fecharModalNovoAg();
        carregarAgendamentos();
    } catch (err) {
        showToast('Erro: ' + err.message, 'error');
    }
}