"""Database and authentication abstraction supporting Firebase + Local Verified Mode."""
import hashlib
import hmac
import json
import secrets
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Iterator, List, Optional

import jwt
from fastapi import HTTPException, status

from app.config import Settings, get_settings

COLLECTIONS = (
    "users",
    "projects",
    "project_requirements",
    "verification_runs",
    "verification_results",
    "evidence_records",
    "recommendations",
    "reports",
    "assistant_conversations",
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _hash_password(password: str, salt: Optional[str] = None) -> str:
    salt_val = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_val.encode("utf-8"), 150_000)
    return f"{salt_val}${dk.hex()}"


def _verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt_val, expected_hex = stored_hash.split("$", 1)
    except ValueError:
        return False
    actual = _hash_password(password, salt_val).split("$", 1)[1]
    return hmac.compare_digest(actual, expected_hex)


class DataStore:
    """Unified persistence and auth backend (Cloud Firestore or Local SQLite Verified Mode)."""

    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or get_settings()
        self._lock = threading.RLock()
        self._firestore_client = None
        self._firebase_auth = None
        self.mode = "local_verified_sqlite"

        if self.settings.firebase_configured:
            self._init_firebase()
        else:
            self._init_sqlite()

    def _init_firebase(self) -> None:
        import firebase_admin
        from firebase_admin import auth, credentials, firestore

        if not firebase_admin._apps:
            if self.settings.firebase_service_account_json:
                info = json.loads(self.settings.firebase_service_account_json)
                cred = credentials.Certificate(info)
            elif self.settings.firebase_credentials_path:
                cred = credentials.Certificate(self.settings.firebase_credentials_path)
            else:
                cred = credentials.ApplicationDefault()
            firebase_admin.initialize_app(cred, {"projectId": self.settings.firebase_project_id})

        self._firestore_client = firestore.client()
        self._firebase_auth = auth
        self.mode = "firebase_firestore"

    def _init_sqlite(self) -> None:
        db_path = self.settings.data_path / "veriflow.db"
        self._db_path = db_path
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    collection TEXT NOT NULL,
                    doc_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    project_id TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    PRIMARY KEY (collection, doc_id)
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_docs_user ON documents(collection, user_id)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_docs_project ON documents(collection, project_id)"
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS local_credentials (
                    email TEXT PRIMARY KEY,
                    uid TEXT NOT NULL,
                    password_hash TEXT NOT NULL
                )
                """
            )
            conn.commit()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self._db_path), check_same_thread=False)
        try:
            yield conn
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Authentication
    # ------------------------------------------------------------------
    def register_local_user(self, email: str, password: str, display_name: str) -> Dict[str, Any]:
        if self.mode == "firebase_firestore":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Use Firebase Client SDK for registration when Firebase mode is active.",
            )
        normalized_email = email.strip().lower()
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT uid FROM local_credentials WHERE email = ?", (normalized_email,)
            ).fetchone()
            if row:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="An account with this email already exists.",
                )
            uid = f"usr_{uuid.uuid4().hex[:16]}"
            pw_hash = _hash_password(password)
            conn.execute(
                "INSERT INTO local_credentials (email, uid, password_hash) VALUES (?, ?, ?)",
                (normalized_email, uid, pw_hash),
            )
            conn.commit()

        now = utc_now_iso()
        profile = {
            "uid": uid,
            "email": normalized_email,
            "display_name": display_name.strip(),
            "auth_mode": self.mode,
            "role": "developer",
            "organization": "",
            "created_at": now,
            "updated_at": now,
        }
        self.put_doc("users", uid, uid, profile)
        token = self._issue_local_token(uid, normalized_email, display_name.strip())
        return {"access_token": token, "token_type": "bearer", "user": profile}

    def login_local_user(self, email: str, password: str) -> Dict[str, Any]:
        if self.mode == "firebase_firestore":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Use Firebase Client SDK for login when Firebase mode is active.",
            )
        normalized_email = email.strip().lower()
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT uid, password_hash FROM local_credentials WHERE email = ?",
                (normalized_email,),
            ).fetchone()
            if not row or not _verify_password(password, row[1]):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid email or password.",
                )
            uid = row[0]

        profile = self.get_doc("users", uid, uid)
        if not profile:
            raise HTTPException(status_code=404, detail="User profile not found.")
        token = self._issue_local_token(uid, normalized_email, profile["display_name"])
        return {"access_token": token, "token_type": "bearer", "user": profile}

    def _issue_local_token(self, uid: str, email: str, display_name: str) -> str:
        now = datetime.now(timezone.utc)
        payload = {
            "sub": uid,
            "email": email,
            "name": display_name,
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(hours=12)).timestamp()),
            "iss": "veriflow-local-auth",
        }
        return jwt.encode(payload, self.settings.local_jwt_secret, algorithm="HS256")

    def verify_bearer_token(self, token: str) -> Dict[str, Any]:
        if not token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing authentication token.",
            )
        if self.mode == "firebase_firestore":
            try:
                decoded = self._firebase_auth.verify_id_token(token)
            except Exception as exc:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid or expired Firebase ID token.",
                ) from exc
            uid = decoded["uid"]
            profile = self.get_doc("users", uid, uid)
            if not profile:
                now = utc_now_iso()
                profile = {
                    "uid": uid,
                    "email": decoded.get("email", ""),
                    "display_name": decoded.get("name") or decoded.get("email", "User"),
                    "auth_mode": self.mode,
                    "role": "developer",
                    "organization": "",
                    "created_at": now,
                    "updated_at": now,
                }
                self.put_doc("users", uid, uid, profile)
            return profile

        try:
            decoded = jwt.decode(
                token,
                self.settings.local_jwt_secret,
                algorithms=["HS256"],
                issuer="veriflow-local-auth",
            )
        except jwt.PyJWTError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired authentication token.",
            ) from exc

        uid = decoded["sub"]
        profile = self.get_doc("users", uid, uid)
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authenticated user no longer exists.",
            )
        return profile

    # ------------------------------------------------------------------
    # Generic CRUD with strict ownership enforcement
    # ------------------------------------------------------------------
    def put_doc(
        self,
        collection: str,
        doc_id: str,
        user_id: str,
        data: Dict[str, Any],
        project_id: str = "",
    ) -> Dict[str, Any]:
        if collection not in COLLECTIONS:
            raise ValueError(f"Unsupported collection: {collection}")

        record = dict(data)
        record.setdefault("id", doc_id)
        if collection != "users":
            record["user_id"] = user_id
        if project_id:
            record["project_id"] = project_id
        created_at = record.get("created_at") or record.get("started_at") or record.get("timestamp") or utc_now_iso()

        if self.mode == "firebase_firestore":
            self._firestore_client.collection(collection).document(doc_id).set(record)
            return record

        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO documents (collection, doc_id, user_id, project_id, created_at, payload)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(collection, doc_id) DO UPDATE SET
                    user_id = excluded.user_id,
                    project_id = excluded.project_id,
                    payload = excluded.payload
                """,
                (collection, doc_id, user_id, project_id or record.get("project_id", ""), created_at, json.dumps(record)),
            )
            conn.commit()
        return record

    def get_doc(self, collection: str, doc_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        if self.mode == "firebase_firestore":
            snap = self._firestore_client.collection(collection).document(doc_id).get()
            if not snap.exists:
                return None
            data = snap.to_dict()
            owner = data.get("uid") if collection == "users" else data.get("user_id")
            if owner != user_id:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
            return data

        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT user_id, payload FROM documents WHERE collection = ? AND doc_id = ?",
                (collection, doc_id),
            ).fetchone()
            if not row:
                return None
            if row[0] != user_id:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
            return json.loads(row[1])

    def list_docs(
        self,
        collection: str,
        user_id: str,
        project_id: Optional[str] = None,
        run_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        if self.mode == "firebase_firestore":
            query = self._firestore_client.collection(collection).where("user_id", "==", user_id)
            if project_id:
                query = query.where("project_id", "==", project_id)
            if run_id:
                query = query.where("run_id", "==", run_id)
            items = [doc.to_dict() for doc in query.stream()]
            items.sort(key=lambda d: d.get("created_at") or d.get("started_at") or d.get("timestamp") or "", reverse=True)
            return items

        with self._lock, self._connect() as conn:
            if project_id:
                rows = conn.execute(
                    "SELECT payload FROM documents WHERE collection = ? AND user_id = ? AND project_id = ? ORDER BY created_at DESC",
                    (collection, user_id, project_id),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT payload FROM documents WHERE collection = ? AND user_id = ? ORDER BY created_at DESC",
                    (collection, user_id),
                ).fetchall()
        results = [json.loads(r[0]) for r in rows]
        if run_id:
            results = [r for r in results if r.get("run_id") == run_id]
        return results

    def delete_doc(self, collection: str, doc_id: str, user_id: str) -> None:
        existing = self.get_doc(collection, doc_id, user_id)
        if not existing:
            raise HTTPException(status_code=404, detail="Record not found.")
        if self.mode == "firebase_firestore":
            self._firestore_client.collection(collection).document(doc_id).delete()
            return
        with self._lock, self._connect() as conn:
            conn.execute(
                "DELETE FROM documents WHERE collection = ? AND doc_id = ? AND user_id = ?",
                (collection, doc_id, user_id),
            )
            conn.commit()

    def delete_project_cascade(self, project_id: str, user_id: str) -> None:
        self.delete_doc("projects", project_id, user_id)
        child_collections = (
            "project_requirements",
            "verification_runs",
            "verification_results",
            "evidence_records",
            "recommendations",
            "reports",
            "assistant_conversations",
        )
        if self.mode == "firebase_firestore":
            for col in child_collections:
                docs = (
                    self._firestore_client.collection(col)
                    .where("user_id", "==", user_id)
                    .where("project_id", "==", project_id)
                    .stream()
                )
                for doc in docs:
                    doc.reference.delete()
            return

        with self._lock, self._connect() as conn:
            for col in child_collections:
                conn.execute(
                    "DELETE FROM documents WHERE collection = ? AND user_id = ? AND project_id = ?",
                    (col, user_id, project_id),
                )
            conn.commit()


_store_instance: Optional[DataStore] = None


def get_store() -> DataStore:
    global _store_instance
    if _store_instance is None:
        _store_instance = DataStore()
    return _store_instance


def reset_store_for_tests(settings: Settings) -> DataStore:
    global _store_instance
    _store_instance = DataStore(settings=settings)
    return _store_instance
