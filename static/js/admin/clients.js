/**
 * clients.js – Lógica da página de listagem de clientes (admin).
 */

document.addEventListener('DOMContentLoaded', function() {
    carregarClientes();
});

async function carregarClientes() {
    try {
        const clientes = await apiFetch('/admin/api/clientes');
        const tbody = document.getElementById('clientesTableBody');
        if (!tbody) {
            console.error('Elemento #clientesTableBody não encontrado');
            return;
        }

        if (clientes.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" class="px-6 py-4 text-center text-gray-500">Nenhum cliente cadastrado.</td></tr>';
            return;
        }

        let html = '';
        clientes.forEach(cliente => {
            html += `
                <tr>
                    <td class="px-6 py-4 whitespace-nowrap">${cliente.id}</td>
                    <td class="px-6 py-4 whitespace-nowrap">${escapeHtml(cliente.nome)}</td>
                    <td class="px-6 py-4 whitespace-nowrap">${escapeHtml(cliente.email || '-')}</td>
                    <td class="px-6 py-4 whitespace-nowrap">${escapeHtml(cliente.telefone || '-')}</td>
                    <td class="px-6 py-4 whitespace-nowrap">
                        <button onclick="editarCliente(${cliente.id})" class="text-blue-600 hover:text-blue-900 mr-2">Editar</button>
                        <button onclick="excluirCliente(${cliente.id})" class="text-red-600 hover:text-red-900">Excluir</button>
                    </td>
                </tr>
            `;
        });
        tbody.innerHTML = html;
    } catch (err) {
        console.error('Erro ao carregar clientes:', err);
        if (!err.message.includes('Sessão expirada')) {
            alert('Erro ao carregar clientes: ' + err.message);
        }
    }
}

async function editarCliente(id) {
    window.location.href = `/admin/clients/${id}/edit`;
}

async function excluirCliente(id) {
    if (!confirm('Tem certeza que deseja excluir este cliente?')) return;
    try {
        await apiFetch(`/clientes/${id}`, { method: 'DELETE' });
        alert('Cliente excluído com sucesso!');
        carregarClientes();
    } catch (err) {
        alert('Erro ao excluir cliente: ' + err.message);
    }
}