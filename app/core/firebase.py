import firebase_admin
from firebase_admin import credentials, db
import os
from dotenv import load_dotenv
from pathlib import Path


# load_dotenv()
load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent.parent / ".env")

def init_firebase():
    if not firebase_admin._apps:
        cred_path = os.getenv("FIREBASE_CREDENTIALS")
        db_url = os.getenv("FIREBASE_DB_URL")

        if not cred_path:
            raise ValueError("FIREBASE_CREDENTIALS missing in .env")

        if not db_url:
            raise ValueError("FIREBASE_DB_URL missing in .env")
        
        base_dir = Path(__file__).resolve().parent.parent.parent
        full_cred_path = base_dir / cred_path

        cred = credentials.Certificate(cred_path)

        firebase_admin.initialize_app(cred, {
            "databaseURL": db_url
        })

def get_db_ref(path="/"):
    return db.reference(path)