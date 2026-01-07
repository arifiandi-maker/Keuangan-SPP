from flask import Flask
from flask_migrate import Migrate
from config import config
from models import db
from services.scheduler import SchedulerManager
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_app(config_name='development'):
    """
    Create Flask application.
    
    Args:
        config_name: 'development' atau 'production'
    """
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Initialize database
    db.init_app(app)
    migrate = Migrate(app, db)
    
    # Initialize email service
    from services.email_service import EmailService
    EmailService.init_app(app)
    
    # Initialize scheduler
    SchedulerManager.init_scheduler(app)
    
    with app.app_context():
        # Create tables
        db.create_all()
    
    # Register blueprints
    from routes import billing_routes, semester_routes, payment_routes, analytics_routes, ai_report_routes
    
    app.register_blueprint(billing_routes.bp)
    app.register_blueprint(semester_routes.bp)
    app.register_blueprint(payment_routes.bp)
    app.register_blueprint(analytics_routes.bp)
    app.register_blueprint(ai_report_routes.bp)
    
    # Setup scheduler jobs
    SchedulerManager.add_billing_job(app)
    
    # Start scheduler
    SchedulerManager.start_scheduler()
    
    @app.shell_context_processor
    def make_shell_context():
        return {
            'db': db,
            'Mahasiswa': db.model,
            'Semester': db.model,
            'Billing': db.model,
            'Payment': db.model,
            'PaymentMethod': db.model,
        }
    
    return app


if __name__ == '__main__':
    app = create_app('development')
    app.run(debug=True, host='0.0.0.0', port=5000)
