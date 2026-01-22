from flask import Flask, request, jsonify
from flask_cors import CORS
try:
    # when imported as package
    from .database import session, Contact
except Exception:
    # when run as a script from repo root
    from database import session, Contact
# pandas is imported lazily inside upload_excel to avoid requiring it at server startup
import os
import json
from datetime import datetime
import logging
import traceback

try:
    from .main import send_single, WhatsAppSender  # package import
except Exception:
    try:
        from main import send_single, WhatsAppSender
    except Exception as e:
        # Log import error for diagnostics
        import traceback as _tb
        logging.basicConfig(level=logging.DEBUG, format='%(asctime)s %(levelname)s %(message)s')
        _logger = logging.getLogger(__name__)
        _logger.error('Failed to import send_single/WhatsAppSender from backend.main: %s', _tb.format_exc())
        send_single = None
        WhatsAppSender = None

CWD = os.path.dirname(__file__)
FRONTEND_DIR = os.path.normpath(os.path.join(CWD, '..', 'frontend'))
app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path='')
CORS(app)  # Enable CORS for frontend

# basic logging to console for debugging Selenium/driver issues
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s %(levelname)s %(message)s')
logger = logging.getLogger(__name__)


# Serve the frontend index and static files when visiting the root
@app.route('/')
def index():
    return app.send_static_file('index.html')


def contact_to_dict(c):
    return {
        'id': c.id,
        'name': c.name,
        'phone_number': c.phone_number,
        'message': c.message,
        'status': c.status,
        'created_at': c.created_at.isoformat() if c.created_at else None,
        'updated_at': c.updated_at.isoformat() if c.updated_at else None,
    }


@app.route('/api/contacts', methods=['GET'])
def get_contacts():
    contacts = session.query(Contact).order_by(Contact.id).all()
    return jsonify([contact_to_dict(c) for c in contacts])


@app.route('/api/contacts', methods=['POST'])
def add_contact():
    data = request.json
    contact = Contact(
        name=data.get('name'),
        phone_number=data['phone_number'],
        message=data.get('message', ''),
        status=data.get('status', 'pending')
    )
    session.add(contact)
    session.commit()
    return jsonify({'message': 'Contact added', 'id': contact.id}), 201


@app.route('/api/upload-excel', methods=['POST'])
def upload_excel():
    # import pandas here to avoid heavy dependency at startup
    try:
        import pandas as pd
    except Exception:
        return jsonify({'error': 'pandas is not installed on the server; install pandas to use upload'}), 500

    file = request.files['file']
    df = pd.read_excel(file)
    # Normalize column names
    cols = [c.strip().lower() for c in df.columns]
    imported_pairs = set()
    def normalize_phone(x):
        s = ''.join(ch for ch in str(x) if ch.isdigit())
        return s

    def normalize_msg(x):
        return str(x).strip().lower()

    for _, row in df.iterrows():
        name = None
        phone = None
        message = ''
        if 'name' in cols:
            name = row[df.columns[cols.index('name')]]
        if 'phone_number' in cols:
            phone = row[df.columns[cols.index('phone_number')]]
        # fallback common names
        if phone is None and 'phone' in cols:
            phone = row[df.columns[cols.index('phone')]]
        if 'message' in cols:
            message = row[df.columns[cols.index('message')]]

        if pd.isna(phone):
            continue
        phone_norm = normalize_phone(phone)
        if not phone_norm:
            continue
        msg_norm = normalize_msg(message)

        # skip duplicates within the same upload
        key = (phone_norm, msg_norm)
        if key in imported_pairs:
            continue

        # check existing contacts for the same phone (fuzzy) and message (normalized)
        candidates = session.query(Contact).filter(Contact.phone_number.like(f"%{phone_norm}%")).all()
        found = False
        for c in candidates:
            if normalize_msg(c.message) == msg_norm:
                found = True
                break
        if found:
            continue

        imported_pairs.add(key)
        contact = Contact(name=str(name) if name is not None and not pd.isna(name) else None,
                          phone_number=phone_norm,
                          message=str(message).strip() if not pd.isna(message) else '',
                          status='pending')
        session.add(contact)
    session.commit()
    return jsonify({'message': 'Excel data imported'})


@app.route('/api/send', methods=['POST'])
def send_selected():
    payload = request.get_json(force=True)
    ids = payload.get('ids', [])
    results = {}
    # If Selenium sending is enabled and available, reuse a single browser session
    enabled = os.environ.get('ENABLE_SELENIUM', '0') in ('1', 'true', 'True')
    sender = None
    sender_start_exc = None
    logger.debug('send_selected called; ENABLE_SELENIUM=%s, WhatsAppSender_present=%s, send_single_present=%s',
                 enabled, bool(WhatsAppSender), bool(send_single))

    # If user explicitly requested Selenium but the WhatsAppSender implementation couldn't be imported,
    # fail fast so the frontend sees an error rather than silently simulating.
    if enabled and not WhatsAppSender:
        msg = 'ENABLE_SELENIUM=1 but WhatsAppSender implementation not available (import failed)'
        logger.error(msg)
        return jsonify({'error': msg}), 500
    if enabled and WhatsAppSender:
        sender = WhatsAppSender()
        try:
            logger.debug('Attempting to start WhatsAppSender...')
            sender.start()
            logger.debug('WhatsAppSender.start() completed without exception.')
        except Exception as e:
            # capture traceback for diagnostics and make it visible in response/logs
            sender_start_exc = traceback.format_exc()
            logger.error('WhatsAppSender.start() failed: %s', sender_start_exc)
            sender = None

    # If Selenium was requested but sender failed to start, return an error so frontend shows failure
    if enabled and WhatsAppSender and sender is None:
        details = sender_start_exc or 'unknown error starting WhatsApp sender'
        return jsonify({'error': 'failed to start WhatsApp sender', 'details': details}), 500

    for cid in ids:
        contact = session.query(Contact).get(cid)
        if not contact:
            results[str(cid)] = 'not_found'
            continue
        try:
            if sender:
                ok = sender.send(contact.phone_number, contact.message)
                contact.status = 'delivered' if ok else 'failed'
            elif send_single and enabled:
                ok = send_single(contact.phone_number, contact.message)
                contact.status = 'delivered' if ok else 'failed'
            else:
                # Selenium not enabled: do not mark real delivered — mark as simulated
                contact.status = 'simulated'

            contact.updated_at = datetime.utcnow()
            session.add(contact)
            session.commit()
            results[str(cid)] = contact.status
        except Exception:
            tb = traceback.format_exc()
            logger.error('Error sending to contact %s: %s', cid, tb)
            contact.status = 'failed'
            contact.updated_at = datetime.utcnow()
            session.add(contact)
            session.commit()
            results[str(cid)] = 'failed'

    if sender:
        try:
            sender.close()
        except Exception:
            pass

    return jsonify({'results': results})


if __name__ == '__main__':
    app.run(debug=True)