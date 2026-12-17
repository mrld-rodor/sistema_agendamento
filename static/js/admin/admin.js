/**
 * admin.js – Lógica comum para todas as páginas administrativas.
 * Verifica se o usuário está autenticado e se é administrador.
 * Redireciona para o dashboard apropriado caso contrário.
 */

document.addEventListener('DOMContentLoaded', async function() {
    // Primeiro, verifica se há token (autenticação básica)
    checkAuth();

    try {
        // Obtém dados do usuário logado
        const user = await apiFetch('/auth/me');
        
        // Se não for admin, redireciona para o dashboard correspondente
        if (user.tipo !== 'admin') {
            redirectByType(); // redireciona para cliente ou profissional
            return; // não executa o resto
        }
        
        // Se for admin, a página pode carregar normalmente
        console.log('Acesso admin autorizado para:', user.email);
        
    } catch (err) {
        console.error('Erro ao verificar permissões de admin:', err);
        // Se houver erro (ex: token expirado), o apiFetch já redireciona para login
        // Mas podemos garantir:
        logout();
    }
});


/**
 * Exibe uma notificação no canto superior direito.
 * @param {string} mensagem - Texto da notificação
 * @param {string} tipo - 'success' | 'error' | 'info' (default: 'info')
 * @param {number} duracao_ms - Tempo em ms antes de sumir (default: 4000)
 */
function showToast(mensagem, tipo = 'info', duracao_ms = 4000) {
    const cores = {
        success: 'bg-green-500',
        error: 'bg-red-500',
        info: 'bg-blue-500'
    };
    const cor = cores[tipo] || cores.info;

    const toast = document.createElement('div');
    toast.className = `${cor} text-white px-6 py-3 rounded shadow-lg mb-2 transition-opacity duration-300`;
    toast.style.opacity = '0';
    toast.textContent = mensagem;

    let container = document.getElementById('toast-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'toast-container';
        container.className = 'fixed top-4 right-4 z-50';
        document.body.appendChild(container);
    }
    container.appendChild(toast);

    // Fade in
    requestAnimationFrame(() => { toast.style.opacity = '1'; });

    // Fade out + remove
    setTimeout(() => {
        toast.style.opacity = '0';
        setTimeout(() => toast.remove(), 300);
    }, duracao_ms);
}