/**
 * index.js — Landing page com booking público.
 *
 * Fluxo:
 *   1. Carrega serviços + profissionais (públicos)
 *   2. Usuário seleciona ambos
 *   3. Busca horários livres da semana (7 fetches paralelos)
 *   4. Usuário clica num slot → form de dados aparece
 *   5. Confirma → POST /public/agendar
 */

document.addEventListener('DOMContentLoaded', function() {
    let currentWeekStart = getMonday(new Date());
    let selectedServiceId = null;
    let selectedProfessionalId = null;
    let selectedSlot = null;  // { key, date, time }

    // Header: se já logado, mostra "Meu Painel" em vez de "Login"
    setupHeaderAuth();

    // Load inicial
    loadServices();
    loadProfessionals();

    // Navegação semanal
    document.getElementById('prevWeek').addEventListener('click', () => {
        currentWeekStart.setDate(currentWeekStart.getDate() - 7);
        updateCalendar();
    });
    document.getElementById('nextWeek').addEventListener('click', () => {
        currentWeekStart.setDate(currentWeekStart.getDate() + 7);
        updateCalendar();
    });

    // Seleção
    document.getElementById('serviceSelect').addEventListener('change', (e) => {
        selectedServiceId = parseInt(e.target.value) || null;
        resetBooking();
        updateCalendar();
    });
    document.getElementById('professionalSelect').addEventListener('change', (e) => {
        selectedProfessionalId = parseInt(e.target.value) || null;
        resetBooking();
        updateCalendar();
    });

    // Confirmar
    document.getElementById('confirmBtn').addEventListener('click', confirmBooking);

    // ---------- Header auth ----------
    function setupHeaderAuth() {
        const token = localStorage.getItem('token');
        const tipo = localStorage.getItem('tipo');
        if (token && tipo) {
            const link = document.getElementById('authLink');
            link.textContent = 'Meu Painel';
            link.href = tipo === 'admin' ? '/admin/dashboard' :
                        tipo === 'profissional' ? '/professional/dashboard' :
                        '/client/dashboard';
        }
    }

    // ---------- Helpers ----------
    function getMonday(date) {
        const d = new Date(date);
        const day = d.getDay();  // 0=dom, 1=seg, ...
        const diff = day === 0 ? 6 : day - 1;
        d.setDate(d.getDate() - diff);
        d.setHours(0, 0, 0, 0);
        return d;
    }

    function parseTime(str) {
        return new Date(`1970-01-01T${str}:00`);
    }

    function formatTime(date) {
        return date.toTimeString().substring(0, 5);
    }

    function getServiceDuration() {
        const sel = document.getElementById('serviceSelect');
        const opt = sel.selectedOptions[0];
        if (!opt || !opt.dataset.duration) return 30;
        return parseInt(opt.dataset.duration);
    }

    // ---------- Load dados ----------
    async function loadServices() {
        try {
            const services = await apiFetch('/servicos', { skipAuthRedirect: true });
            const sel = document.getElementById('serviceSelect');
            services.forEach(s => {
                const opt = document.createElement('option');
                opt.value = s.id;
                opt.dataset.duration = s.duracao_minutos;
                opt.textContent = `${s.nome} (${s.duracao_minutos} min — €${parseFloat(s.preco).toFixed(2)})`;
                sel.appendChild(opt);
            });
        } catch (err) {
            console.error('Erro ao carregar serviços:', err);
        }
    }

    async function loadProfessionals() {
        try {
            const profs = await apiFetch('/profissionais', { skipAuthRedirect: true });
            const sel = document.getElementById('professionalSelect');
            profs.forEach(p => {
                const opt = document.createElement('option');
                opt.value = p.id;
                opt.textContent = `${p.nome} (${p.especialidade})`;
                sel.appendChild(opt);
            });
        } catch (err) {
            console.error('Erro ao carregar profissionais:', err);
        }
    }

    // ---------- Calendário ----------
    function updateWeekRange() {
        const start = currentWeekStart;
        const end = new Date(start);
        end.setDate(start.getDate() + 6);
        const fmt = (d) => d.toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit' });
        document.getElementById('weekRange').textContent = `${fmt(start)} — ${fmt(end)}`;
    }

    function updateCalendar() {
        updateWeekRange();
        if (selectedServiceId && selectedProfessionalId) {
            loadWeekSlots();
        } else {
            showPlaceholder();
        }
    }

    function showPlaceholder() {
        document.getElementById('calendarGrid').innerHTML = `
            <p class="text-gray-500 text-center col-span-7 py-8">
                Selecione um serviço e um profissional para ver os horários disponíveis
            </p>
        `;
    }

    function resetBooking() {
        selectedSlot = null;
        document.getElementById('bookingForm').classList.add('hidden');
    }

    async function loadWeekSlots() {
        const grid = document.getElementById('calendarGrid');
        grid.innerHTML = `
            <p class="text-gray-500 text-center col-span-7 py-8">Carregando horários...</p>
        `;

        // 7 dias da semana atual
        const days = [];
        for (let i = 0; i < 7; i++) {
            const d = new Date(currentWeekStart);
            d.setDate(d.getDate() + i);
            days.push(d);
        }

        // 7 fetches em paralelo
        const slotsByDay = await Promise.all(days.map(async (d) => {
            const dateStr = formatDateForAPI(d);
            try {
                const url = `/agendamentos/horarios-livres?profissional_id=${selectedProfessionalId}&servico_id=${selectedServiceId}&data=${dateStr}`;
                const intervals = await apiFetch(url, { skipAuthRedirect: true });
                return { date: dateStr, day: d, intervals, error: null };
            } catch (err) {
                return { date: dateStr, day: d, intervals: [], error: err.message };
            }
        }));

        // Renderiza
        const today = formatDateForAPI(new Date());
        const dayNames = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom'];
        let html = '';

        slotsByDay.forEach((info, idx) => {
            const d = info.day;
            const isToday = info.date === today;
            const isPast = info.date < today;
            const dateLabel = `${String(d.getDate()).padStart(2,'0')}/${String(d.getMonth()+1).padStart(2,'0')}`;

            let classes = 'border border-gray-200 rounded p-2 min-h-[120px] flex flex-col';
            if (isToday) classes += ' ring-2 ring-blue-500 bg-blue-50';
            if (isPast) classes += ' opacity-50';

            html += `<div class="${classes}">`;
            html += `<div class="text-center font-bold text-sm mb-2 ${isToday ? 'text-blue-700' : 'text-gray-700'}">`;
            html += `${dayNames[idx]}<br><span class="text-xs font-normal">${dateLabel}</span>`;
            html += `</div>`;

            if (isPast) {
                html += `<p class="text-xs text-gray-400 text-center">Passado</p>`;
            } else if (info.intervals.length === 0) {
                html += `<p class="text-xs text-gray-500 text-center">Sem horários</p>`;
            } else {
                const duration = getServiceDuration();
                const slots = [];
                info.intervals.forEach(iv => {
                    const start = parseTime(iv.inicio);
                    const end = parseTime(iv.fim);
                    const current = new Date(start);
                    while (current.getTime() + duration * 60000 <= end.getTime()) {
                        slots.push(formatTime(current));
                        current.setTime(current.getTime() + duration * 60000);
                    }
                });

                if (slots.length === 0) {
                    html += `<p class="text-xs text-gray-500 text-center">Sem horários</p>`;
                } else {
                    html += `<div class="flex flex-wrap gap-1">`;
                    slots.forEach(time => {
                        const slotKey = `${info.date}|${time}`;
                        const isSel = selectedSlot && selectedSlot.key === slotKey;
                        const cls = isSel
                            ? 'bg-blue-500 text-white'
                            : 'bg-green-100 hover:bg-green-200 text-gray-800';
                        html += `<button type="button" class="slot-btn text-xs px-2 py-1 rounded ${cls}" data-date="${info.date}" data-time="${time}">${time}</button>`;
                    });
                    html += `</div>`;
                }
            }

            html += `</div>`;
        });

        grid.innerHTML = html;

        // Handlers
        document.querySelectorAll('.slot-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                document.querySelectorAll('.slot-btn').forEach(b => {
                    b.classList.remove('bg-blue-500', 'text-white');
                    b.classList.add('bg-green-100', 'text-gray-800');
                });
                btn.classList.remove('bg-green-100', 'text-gray-800');
                btn.classList.add('bg-blue-500', 'text-white');

                selectedSlot = {
                    key: `${btn.dataset.date}|${btn.dataset.time}`,
                    date: btn.dataset.date,
                    time: btn.dataset.time,
                };

                showBookingForm();
            });
        });
    }

    function showBookingForm() {
        const form = document.getElementById('bookingForm');
        form.classList.remove('hidden');

        const [y, m, d] = selectedSlot.date.split('-');
        const dateDisplay = `${d}/${m}/${y}`;
        const serviceName = document.getElementById('serviceSelect').selectedOptions[0].textContent;
        const profName = document.getElementById('professionalSelect').selectedOptions[0].textContent;

        document.getElementById('selectedSlotInfo').innerHTML = `
            <p class="text-sm text-gray-700">
                <strong>Data:</strong> ${escapeHtml(dateDisplay)} &nbsp;|&nbsp;
                <strong>Hora:</strong> ${escapeHtml(selectedSlot.time)}
            </p>
            <p class="text-sm text-gray-700 mt-1">
                <strong>Serviço:</strong> ${escapeHtml(serviceName)}
            </p>
            <p class="text-sm text-gray-700 mt-1">
                <strong>Profissional:</strong> ${escapeHtml(profName)}
            </p>
        `;

        form.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }

    // ---------- Confirmar ----------
    async function confirmBooking() {
        const nome = document.getElementById('clientName').value.trim();
        const email = document.getElementById('clientEmail').value.trim();
        const telefone = document.getElementById('clientPhone').value.trim();

        if (!nome) { alert('Preencha seu nome'); return; }
        if (!email || !email.includes('@')) { alert('Preencha um email válido'); return; }
        if (!telefone) { alert('Preencha seu telefone'); return; }
        if (!selectedSlot) { alert('Selecione um horário'); return; }

        const payload = {
            nome,
            email,
            telefone,
            profissional_id: selectedProfessionalId,
            servico_id: selectedServiceId,
            data_hora: `${selectedSlot.date} ${selectedSlot.time}:00`
        };

        const btn = document.getElementById('confirmBtn');
        btn.disabled = true;
        btn.textContent = 'Confirmando...';

        try {
            const response = await apiFetch('/public/agendar', {
                method: 'POST',
                body: JSON.stringify(payload),
                skipAuthRedirect: true,
            });

            const [y, m, d] = selectedSlot.date.split('-');
            alert(
                `✅ Agendamento confirmado!\n\n` +
                `Protocolo: #${response.agendamento_id}\n` +
                `Data: ${d}/${m}/${y} às ${selectedSlot.time}\n\n` +
                `Você receberá mais informações no email ${email}.`
            );

            // Reset
            document.getElementById('clientName').value = '';
            document.getElementById('clientEmail').value = '';
            document.getElementById('clientPhone').value = '';
            resetBooking();
            loadWeekSlots();  // refresh (o slot acabou de ser ocupado)
        } catch (err) {
            const msg = err.message || 'Erro desconhecido';
            if (msg.toLowerCase().includes('indisponível')) {
                alert('⚠️ Este horário acabou de ser ocupado. Por favor, escolha outro.');
                resetBooking();
                loadWeekSlots();
            } else if (msg.toLowerCase().includes('muitas requisições')) {
                alert('⏳ Muitas tentativas seguidas. Aguarde alguns minutos antes de tentar novamente.');
            } else if (msg.toLowerCase().includes('email')) {
                alert('⚠️ Email inválido: ' + msg);
            } else {
                alert('❌ Erro: ' + msg);
            }
        } finally {
            btn.disabled = false;
            btn.textContent = 'Confirmar Agendamento';
        }
    }
});