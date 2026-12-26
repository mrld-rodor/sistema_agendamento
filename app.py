from flask import Flask, render_template
from routes.clients_routes import clientes_bp
from routes.professionals_routes import profissionais_bp
from routes.services_routes import servicos_bp
from routes.scheduling_routes import agendamentos_bp
from routes.admin_routes import admin_bp
from routes.blocked_routes import bloqueios_bp
from routes.auth_routes import auth_bp
from utils.security_headers import register_security_headers
from flask_jwt_extended import JWTManager
from utils.rate_limit import init_limiter
from routes.public_routes import public_bp

from utils.app_config import (
    get_jwt_secret,
    get_jwt_access_token_expires,
    get_filial_id,
    is_debug,
)
from utils.error_handlers import (
    register_error_handlers,
    register_jwt_handlers,
)


app = Flask(__name__)
app.json.ensure_ascii = False

app.config['JWT_SECRET_KEY'] = get_jwt_secret()
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = get_jwt_access_token_expires()
jwt = JWTManager(app)
app.config['FILIAL_ID'] = get_filial_id()

register_error_handlers(app)
register_jwt_handlers(jwt)
register_security_headers(app)
init_limiter(app)

app.register_blueprint(public_bp, url_prefix='/public')
app.register_blueprint(clientes_bp, url_prefix="/clientes")
app.register_blueprint(profissionais_bp, url_prefix="/profissionais")
app.register_blueprint(servicos_bp, url_prefix="/servicos")
app.register_blueprint(agendamentos_bp, url_prefix="/agendamentos")
app.register_blueprint(admin_bp, url_prefix="/admin")
app.register_blueprint(bloqueios_bp, url_prefix="/bloqueios")
app.register_blueprint(auth_bp, url_prefix='/auth')


# ---------- Rotas para páginas frontend (HTML) ----------
# Páginas públicas
@app.route('/')
def index():
    return render_template('index.html')


@app.route('/auth/login')
def login_page():
    return render_template('auth/login.html')

@app.route('/auth/register')
def register_page():
    return render_template('auth/register.html')

# Páginas do cliente (protegidas por autenticação no frontend)
@app.route('/client/dashboard')
def client_dashboard():
    return render_template('client/dashboard.html')

@app.route('/client/new-appointment')
def client_new_appointment():
    return render_template('client/new_appointment.html')


# Páginas do profissional (protegidas por autenticação no frontend)
@app.route('/professional/dashboard')
def professional_dashboard():
    return render_template('professional/dashboard.html')

@app.route('/professional/settings')
def professional_settings():
    return render_template('professional/settings.html')

@app.route('/professional/blocks')
def professional_blocks():
    return render_template('professional/blocked_days.html')



# Páginas do admin (protegidas por autenticação no frontend)
@app.route('/admin/dashboard')
def admin_dashboard():
    return render_template('admin/dashboard.html')

# clientes (Admin)
@app.route('/admin/clients')
def admin_clients():
    return render_template('admin/clients.html')

@app.route('/admin/clients/new')
def admin_client_new():
    return render_template('admin/client_form.html')  # criaremos depois

@app.route('/admin/clients/<int:id>/edit')
def admin_client_edit(id):
    return render_template('admin/client_form.html', client_id=id)

# profissionais (Admin)
@app.route('/admin/professionals')
def admin_professionals():
    return render_template('admin/professionals.html')

@app.route('/admin/professionals/new')
def admin_professional_new():
    return render_template('admin/professional_form.html')

@app.route('/admin/professionals/<int:id>/edit')
def admin_professional_edit(id):
    return render_template('admin/professional_form.html', profissional_id=id)

# Serviços (Admin)
@app.route('/admin/services')
def admin_services():
    return render_template('admin/services.html')

@app.route('/admin/services/new')
def admin_service_new():
    return render_template('admin/service_form.html')

@app.route('/admin/services/<int:id>/edit')
def admin_service_edit(id):
    return render_template('admin/service_form.html', servico_id=id)

# Agendamentos (Admin)
@app.route('/admin/appointments')
def admin_appointments():
    return render_template('admin/appointments.html')

# Bloqueios (Admin)
@app.route('/admin/blocks')
def admin_blocks():
    return render_template('admin/blocks.html')



if __name__ == "__main__":
    app.run(debug=is_debug(), threaded=True)
