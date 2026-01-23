from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import pandas as pd
from datetime import datetime
from werkzeug.utils import secure_filename

# Database imports
try:
    from database import session, Contact, engine, Base
except ImportError:
    from .database import session, Contact, engine, Base

from main import WhatsAppSender

# Setup paths properly
CWD = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.normpath(os.path.join(CWD, '..', 'frontend'))

app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path='')
CORS(app)

# --- CRITICAL: CLEAR DATABASE ON STARTUP ---
def clear_db_on_start():
    with engine.begin() as conn:
        conn.execute(Contact.__table__.delete())
    print(" Database Cleared: Ready for new start.")

clear_db_on_start()

@app.route('/')
def index():
    # This serves the index.html from your frontend folder
    return app.send_static_file('index.html')

@app.route('/api/contacts', methods=['GET'])
def get_contacts():
    contacts = session.query(Contact).all()
    return jsonify([{
        'id': c.id, 'name': c.name, 'phone': c.phone_number, 
        'message': c.message, 'status': c.status
    } for c in contacts])

@app.route('/api/upload-excel', methods=['POST'])
def upload_excel():
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['file']
    uploads_dir = os.path.join(CWD, '..', 'uploads')
    os.makedirs(uploads_dir, exist_ok=True)
    path = os.path.join(uploads_dir, secure_filename(file.filename))
    file.save(path)

    # Clear before new upload to prevent overlap
    session.query(Contact).delete()
    session.commit()

    try:
        df = pd.read_excel(path) if path.endswith('.xlsx') else pd.read_csv(path)
        
        # Auto-detect columns
        cols = {c.lower().strip(): c for c in df.columns}
        p_col = next((v for k, v in cols.items() if 'phone' in k), None)
        m_col = next((v for k, v in cols.items() if 'message' in k or 'text' in k), None)
        n_col = next((v for k, v in cols.items() if 'name' in k), None)

        if not p_col or m_col is None:
            return jsonify({'error': 'Columns not found'}), 400

        for _, row in df.iterrows():
            new_c = Contact(
                name=str(row[n_col]) if n_col else "N/A",
                phone_number=str(row[p_col]).split('.')[0],
                message=str(row[m_col]),
                status='pending'
            )
            session.add(new_c)
        session.commit()
        return jsonify({'message': 'Uploaded successfully'})
    finally:
        if os.path.exists(path): os.remove(path)

@app.route('/api/send', methods=['POST'])
def start_bot():
    ids = request.json.get('ids', [])
    sender = WhatsAppSender()
    sender.start()
    
    results = {}
    for cid in ids:
        contact = session.query(Contact).get(cid)
        if contact:
            success = sender.send(contact.phone_number, contact.message)
            contact.status = 'delivered' if success else 'failed'
            session.commit()
            results[str(cid)] = contact.status
            
    sender.close()
    return jsonify(results)

if __name__ == '__main__':
    app.run(debug=True, port=5000)