
from datetime import datetime, timezone
from uuid import uuid4

from database.extensions import db


def utc_now():
    return datetime.now(timezone.utc)


class User(db.Model):

    __tablename__ = "users"

    id = db.Column(
        db.String(36),
        primary_key=True,
        default=lambda: str(uuid4())
    )

    name = db.Column(
        db.String(120),
        nullable=False
    )

    email = db.Column(
        db.String(255),
        unique=True,
        nullable=True,
        index=True
    )

    password_hash = db.Column(
        db.String(512),
        nullable=True
    )

    github_id = db.Column(
        db.String(100),
        unique=True,
        nullable=True
    )

    github_username = db.Column(
        db.String(120),
        nullable=True
    )

    github_token_encrypted = db.Column(
        db.Text,
        nullable=True
    )

    avatar_url = db.Column(
        db.Text,
        nullable=True
    )

    auth_provider = db.Column(
        db.String(30),
        default="email",
        nullable=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    analyses = db.relationship(
        "Analysis",
        backref="user",
        lazy=True,
        cascade="all, delete-orphan"
    )

    def to_dict(self):

        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "github_username": self.github_username,
            "avatar_url": self.avatar_url,
            "auth_provider": self.auth_provider,
            "github_connected": bool(
                self.github_token_encrypted
            ),
            "created_at": self.created_at.isoformat()
        }


class Analysis(db.Model):

    __tablename__ = "analyses"

    id = db.Column(
        db.String(36),
        primary_key=True,
        default=lambda: str(uuid4())
    )

    user_id = db.Column(
        db.String(36),
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    repository = db.Column(
        db.String(500),
        nullable=False
    )

    decision = db.Column(
        db.Text,
        nullable=False
    )

    commit_sha = db.Column(
        db.String(40),
        nullable=True
    )

    status = db.Column(
        db.String(30),
        default="pending",
        nullable=False,
        index=True
    )

    result = db.Column(
        db.JSON,
        nullable=True
    )

    error = db.Column(
        db.Text,
        nullable=True
    )

    execution_time_seconds = db.Column(
        db.Float,
        nullable=True
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    completed_at = db.Column(
        db.DateTime(timezone=True),
        nullable=True
    )

    def to_dict(self, include_result=False):

        data = {
            "id": self.id,
            "repository": self.repository,
            "decision": self.decision,
            "commit_sha": self.commit_sha,
            "status": self.status,
            "error": self.error,
            "execution_time_seconds":
                self.execution_time_seconds,
            "created_at":
                self.created_at.isoformat(),
            "completed_at":
                self.completed_at.isoformat()
                if self.completed_at else None
        }

        if include_result:
            data["result"] = self.result

        return data
