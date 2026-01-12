import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['SECRET_KEY'] = 'clave_maestra_cartagena_vip'
# CAMBIAMOS NOMBRE DB PARA ACTUALIZAR CAMPOS
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///agencia_pro_v8.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# CONFIGURACIÓN IMÁGENES
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# --- MODELOS ---
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True)
    password = db.Column(db.String(200))
    email = db.Column(db.String(120))
    role = db.Column(db.String(20), default='cliente') 
    
    # Datos Perfil
    nombre_completo = db.Column(db.String(100), nullable=True)
    telefono = db.Column(db.String(20), nullable=True)
    identificacion = db.Column(db.String(20), nullable=True) 
    foto_perfil = db.Column(db.String(200), default='default.jpg')
    
    # NUEVOS CAMPOS "ACTITUD"
    biografia = db.Column(db.Text, nullable=True) # "Me encanta la comida de mar..."
    intereses = db.Column(db.String(200), nullable=True) # "Playa, Rumba, Cultura"

class Plan(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100))
    categoria = db.Column(db.String(50))
    descripcion = db.Column(db.Text)
    imagen_url = db.Column(db.String(500))
    duracion = db.Column(db.String(50))
    itinerario = db.Column(db.Text)

class Solicitud(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    plan_id = db.Column(db.Integer, db.ForeignKey('plan.id'))
    estado = db.Column(db.String(20), default='Pendiente') 
    fecha = db.Column(db.DateTime, default=datetime.utcnow)
    
    usuario = db.relationship('User', backref='solicitudes')
    plan = db.relationship('Plan', backref='solicitudes')

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


@app.route('/')
def home():
    return render_template('home.html')

@app.route('/nosotros')
def nosotros():
    return render_template('nosotros.html')

@app.route('/categoria/<nombre_cat>')
def ver_categoria(nombre_cat):
    # 1. Buscamos los planes de esa categoría en la BD
    planes = Plan.query.filter_by(categoria=nombre_cat).all()

    # 2. DICCIONARIO DE IMÁGENES (Configuración limpia)
    # Aquí defines qué foto (URL) va con qué categoría
    imagenes_fondo = {
        'historia': 'https://images.pexels.com/photos/20375713/pexels-photo-20375713.jpeg?auto=compress&cs=tinysrgb&w=1260&h=750&dpr=1', # Tu foto de Pexels
        'gastronomia': 'https://images.unsplash.com/photo-1504674900247-0877df9cc836?q=80&w=1920?auto=format&fit=crop',
        'aventura': 'https://images.unsplash.com/photo-1533240332313-0db49b459ad6?q=80&w=1920?auto=format&fit=crop',
        'cultura': 'https://images.unsplash.com/photo-1596422846543-75c6fc197f07?q=80&w=1920?auto=format&fit=crop'
    }

    # 3. SELECCIÓN INTELIGENTE
    # Buscamos la categoría en el diccionario. Si no existe, ponemos una imagen gris por defecto.
    img_seleccionada = imagenes_fondo.get(nombre_cat, 'https://via.placeholder.com/1920')

    # 4. ENVIAMOS A LA PLANTILLA
    return render_template('categoria.html', 
                         planes=planes, 
                         titulo=nombre_cat.upper(), 
                         imagen=img_seleccionada)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated: return redirect(url_for('home'))
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()
        if user and check_password_hash(user.password, request.form['password']):
            login_user(user)
            return redirect(url_for('admin_dashboard' if user.role == 'admin' else 'home'))
        flash('Datos incorrectos')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        if User.query.filter_by(username=request.form['username']).first():
            flash('Usuario ya existe')
            return redirect(url_for('register'))
        nuevo = User(username=request.form['username'], password=generate_password_hash(request.form['password']), email=request.form['email'], role='cliente')
        db.session.add(nuevo)
        db.session.commit()
        flash('Cuenta creada.')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('home'))

