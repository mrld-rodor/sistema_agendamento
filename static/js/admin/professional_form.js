/**
 * professional_form.js – Lógica do formulário de criação/edição de profissionais
 */

document.addEventListener('DOMContentLoaded', function() {
    const pathParts = window.location.pathname.split('/');
    const profissionalId = pathParts.length >= 4 && pathParts[3] !== 'new' ? pathParts[3] : null;

    if (profissionalId) {
        document.getElementById('profissional-id').value = profissionalId;
        carregarDadosProfissional(profissionalId);
    }

    document.getElementById('profissional-form').addEventListener('submit', salvarProfissional);
});

async function carregarDadosProfissional(id) {
    try {
        const profissional = await apiFetch(`/profissionais/${id}`);
        document.getElementById('nome').value = profissional.nome || '';
        document.getElementById('especialidade').value = profissional.especialidade || '';
        document.getElementById('email').value = profissional.email || '';
        document.getElementById('telefone').value = profissional.telefone || '';
        document.getElementById('intervalo').value = profissional.intervalo_minutos || 15;
        document.getElementById('ativo').value = profissional.ativo ? '1' : '0';
    } catch (err) {
        console.error('Erro ao carregar dados do profissional:', err);
        showToast('Erro ao carregar dados do profissional.', 'error');
    }
}

async function salvarProfissional(e) {
    e.preventDefault();

    const profissionalId = document.getElementById('profissional-id').value;
    const payload = {
        nome: document.getElementById('nome').value,
        especialidade: document.getElementById('especialidade').value,
        email: document.getElementById('email').value || null,
        telefone: document.getElementById('telefone').value || null,
        intervalo_minutos: parseInt(document.getElementById('intervalo').value),
        ativo: parseInt(document.getElementById('ativo').value) === 1
    };

    // NOVO: na criação, coletar jornada dos checkboxes
    if (!profissionalId) {
        const jornada = [];
        for (let dia = 0; dia <= 6; dia++) {
            const checkbox = document.getElementById('dia-' + dia);
            if (checkbox && checkbox.checked) {
                const inicio = document.getElementById('inicio-' + dia).value;
                const fim = document.getElementById('fim-' + dia).value;
                if (!inicio || !fim) {
                    showToast('Preencha início e fim para todos os dias marcados.', 'error');
                    return;
                }
                jornada.push({
                    dia_semana: dia,
                    hora_inicio: inicio + ':00',
                    hora_fim: fim + ':00'
                });
            }
        }
        if (jornada.length === 0) {
            showToast('Marque pelo menos um dia de trabalho.', 'error');
            return;
        }
        payload.jornada = jornada;
    }

    try {
        if (profissionalId) {
            await apiFetch(`/profissionais/${profissionalId}`, {
                method: 'PUT',
                body: JSON.stringify(payload)
            });
            showToast('Profissional atualizado com sucesso!', 'success');
            setTimeout(() => { window.location.href = '/admin/professionals'; }, 1500);
        } else {
            const senha = document.getElementById('senha').value;
            if (!senha) {
                showToast('Senha é obrigatória para novo profissional.', 'error');
                return;
            }
            payload.senha = senha;
            await apiFetch('/auth/registro/profissional', {
                method: 'POST',
                body: JSON.stringify(payload)
            });
            showToast('Profissional criado com sucesso!', 'success');
            setTimeout(() => { window.location.href = '/admin/professionals'; }, 1500);
        }
    } catch (err) {
        console.error('Erro ao salvar profissional:', err);
        showToast('Erro ao salvar profissional: ' + err.message, 'error');
    }
}