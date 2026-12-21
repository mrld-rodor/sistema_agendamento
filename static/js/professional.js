/**
 * professional.js – Lógica do dashboard do profissional.
 * Exibe agenda diária, lista de bloqueios e agenda semanal com agendamentos e bloqueios.
 */

document.addEventListener('DOMContentLoaded', function() {
    checkAuth();

    let currentDate = new Date();
    let professionalId = null;
    let currentWeekStart = getMonday(new Date());

    function formatDate(date) {
        return date.toLocaleDateString('pt-BR');
    }

    function formatDateForAPI(date) {
        // A5: usa data local, não UTC. toISOString() em BRT (UTC-3) retorna o dia
        // seguinte quando local é após 21h — data errada na API.
        const y = date.getFullYear();
        const m = String(date.getMonth() + 1).padStart(2, '0');
        const d = String(date.getDate()).padStart(2, '0');
        return `${y}-${m}-${d}`;
    }

    function formatDateShort(date) {
        return date.toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit' });
    }

    function getMonday(date) {
        const d = new Date(date);
        const day = d.getDay();
        const diff = (day === 0 ? 6 : day - 1);
        d.setDate(d.getDate() - diff);
        return d;
    }

    function updateWeekRange() {
        const start = currentWeekStart;
        const end = new Date(start);
        end.setDate(start.getDate() + 6);
        document.getElementById('weekRange').textContent = `${formatDateShort(start)} - ${formatDateShort(end)}`;
    }

    async function loadProfessionalData() {
        try {
            const user = await apiFetch('/auth/me');
            if (user.tipo !== 'profissional') {
                window.location.href = '/auth/login';
                return;
            }
            professionalId = user.profissional_id;
            document.getElementById('currentDate').textContent = formatDate(currentDate);
            await loadAppointments();
            await loadBlocks();
            updateWeekRange();
            await loadWeeklyAppointments();
        } catch (err) {
            console.error('Erro ao carregar dados do profissional:', err);
            logout();
        }
    }

    async function loadAppointments() {
        if (!professionalId) return;
        const dateStr = formatDateForAPI(currentDate);
        try {
            const appointments = await apiFetch(`/agendamentos?profissional_id=${professionalId}&data=${dateStr}`);
            const listDiv = document.getElementById('appointmentsList');
            if (appointments.length === 0) {
                listDiv.innerHTML = '<p class="text-gray-500">Nenhum agendamento para este dia.</p>';
            } else {
                let html = '';
                appointments.forEach(app => {
                    const time = new Date(app.data_hora).toLocaleTimeString('pt-BR', {
                        hour: '2-digit',
                        minute: '2-digit'
                    });
                    html += `
                        <div class="bg-white p-3 rounded shadow flex justify-between items-center">
                            <div>
                                <span class="font-bold">${time}</span> - ${escapeHtml(app.cliente)} - ${escapeHtml(app.servico)}
                            </div>
                        </div>
                    `;
                });
                listDiv.innerHTML = html;
            }
        } catch (err) {
            console.error('Erro ao carregar agendamentos:', err);
        }
    }

    async function loadBlocks() {
        if (!professionalId) return;
        try {
            const blocksData = await apiFetch(`/profissionais/${professionalId}/bloqueios`);
            const listDiv = document.getElementById('blocksList');
            if (!listDiv) return;

            let html = '';

            if (blocksData.dias && blocksData.dias.length > 0) {
                html += '<h3 class="font-semibold mt-2">Dias inteiros:</h3><ul class="list-disc pl-5">';
                blocksData.dias.forEach(d => {
                    html += `<li>${escapeHtml(d.data)} – ${escapeHtml(d.motivo || 'sem motivo')}</li>`;
                });
                html += '</ul>';
            }

            if (blocksData.horarios && blocksData.horarios.length > 0) {
                html += '<h3 class="font-semibold mt-4">Horários específicos:</h3><ul class="list-disc pl-5">';
                blocksData.horarios.forEach(h => {
                    html += `<li>${escapeHtml(h.data)} ${escapeHtml(h.hora_inicio)} às ${escapeHtml(h.hora_fim)} – ${escapeHtml(h.motivo || 'sem motivo')}</li>`;
                });
                html += '</ul>';
            }

            if (blocksData.recorrentes && blocksData.recorrentes.length > 0) {
                html += '<h3 class="font-semibold mt-4">Recorrentes:</h3><ul class="list-disc pl-5">';
                const diasSemana = ['Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado', 'Domingo'];
                blocksData.recorrentes.forEach(r => {
                    const dia = diasSemana[r.dia_semana] || r.dia_semana;
                    let periodo = '';
                    if (r.data_inicio && r.data_fim) {
                        periodo = ` (válido de ${escapeHtml(r.data_inicio)} até ${escapeHtml(r.data_fim)})`;
                    } else if (r.data_inicio) {
                        periodo = ` (válido a partir de ${escapeHtml(r.data_inicio)})`;
                    } else if (r.data_fim) {
                        periodo = ` (válido até ${escapeHtml(r.data_fim)})`;
                    }
                    html += `<li>${escapeHtml(dia)}, ${escapeHtml(r.hora_inicio)} às ${escapeHtml(r.hora_fim)} – ${escapeHtml(r.motivo || 'sem motivo')}${periodo}</li>`;
                });
                html += '</ul>';
            }

            if (html === '') {
                html = '<p class="text-gray-500">Nenhum bloqueio cadastrado.</p>';
            }

            listDiv.innerHTML = html;
        } catch (err) {
            console.error('Erro ao carregar bloqueios:', err);
            document.getElementById('blocksList').innerHTML = '<p class="text-red-500">Erro ao carregar bloqueios.</p>';
        }
    }

    window.deleteBlock = async function(id, tipo) {
        if (!confirm('Tem certeza que deseja excluir este bloqueio?')) return;
        try {
            let endpoint = '';
            if (tipo === 'dia') {
                endpoint = `/bloqueios/apagar-dia/${id}`;
            } else if (tipo === 'horario') {
                endpoint = `/bloqueios/apagar-horario/${id}`;
            } else {
                return;
            }
            await apiFetch(endpoint, { method: 'DELETE' });
            loadBlocks();
        } catch (err) {
            alert('Erro ao excluir bloqueio: ' + err.message);
        }
    };

    window.deleteRecurrentBlock = async function(id) {
        if (!confirm('Tem certeza que deseja excluir este bloqueio recorrente?')) return;
        try {
            await apiFetch(`/bloqueios/recorrente/${id}`, { method: 'DELETE' });
            loadBlocks();
        } catch (err) {
            alert('Erro ao excluir bloqueio recorrente: ' + err.message);
        }
    };

    // ==========================================================
    // AGENDA SEMANAL COM AGENDAMENTOS E BLOQUEIOS
    // ==========================================================
    async function loadWeeklyAppointments() {
        if (!professionalId) return;

        const start = currentWeekStart;
        const weekDays = [];
        for (let i = 0; i < 7; i++) {
            const day = new Date(start);
            day.setDate(start.getDate() + i);
            weekDays.push(day);
        }

        let recorrentes = [];
        try {
            const blocksData = await apiFetch(`/profissionais/${professionalId}/bloqueios`);
            recorrentes = blocksData.recorrentes || [];
        } catch (err) {
            console.error('Erro ao carregar bloqueios recorrentes:', err);
        }

        const container = document.getElementById('weeklyAppointments');
        if (!container) {
            console.error('Elemento #weeklyAppointments não encontrado!');
            return;
        }
        container.innerHTML = '';

        for (let day of weekDays) {
            const dayDiv = document.createElement('div');
            dayDiv.className = 'bg-white p-2 rounded shadow';

            const dayHeader = document.createElement('h3');
            dayHeader.className = 'font-bold text-center mb-2';
            dayHeader.textContent = day.toLocaleDateString('pt-BR', { weekday: 'short', day: 'numeric' });
            dayDiv.appendChild(dayHeader);

            const eventsList = document.createElement('div');
            eventsList.className = 'space-y-1';

            const year = day.getFullYear();
            const month = String(day.getMonth() + 1).padStart(2, '0');
            const dayOfMonth = String(day.getDate()).padStart(2, '0');
            const dateStr = `${year}-${month}-${dayOfMonth}`;

            let appointments = [];
            try {
                appointments = await apiFetch(`/agendamentos?profissional_id=${professionalId}&data=${dateStr}`);
            } catch (err) {
                console.error(`Erro ao buscar agendamentos para ${dateStr}:`, err);
            }

            let dayBlocks = [];
            try {
                dayBlocks = await apiFetch(`/bloqueios/todos?profissional_id=${professionalId}&data=${dateStr}`);
            } catch (err) {
                console.error(`Erro ao buscar bloqueios para ${dateStr}:`, err);
            }

            const jsDay = day.getDay();
            const backendDay = jsDay === 0 ? 6 : jsDay - 1;

            const activeRecurrent = recorrentes.filter(r => {
                if (r.dia_semana !== backendDay) return false;
                if (r.data_inicio && r.data_inicio > dateStr) return false;
                if (r.data_fim && r.data_fim < dateStr) return false;
                return true;
            });

            const items = [];

            const fullDayBlocks = dayBlocks.filter(b => b.tipo === 'dia');
            if (fullDayBlocks.length > 0) {
                const block = fullDayBlocks[0];
                const motivo = escapeHtml(block.motivo || 'Dia inteiro bloqueado');
                const cor = block.motivo && block.motivo.toLowerCase().includes('férias') ? 'bg-orange-300' : 'bg-gray-300';
                items.push({
                    type: 'fullday',
                    time: '00:00',
                    html: `<div class="text-sm p-1 ${cor} rounded font-bold">🚫 ${motivo}</div>`
                });
            } else {
                appointments.forEach(app => {
                    const time = new Date(app.data_hora).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
                    items.push({
                        type: 'appointment',
                        time: time,
                        html: `<div class="text-sm p-1 bg-blue-50 rounded"><span class="font-semibold">${time}</span> - ${escapeHtml(app.cliente)} - ${escapeHtml(app.servico)}</div>`
                    });
                });

                dayBlocks.filter(b => b.tipo === 'horario').forEach(b => {
                    items.push({
                        type: 'block',
                        time: b.hora_inicio,
                        html: `<div class="text-sm p-1 bg-red-100 rounded"><span class="font-semibold">${escapeHtml(b.hora_inicio)} às ${escapeHtml(b.hora_fim)}</span> – 🔒 ${escapeHtml(b.motivo || 'Bloqueio')}</div>`
                    });
                });

                activeRecurrent.forEach(r => {
                    items.push({
                        type: 'recurrent',
                        time: r.hora_inicio,
                        html: `<div class="text-sm p-1 bg-yellow-100 rounded"><span class="font-semibold">${escapeHtml(r.hora_inicio)} às ${escapeHtml(r.hora_fim)}</span> – 🔁 ${escapeHtml(r.motivo || 'Recorrente')}</div>`
                    });
                });
            }

            items.sort((a, b) => (a.time > b.time ? 1 : -1));

            if (items.length === 0) {
                eventsList.innerHTML = '<p class="text-gray-400 text-sm">Nenhum</p>';
            } else {
                eventsList.innerHTML = items.map(item => item.html).join('');
            }

            dayDiv.appendChild(eventsList);
            container.appendChild(dayDiv);
        }
    }

    document.getElementById('prevDay').addEventListener('click', () => {
        currentDate.setDate(currentDate.getDate() - 1);
        document.getElementById('currentDate').textContent = formatDate(currentDate);
        loadAppointments();
    });

    document.getElementById('nextDay').addEventListener('click', () => {
        currentDate.setDate(currentDate.getDate() + 1);
        document.getElementById('currentDate').textContent = formatDate(currentDate);
        loadAppointments();
    });

    document.getElementById('prevWeek').addEventListener('click', () => {
        currentWeekStart.setDate(currentWeekStart.getDate() - 7);
        updateWeekRange();
        loadWeeklyAppointments();
    });

    document.getElementById('nextWeek').addEventListener('click', () => {
        currentWeekStart.setDate(currentWeekStart.getDate() + 7);
        updateWeekRange();
        loadWeeklyAppointments();
    });

    loadProfessionalData();
});