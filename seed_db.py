from app import app, db, Plan, User, Solicitud
from werkzeug.security import generate_password_hash

def seed():
    with app.app_context():
        print("Borrando DB antigua...")
        db.drop_all()
        print("Creando tablas nuevas...")
        db.create_all()
        
        # Admin
        admin = User(username='admin', password=generate_password_hash('admin123'), email="admin@vip.com", role='admin', nombre_completo="Gerente General")
        db.session.add(admin)
        
        # Usuario de prueba
        user1 = User(username='cliente1', password=generate_password_hash('123'), email="cliente@test.com", role='cliente', nombre_completo="Carlos Vives", telefono="3005555555")
        db.session.add(user1)

        # Planes Demo
        plan1 = Plan(nombre="Ruta Gastronómica", categoria="gastronomia", imagen_url="https://images.unsplash.com/photo-1555939594-58d7cb561ad1?q=80&w=600", duracion="3 Horas", descripcion="Sabores locales.", itinerario="Paso 1...")
        plan2 = Plan(nombre="Tour Histórico", categoria="historia", imagen_url="https://images.unsplash.com/photo-1583531172005-814191b8b6c0?q=80&w=600", duracion="4 Horas", descripcion="Murallas.", itinerario="Paso 1...")
        plan3 = Plan(nombre="Noche en la Ciudad", categoria="cultura", imagen_url="https://images.unsplash.com/photo-1506744038136-46273834b3fb?q=80&w=600", duracion="5 Horas", descripcion="Bares y clubs.", itinerario="Paso 1...")
        plan4 = Plan(nombre="Tour de Arte Callejero", categoria="aventura", imagen_url="https://images.unsplash.com/photo-1494526585095-c41746248156?q=80&w=600", duracion="2 Horas", descripcion="Murales.", itinerario="Paso 1...")
        db.session.add_all([plan1, plan2, plan3, plan4])
        db.session.commit()
        
        # Solicitud de prueba (Alerta)
        solicitud = Solicitud(user_id=user1.id, plan_id=plan1.id, estado='Pendiente')
        db.session.add(solicitud)
        db.session.commit()
if __name__ == '__main__':
    seed()