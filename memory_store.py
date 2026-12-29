"""Optional MongoDB Atlas persistence. The app remains fully usable without it."""
from datetime import datetime, timezone

class MongoMemory:
    def __init__(self, uri: str, database="repopilot"):
        self.enabled = False
        self.error = None
        try:
            from pymongo import MongoClient
            self.client = MongoClient(uri, serverSelectionTimeoutMS=4000)
            self.client.admin.command("ping")
            self.db = self.client[database]
            self.enabled = True
        except Exception as exc:
            self.error = str(exc)

    def save_repository(self, user_key: str, repository: dict):
        if self.enabled:
            self.db.repositories.update_one(
                {"user_key": user_key, "name": repository.get("name")},
                {"$set": {**repository, "user_key": user_key,
                          "saved_at": datetime.now(timezone.utc)}},
                upsert=True
            )

    def save_preference(self, user_key: str, key: str, value: str):
        if self.enabled:
            self.db.preferences.update_one(
                {"user_key": user_key, "key": key},
                {"$set": {"value": value, "updated_at": datetime.now(timezone.utc)}},
                upsert=True
            )

    def recent_repositories(self, user_key: str, limit=5):
        if not self.enabled:
            return []
        docs = self.db.repositories.find({"user_key": user_key}).sort("saved_at", -1).limit(limit)
        return [{"name": d.get("name"), "url": d.get("url")} for d in docs]