# --- RUTA PERFIL ACTUALIZADA ---
@app.route('/perfil', methods=['GET', 'POST'])
@login_required
def perfil():
    if request.method == 'POST':
        # Actualizar datos básicos
        current_user.nombre_completo = request.form['nombre_completo']
        current_user.telefono = request.form['telefono']
        current_user.identificacion = request.form['identificacion']
        current_user.email = request.form['email']
        
        # Actualizar Gustos (NUEVO)
        current_user.biografia = request.form['biografia']
        # Guardamos intereses seleccionados (vienen como lista, los convertimos a string)
        intereses_lista = request.form.getlist('intereses') 
        current_user.intereses = ", ".join(intereses_lista)

        # Actualizar Foto
        if 'foto' in request.files:
            file = request.files['foto']
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                nombre_final = f"user_{current_user.id}_{filename}"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], nombre_final))
                current_user.foto_perfil = nombre_final

        db.session.commit()
        flash('¡Tu perfil ha sido actualizado!')
        return redirect(url_for('perfil'))
    
    # Enviar las solicitudes del usuario a la vista
    mis_solicitudes = Solicitud.query.filter_by(user_id=current_user.id).order_by(Solicitud.fecha.desc()).all()
    return render_template('profile.html', solicitudes=mis_solicitudes)

@app.route('/solicitar/<int:plan_id>')
@login_required
def solicitar_plan(plan_id):
    nueva = Solicitud(user_id=current_user.id, plan_id=plan_id)
    db.session.add(nueva)
    db.session.commit()
    flash('¡Solicitud enviada!')
    return redirect(url_for('perfil'))

# --- RUTAS ADMIN (Iguales que antes, las resumo) ---
@app.route('/admin')
@login_required
def admin_dashboard():
    if current_user.role != 'admin': return redirect(url_for('home'))
    pendientes = Solicitud.query.filter_by(estado='Pendiente').count()
    return render_template('admin_dashboard.html', planes=Plan.query.all(), pendientes=pendientes)

@app.route('/admin/requests')
@login_required
def admin_requests():
    if current_user.role != 'admin': return redirect(url_for('home'))
    return render_template('admin_requests.html', solicitudes=Solicitud.query.all())

@app.route('/admin/requests/update/<int:id>/<estado>')
@login_required
def update_request_status(id, estado):
    if current_user.role == 'admin':
        s = Solicitud.query.get(id)
        s.estado = estado
        db.session.commit()
    return redirect(url_for('admin_requests'))

@app.route('/admin/users')
@login_required
def admin_users():
    return render_template('admin_users.html', usuarios=User.query.all())

@app.route('/admin/users/delete/<int:id>')
@login_required
def delete_user(id):
    if current_user.role == 'admin':
        u = User.query.get(id)
        if u.role != 'admin': db.session.delete(u); db.session.commit()
    return redirect(url_for('admin_users'))

# --- CRUD PLANES ---
@app.route('/admin/add', methods=['POST'])
@login_required
def add_plan():
    if current_user.role == 'admin':
        db.session.add(Plan(nombre=request.form['nombre'], categoria=request.form['categoria'], descripcion=request.form['descripcion'], imagen_url=request.form['imagen_url'], duracion=request.form['duracion'], itinerario=request.form['itinerario']))
        db.session.commit()
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_plan(id):
    plan = Plan.query.get_or_404(id)
    if request.method == 'POST':
        plan.nombre = request.form['nombre']
        # ... (Actualizar resto de campos) ...
        # (Por brevedad asumo que actualizas los campos igual que antes)
        plan.categoria = request.form['categoria']
        plan.descripcion = request.form['descripcion']
        plan.imagen_url = request.form['imagen_url']
        plan.duracion = request.form['duracion']
        plan.itinerario = request.form['itinerario']
        db.session.commit()
        return redirect(url_for('admin_dashboard'))
    return render_template('edit_plan.html', plan=plan)

@app.route('/admin/delete/<int:id>')
@login_required
def delete_plan(id):
    if current_user.role == 'admin': db.session.delete(Plan.query.get(id)); db.session.commit()
    return redirect(url_for('admin_dashboard'))

if __name__ == '__main__':
    with app.app_context(): db.create_all()
    app.run(debug=True)